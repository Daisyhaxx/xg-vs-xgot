"""Şut sonrası npxGOT modeli. Yalnızca isabetli şutlarla eğitilir; isabetsiz şutta değer 0'dır.

Kullanım:
  uv run python -m xgot.npxgot select     # yalnızca geliştirme maçları
  uv run python -m xgot.npxgot evaluate   # test maçları, seçimden sonra bir kez
"""
import json
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from . import evaluate as ev
from . import npxg
from .config import ROOT
from .features import PRE_SHOT, select

CHOICE = ROOT / "rapor" / "npxgot-secim.json"
TREES = (100, 200, 300, 400, 600, 800, 1000)
GRID = [(leaves, child) for leaves in (4, 7, 15) for child in (30, 100)]

PLACEMENT = ["goal_y_m", "goal_y_abs", "goal_y_side", "gk_path_m"]
HEIGHT = {"z yok": [], "z bölgeleri": ["z_band"], "ham z": ["goal_z_m"]}
# Sonuçlar görülmeden sabitlenen karar kuralları
SIMPLER_WITHIN = 0.001  # log-loss farkı bundan küçükse basit seçenek kazanır
SGA_CORRELATION = 0.95  # z seçenekleri arasında oyuncu SGA korelasyonu en az bu olmalı


class Post:
    def __init__(self, columns, leaves=7, child=100, trees=300):
        self.columns, self.args = columns, (leaves, child, trees)

    def fit(self, df):
        model = npxg.lgbm(self.columns, *self.args)
        model.set_params(monotone_constraints=[int(c == "npxg_oof") for c in self.columns])
        self.model = model.fit(select(df, "post", self.columns), df["is_goal"])
        return self

    def predict(self, df, trees=None):
        return self.model.predict_proba(select(df, "post", self.columns), num_iteration=trees)[:, 1]


class OnlyNpxg:
    """Karşılaştırma tabanı: isabetli şutta npxG'nin yeniden kalibre edilmiş hâli."""

    def fit(self, df):
        self.a, self.b = ev.fit_logistic_line(df["npxg_oof"], df["is_goal"])
        return self

    def predict(self, df):
        return ev.sigmoid(self.a + self.b * ev.logit(df["npxg_oof"]))


def npxg_maker():
    return npxg.boosted_from(json.loads(npxg.CHOICE.read_text("utf-8"))["choice"], "360")


def with_npxg(df) -> pd.DataFrame:
    """npxg_oof ekler. Yalnızca verilen maçlar kullanılır; böylece test maçları geliştirmeye sızmaz."""
    return df.assign(npxg_oof=npxg.oof(npxg_maker(), df))


def columns_for(choice) -> list[str]:
    context = PRE_SHOT if choice["context"] else []
    return ["npxg_oof", *context, *PLACEMENT, *HEIGHT[choice["height"]], *(["deflected"] if choice["deflected"] else [])]


def make_from(choice, **override):
    c = {**choice, **override}
    return lambda: Post(columns_for(c), c["leaves"], c["child"], c["trees"])


def simplest(losses: dict) -> str:
    """Sözlük basitten karmaşığa sıralıdır."""
    return next(k for k, v in losses.items() if v <= min(losses.values()) + SIMPLER_WITHIN)


def tune(on, choice) -> dict:
    y, columns, preds = on["is_goal"].to_numpy(), columns_for(choice), {}

    def one(leaves, child, train, valid):
        m = Post(columns, leaves, child, max(TREES)).fit(on.iloc[train])
        return leaves, child, valid, {t: m.predict(on.iloc[valid], t) for t in TREES}

    jobs = (delayed(one)(*g, *f) for g in GRID for f in npxg.folds(on))
    for leaves, child, valid, by_tree in Parallel(5, prefer="threads")(jobs):
        for t, p in by_tree.items():
            preds.setdefault((leaves, child, t), np.empty(len(on)))[valid] = p
    leaves, child, trees = min(preds, key=lambda k: ev.metrics(y, preds[k])["log_loss"])
    return {"leaves": leaves, "child": child, "trees": trees}


def select_model() -> None:
    df = npxg.load()
    dev = with_npxg(df[~df["is_test"]].reset_index(drop=True))
    on = dev[dev["on_target"]].reset_index(drop=True)
    y = on["is_goal"].to_numpy()
    score = lambda c: ev.metrics(y, npxg.oof(make_from({"leaves": 7, "child": 100, "trees": 300, **c}), on))
    log = {"Yalnızca npxG": ev.metrics(y, npxg.oof(OnlyNpxg, on))}

    choice = {"context": False, "height": "ham z", "deflected": False}
    for field, options in (("context", [False, True]), ("height", list(HEIGHT)), ("deflected", [False, True])):
        found = {o: score({**choice, field: o}) for o in options}
        choice[field] = simplest({o: m["log_loss"] for o, m in found.items()})
        log |= {f"{field}: {o}": m for o, m in found.items()}
    choice |= tune(on, choice)

    make, parts = make_from(choice), {k: np.empty(len(on)) for k in ("raw", "platt", "isotonic")}
    for train, valid in npxg.folds(on):
        part = on.iloc[train].reset_index(drop=True)
        inner, outer = npxg.oof(make, part, k=4), make().fit(part).predict(on.iloc[valid])
        for kind, out in parts.items():
            out[valid] = npxg.calibrator(kind, inner, part["is_goal"])(outer)
    log |= {f"Seçilen model, {k}": ev.metrics(y, p) for k, p in parts.items()}
    losses = {k: ev.metrics(y, p)["log_loss"] for k, p in parts.items()}
    choice["calibration"] = next(k for k in parts if losses[k] <= min(losses.values()) + 1e-4)
    CHOICE.write_text(json.dumps({"choice": choice, "cv": log}, indent=2, ensure_ascii=False), "utf-8")
    print(pd.DataFrame(log).T.round(4).to_string())
    print(choice)


if __name__ == "__main__":
    if sys.argv[1:] == ["select"]:
        select_model()
    elif sys.argv[1:] == ["evaluate"]:
        from .npxgot_report import main

        main()
    else:
        raise SystemExit(__doc__)
