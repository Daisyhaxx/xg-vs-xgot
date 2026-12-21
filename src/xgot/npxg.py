"""Şut öncesi npxG modeli: seçim, test ve kat dışı tahmin.

Kullanım:
  uv run python -m xgot.npxg select     # yalnızca geliştirme maçları
  uv run python -m xgot.npxg evaluate   # ayrılmış test maçları, seçimden sonra bir kez
"""
import hashlib
import json
import sys

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from lightgbm import LGBMClassifier
from sklearn.compose import make_column_transformer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from . import evaluate as ev
from .config import PROCESSED, ROOT
from .features import CORE, PRE_SHOT, select

CHOICE = ROOT / "rapor" / "npxg-secim.json"
TREES = (200, 400, 600, 800, 1000, 1300, 1600)
GRID = [(leaves, child) for leaves in (4, 7, 15) for child in (50, 200)]
MONOTONE = {"distance_m": -1, "angle": 1}
FULL_LEAGUES = ("Premier League", "La Liga", "Serie A", "Ligue 1")


def is_test_match(match_id: int) -> bool:
    """Maçların sabit yaklaşık %20'si. Kimliğin özetine bağlıdır; veri eklenince değişmez."""
    return int(hashlib.sha256(str(match_id).encode()).hexdigest(), 16) % 5 == 0


def load() -> pd.DataFrame:
    df = pd.read_parquet(PROCESSED / "shots.parquet")
    df = df[~df["is_penalty"] & ~df["is_shootout"]].reset_index(drop=True)
    for c in PRE_SHOT:
        if not pd.api.types.is_numeric_dtype(df[c]):
            df[c] = pd.Categorical(df[c].fillna("yok"))
    df["is_test"] = df["match_id"].map({m: is_test_match(m) for m in df["match_id"].unique()})
    return df


def is_single_team_archive(df) -> pd.Series:
    """Tek takımın maçlarından oluşan La Liga (Barcelona) sezonları."""
    return df["competition"].eq("La Liga") & df["season"].ne("2015/2016")


def lgbm(columns, leaves, child, trees, jobs=2):
    return LGBMClassifier(
        n_estimators=trees, learning_rate=0.03, num_leaves=leaves, min_child_samples=child,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0,
        monotone_constraints=[MONOTONE.get(c, 0) for c in columns],
        random_state=0, n_jobs=jobs, verbose=-1,
    )


class Logistic:
    """Temel model: geometri, kafa vuruşu etkileşimi ve kategorik bağlam."""

    def _x(self, df):
        x = select(df, "pre", CORE).copy()
        x["log_distance"] = np.log(x["distance_m"] + 0.5)
        head = x["body_part"].astype(str).eq("Head")
        x["head_distance"], x["head_angle"] = head * x["distance_m"], head * x["angle"]
        x["abs_dy"] = x.pop("dy_m").abs()
        return x

    def fit(self, df):
        x = self._x(df)
        cats = [c for c in x if isinstance(x[c].dtype, pd.CategoricalDtype)]
        prep = make_column_transformer((OneHotEncoder(handle_unknown="ignore"), cats), remainder=StandardScaler())
        self.model = make_pipeline(prep, LogisticRegression(max_iter=2000)).fit(x, df["is_goal"])
        return self

    def predict(self, df):
        return self.model.predict_proba(self._x(df))[:, 1]


class Boosted:
    def __init__(self, columns, leaves, child, trees):
        self.columns, self.args = columns, (leaves, child, trees)

    def fit(self, df):
        self.model = lgbm(self.columns, *self.args).fit(select(df, "pre", self.columns), df["is_goal"])
        return self

    def predict(self, df, trees=None):
        return self.model.predict_proba(select(df, "pre", self.columns), num_iteration=trees)[:, 1]


def folds(df, k=5):
    return list(GroupKFold(k, shuffle=True, random_state=0).split(df, groups=df["match_id"]))


def oof(make, df, train_mask=None, k=5) -> np.ndarray:
    """Her şutu, maçını görmemiş modelle tahmin eder. train_mask eğitim satırlarını daraltır."""
    keep = np.ones(len(df), bool) if train_mask is None else np.asarray(train_mask)

    def one(train, valid):
        return valid, make().fit(df.iloc[train[keep[train]]]).predict(df.iloc[valid])

    out = np.empty(len(df))
    for valid, p in Parallel(5, prefer="threads")(delayed(one)(*f) for f in folds(df, k)):
        out[valid] = p
    return out


def calibrator(kind, p, y):
    if kind == "raw":
        return lambda q: q
    if kind == "platt":
        a, b = ev.fit_logistic_line(p, y)
        return lambda q: ev.sigmoid(a + b * ev.logit(q))
    iso = IsotonicRegression(y_min=1e-4, y_max=1 - 1e-4, out_of_bounds="clip").fit(p, y)
    return iso.predict


def boosted_from(choice, name):
    c = choice[name]
    columns = CORE if name == "core" else PRE_SHOT
    return lambda: Boosted(columns, c["leaves"], c["child"], c["trees"])


def tune(dev, columns) -> tuple[dict, list]:
    """Ağaç sayısı, tek uzun eğitimin ara adımlarından okunur."""
    y = dev["is_goal"].to_numpy()

    def one(leaves, child, train, valid):
        m = Boosted(columns, leaves, child, max(TREES)).fit(dev.iloc[train])
        return leaves, child, valid, {t: m.predict(dev.iloc[valid], t) for t in TREES}

    preds = {}
    jobs = (delayed(one)(*g, *f) for g in GRID for f in folds(dev))
    for leaves, child, valid, by_tree in Parallel(5, prefer="threads")(jobs):
        for t, p in by_tree.items():
            preds.setdefault((leaves, child, t), np.empty(len(dev)))[valid] = p
    table = sorted((ev.metrics(y, p)["log_loss"], *key) for key, p in preds.items())
    loss, leaves, child, trees = table[0]
    return {"leaves": leaves, "child": child, "trees": trees, "cv_log_loss": loss}, table


def select_models() -> None:
    df = load()
    dev = df[~df["is_test"]].reset_index(drop=True)
    y = dev["is_goal"].to_numpy()
    choice, scores = {}, {"logistic": ev.metrics(y, oof(Logistic, dev))}
    for name, columns in (("core", CORE), ("360", PRE_SHOT)):
        choice[name], table = tune(dev, columns)
        print(name, choice[name], "en kötü", round(table[-1][0], 5), flush=True)

    # Kalibrasyon: dış kattaki şutlar ne modeli ne kalibratörü etkiler
    for name in ("core", "360"):
        make, parts = boosted_from(choice, name), {k: np.empty(len(dev)) for k in ("raw", "platt", "isotonic")}
        for train, valid in folds(dev):
            part = dev.iloc[train].reset_index(drop=True)
            inner, outer = oof(make, part, k=4), make().fit(part).predict(dev.iloc[valid])
            for kind, out in parts.items():
                out[valid] = calibrator(kind, inner, part["is_goal"])(outer)
        for kind, p in parts.items():
            scores[f"{name}_{kind}"] = ev.metrics(y, p)
        # Eşitliğe yakın durumda (1e-4) en basit seçenek kazanır: raw, platt, isotonic
        losses = {k: scores[f"{name}_{k}"]["log_loss"] for k in parts}
        choice[name]["calibration"] = next(k for k in parts if losses[k] <= min(losses.values()) + 1e-4)

    # Eğitim nüfusu: aynı doğrulama şutları, farklı eğitim satırları
    make = boosted_from(choice, "360")
    base = oof(make, dev)
    male, archive = dev["gender"].eq("male").to_numpy(), is_single_team_archive(dev).to_numpy()
    population = {}
    for label, train, valid in (("Kadın: yalnızca kadın verisi", ~male, ~male), ("Erkek: yalnızca erkek verisi", male, male),
                                ("Barcelona arşivi eğitimde yok", ~archive, ~archive)):
        p = oof(make, dev, train)
        population[label] = {
            "joint": ev.metrics(y[valid], base[valid]), "restricted": ev.metrics(y[valid], p[valid]),
            "diff": ev.bootstrap_diff(y[valid], p[valid], base[valid], dev.loc[valid, "match_id"])["log_loss"],
        }
    CHOICE.write_text(json.dumps({"choice": choice, "cv": scores, "population": population}, indent=2, ensure_ascii=False), "utf-8")
    print(pd.DataFrame(scores).T.round(5).to_string())
    for k, v in population.items():
        print(k, "birlikte", round(v["joint"]["log_loss"], 5), "ayrı", round(v["restricted"]["log_loss"], 5), "fark", np.round(v["diff"], 5),
              "eğim/toplam birlikte", round(v["joint"]["slope"], 3), round(v["joint"]["total_ratio"], 3))


if __name__ == "__main__":
    if sys.argv[1:] == ["select"]:
        select_models()
    elif sys.argv[1:] == ["evaluate"]:
        from .npxg_report import main

        main()
    else:
        raise SystemExit(__doc__)
