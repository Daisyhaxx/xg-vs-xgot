"""Seçilmiş npxG modellerini test maçlarında ölçer; kat dışı npxG'yi ve raporu üretir."""
import json

import numpy as np
import pandas as pd

from . import evaluate as ev
from .config import LOGO, PROCESSED, ROOT
from .features import PRE_SHOT, select
from .npxg import CHOICE, FULL_LEAGUES, Boosted, Logistic, boosted_from, calibrator, folds, load, oof

NAMES = {"logistic": "Lojistik temel model", "core": "Model-Core", "360": "Model-360", "statsbomb": "statsbomb_xg (referans)"}


def fit_predict(make, kind, train, valid):
    """Kalibratör yalnızca eğitim verisinin kat dışı tahminleriyle kurulur."""
    p = make().fit(train).predict(valid)
    if kind == "raw":
        return p
    return calibrator(kind, oof(make, train, k=4), train["is_goal"])(p)


def tr(v, digits=4):
    return f"{v:.{digits}f}".replace(".", ",").replace("-", "−")


def table(headers, rows):
    lines = [headers, ["---"] * len(headers), *rows]
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in lines)


def metric_row(label, m, n=None):
    cells = [label] + ([n] if n is not None else [])
    return cells + [tr(m["log_loss"]), tr(m["brier"]), tr(m["auc"], 3), tr(m["slope"], 2), tr(m["total_ratio"], 3), tr(m["ece"])]


def interval(d):
    return f"{tr(d[0], 5)} [{tr(d[1], 5)}; {tr(d[2], 5)}]"


def main() -> None:
    saved = json.loads(CHOICE.read_text("utf-8"))
    choice, df = saved["choice"], load()
    dev, test = (df[df["is_test"] == flag].reset_index(drop=True) for flag in (False, True))
    y = test["is_goal"].to_numpy()

    preds = {"logistic": Logistic().fit(dev).predict(test)}
    for name in ("core", "360"):
        preds[name] = fit_predict(boosted_from(choice, name), choice[name]["calibration"], dev, test)
    preds["statsbomb"] = test["statsbomb_xg"].to_numpy()
    scores = {k: ev.metrics(y, p) for k, p in preds.items()}
    diff = lambda a, b: ev.bootstrap_diff(y, preds[a], preds[b], test["match_id"])
    diffs = {(a, b): diff(a, b) for a, b in (("360", "logistic"), ("360", "core"), ("360", "statsbomb"))}

    m = scores["360"]
    criteria = [
        ("Log-loss lojistik modelden düşük", diffs["360", "logistic"]["log_loss"][2] < 0,
         "fark " + interval(diffs["360", "logistic"]["log_loss"])),
        ("Brier, statsbomb_xg'den en çok %5 kötü", m["brier"] <= 1.05 * scores["statsbomb"]["brier"],
         f"oran {tr(m['brier'] / scores['statsbomb']['brier'], 3)}"),
        ("Kalibrasyon eğimi 0,90–1,10", 0.9 <= m["slope"] <= 1.1, tr(m["slope"], 3)),
        ("Toplam tahmin / gol farkı en çok %5", abs(m["total_ratio"] - 1) <= 0.05, tr(m["total_ratio"], 3)),
    ]

    groups = {
        "Erkek": test["gender"].eq("male"), "Kadın": test["gender"].eq("female"),
        "Dört lig 2015/16": test["competition"].isin(FULL_LEAGUES) & test["season"].eq("2015/2016"),
        "Kafa": test["body_part"].eq("Head"), "Ayak": test["body_part"].isin(["Left Foot", "Right Foot"]),
        "Direkt serbest vuruş": test["shot_type"].eq("Free Kick"),
        "0–11 m": test["distance_m"].lt(11), "11–20 m": test["distance_m"].between(11, 20), "20 m üstü": test["distance_m"].gt(20),
    }
    group_rows = [metric_row(k, ev.metrics(y[g], preds["360"][g]), int(g.sum())) for k, g in groups.items()]

    league_rows = []
    for league in FULL_LEAGUES:
        out = dev["competition"].eq(league) & dev["season"].eq("2015/2016")
        # Aynı ligin tüm sezonları eğitimden çıkarılır
        train = dev[~dev["competition"].eq(league)].reset_index(drop=True)
        valid = dev[out].reset_index(drop=True)
        p = fit_predict(boosted_from(choice, "360"), choice["360"]["calibration"], train, valid)
        league_rows.append(metric_row(league, ev.metrics(valid["is_goal"], p), len(valid)))

    # Tüm maçlar için kat dışı npxG: npxGOT girdisi ve oyuncu analizleri bunu kullanır
    result = df[["shot_id", "match_id", "is_test"]].copy()
    for name in ("core", "360"):
        p = np.empty(len(df))
        for train, valid in folds(df):
            part = df.iloc[train].reset_index(drop=True)
            p[valid] = fit_predict(boosted_from(choice, name), choice[name]["calibration"], part, df.iloc[valid])
        result[f"npxg_{name}"] = p
    result.to_parquet(PROCESSED / "npxg_oof.parquet", index=False)
    full = ev.metrics(df["is_goal"], result["npxg_360"])

    model = Boosted(PRE_SHOT, *(choice["360"][k] for k in ("leaves", "child", "trees"))).fit(dev).model
    shap = np.abs(model.predict(select(test, "pre"), pred_contrib=True)[:, :-1]).mean(axis=0)
    top = pd.Series(shap, PRE_SHOT).sort_values(ascending=False).head(10)

    head = ["Log-loss", "Brier", "AUC", "Eğim", "Tahmin/gol", "ECE"]
    pop_rows = [[k, tr(v["joint"]["log_loss"]), tr(v["restricted"]["log_loss"]), interval(v["diff"])] for k, v in saved["population"].items()]
    out = ROOT / "rapor" / "npxg-sonuclari.md"
    out.write_text("\n\n".join([
        "# npxG modeli sonuçları",
        LOGO + "\n\nVeri kaynağı: StatsBomb Open Data",
        "Bu dosya `python -m xgot.npxg evaluate` ile üretilir. Seçim yalnızca geliştirme maçlarında yapıldı; test maçları seçime girmedi.",
        f"Geliştirme: {dev['match_id'].nunique()} maç, {len(dev)} şut. Test: {test['match_id'].nunique()} maç, {len(test)} şut, {int(y.sum())} gol.",
        "## Test sonuçları", table(["Model", *head], [metric_row(NAMES[k], v) for k, v in scores.items()]),
        "## Başarı ölçütleri (Model-360)", table(["Ölçüt", "Sonuç", "Değer"], [[a, "Karşılandı" if ok else "**Karşılanmadı**", v] for a, ok, v in criteria]),
        "## Model farkları", "Negatif değer Model-360'ın lehinedir. Aralıklar maç bazlı bootstrap ile %95.",
        table(["Karşılaştırma", "Log-loss farkı", "Brier farkı"], [[f"Model-360 − {NAMES[b]}", interval(d["log_loss"]), interval(d["brier"])] for (_, b), d in diffs.items()]),
        "## Alt gruplar (Model-360, test)", table(["Grup", "Şut", *head], group_rows),
        "## Lig dışarıda bırakma (Model-360, geliştirme)", table(["Eğitimde olmayan lig", "Şut", *head], league_rows),
        "## Eğitim nüfusu (geliştirme)", "Pozitif fark, tüm veriyle eğitmenin daha iyi olduğunu gösterir.",
        table(["Kısıtlama", "Tüm veri log-loss", "Kısıtlı log-loss", "Fark"], pop_rows),
        "## En etkili öznitelikler (ortalama |SHAP|, log-odds)", table(["Öznitelik", "Etki"], [[f"`{k}`", tr(v, 3)] for k, v in top.items()]),
        "## Kat dışı npxG", f"`data/processed/npxg_oof.parquet`, {len(result)} şut. Tüm veride log-loss {tr(full['log_loss'])}, tahmin/gol {tr(full['total_ratio'], 3)}.",
        "## Seçilen ayarlar", table(["Model", "Yaprak", "En az şut", "Ağaç", "Kalibrasyon"], [[NAMES[k], c["leaves"], c["child"], c["trees"], c["calibration"]] for k, c in choice.items()]),
    ]) + "\n", "utf-8")
    print(out.read_text("utf-8"))


if __name__ == "__main__":
    main()
