"""npxGOT'u test maçlarında ölçer, karar noktasını değerlendirir ve kat dışı SGA tablosunu üretir."""
import json

import numpy as np
import pandas as pd

from . import evaluate as ev
from . import npxg
from .config import LOGO, PROCESSED, ROOT
from .npxg_report import fit_predict, interval, metric_row, table, tr
from .npxgot import CHOICE, HEIGHT, SGA_CORRELATION, OnlyNpxg, columns_for, make_from, npxg_maker, with_npxg

MIN_SHOTS = 50


def player_sga(df, npxgot) -> pd.Series:
    """Dört ligin 2015/16 sezonunda en az MIN_SHOTS şutu olan oyuncuların şut başına SGA'sı."""
    keep = df["competition"].isin(npxg.FULL_LEAGUES) & df["season"].eq("2015/2016")
    g = (npxgot - df["npxg_oof"])[keep].groupby(df.loc[keep, "player_id"])
    return g.mean()[g.size() >= MIN_SHOTS]


def oof_all(df, make, kind, trainable=None) -> pd.Series:
    """Tüm şutlar için kat dışı npxGOT. trainable eğitime girebilecek şutları daraltır."""
    on = df[df["on_target"]]
    pos = on.reset_index(drop=True)
    keep = np.ones(len(pos), bool) if trainable is None else trainable[df["on_target"]].to_numpy()
    p = np.empty(len(pos))
    for train, valid in npxg.folds(pos):
        part = pos.iloc[train[keep[train]]].reset_index(drop=True)
        p[valid] = fit_predict(make, kind, part, pos.iloc[valid])
    return pd.Series(p, on.index).reindex(df.index, fill_value=0.0)


def main() -> None:
    saved = json.loads(CHOICE.read_text("utf-8"))
    choice, df = saved["choice"], npxg.load()
    kind, make = choice["calibration"], make_from(choice)
    dev, test = (df[df["is_test"] == flag].reset_index(drop=True) for flag in (False, True))
    test = test.assign(npxg_oof=npxg_maker()().fit(dev).predict(test))
    dev = with_npxg(dev)

    dev_on, on = dev[dev["on_target"]].reset_index(drop=True), test[test["on_target"]].reset_index(drop=True)
    y = on["is_goal"].to_numpy()
    preds = {"Yalnızca npxG": OnlyNpxg().fit(dev_on).predict(on), "npxGOT": fit_predict(make, kind, dev_on, on)}
    scores = {k: ev.metrics(y, p) for k, p in preds.items()}
    diff = ev.bootstrap_diff(y, preds["npxGOT"], preds["Yalnızca npxG"], on["match_id"])
    m = scores["npxGOT"]

    # Tüm veri: oyuncu analizlerinin kullanacağı tablo ve duyarlılık senaryoları
    full = df.merge(pd.read_parquet(PROCESSED / "npxg_oof.parquet")[["shot_id", "npxg_360"]], on="shot_id", validate="1:1")
    full = full.rename(columns={"npxg_360": "npxg_oof"})
    base = oof_all(full, make, kind)
    result = full[["shot_id", "match_id", "player_id", "is_goal", "on_target"]].assign(npxg=full["npxg_oof"], npxgot=base)
    result["sga"] = result["npxgot"] - result["npxg"]
    result.to_parquet(PROCESSED / "npxgot_oof.parquet", index=False)

    ref, height_corr, rows = player_sga(full, base), [], []

    def compare(label, series):
        other = player_sga(full, series)
        r = float(np.corrcoef(ref, other)[0, 1])
        top = len(set(ref.nlargest(20).index) & set(other.nlargest(20).index))
        rows.append([label, tr(r, 3), f"{top}/20", tr(float((ref - other).abs().max()), 3)])
        return r

    for height in HEIGHT:
        if height != choice["height"]:
            height_corr.append(compare(f"Yükseklik: {height}", oof_all(full, make_from(choice, height=height), kind)))
    unreliable = full["y_method"].eq("short") | full["y_outside"]
    compare("Yönü güvenilmez şutlar eğitim dışında", oof_all(full, make, kind, ~unreliable))
    no_deflection = make_from(choice, deflected=not choice["deflected"])
    compare("Sekme bilgisi " + ("yok" if choice["deflected"] else "var"), oof_all(full, no_deflection, kind))
    gol_xg = player_sga(full, full["is_goal"].astype(float))
    compare("Gol − npxG (karşılaştırma için)", full["is_goal"].astype(float))

    checks = [
        ("Log-loss, yalnızca npxG'den düşük", diff["log_loss"][2] < 0, "fark " + interval(diff["log_loss"])),
        ("Brier, yalnızca npxG'den düşük", diff["brier"][2] < 0, "fark " + interval(diff["brier"])),
        ("Kalibrasyon eğimi 0,90–1,10", 0.9 <= m["slope"] <= 1.1, tr(m["slope"], 3)),
        ("Toplam tahmin / gol farkı en çok %5", abs(m["total_ratio"] - 1) <= 0.05, tr(m["total_ratio"], 3)),
        ("Sızıntı alarmı: AUC 0,95 altında", m["auc"] < 0.95, tr(m["auc"], 3)),
        (f"z seçenekleri arasında oyuncu SGA korelasyonu en az {tr(SGA_CORRELATION, 2)}", min(height_corr) >= SGA_CORRELATION, "en düşük " + tr(min(height_corr), 3)),
    ]
    p = preds["npxGOT"]
    groups = {
        "Erkek": on["gender"].eq("male"), "Kadın": on["gender"].eq("female"),
        "Kafa": on["body_part"].eq("Head"), "Ayak": on["body_part"].isin(["Left Foot", "Right Foot"]),
        "0–11 m": on["distance_m"].lt(11), "11–20 m": on["distance_m"].between(11, 20), "20 m üstü": on["distance_m"].gt(20),
        "Yerden (z < 0,6 m)": on["goal_z_m"].lt(0.6), "Yüksek (z > 1,8 m)": on["goal_z_m"].gt(1.8),
        "Direğe yakın (1 m içinde)": on["goal_y_abs"].gt(2.66),
    }
    # Uzatma mesafesi arttıkça kurtarışların golden ayrılması kolaylaşıyor mu?
    all_on, p_all = full[full["on_target"]], base[full["on_target"]]
    goal = all_on["is_goal"]
    ends = {"≥ 119,5 (çizgide)": all_on["end_x"].ge(119.5), "118,5–119,5": all_on["end_x"].ge(118.5) & all_on["end_x"].lt(119.5),
            "117–118,5": all_on["end_x"].ge(117) & all_on["end_x"].lt(118.5), "< 117": all_on["end_x"].lt(117)}
    end_rows = []
    for label, mask in ends.items():
        s = mask & ~goal
        end_rows.append([label, int(s.sum()), tr(all_on.loc[s, "npxg_oof"].mean(), 3), tr(p_all[s].mean(), 3),
                         tr(ev.roc_auc_score(goal[s | goal], p_all[s | goal]), 3)])

    head = ["Log-loss", "Brier", "AUC", "Eğim", "Tahmin/gol", "ECE"]
    out = ROOT / "rapor" / "npxgot-sonuclari.md"
    out.write_text("\n\n".join([
        "# npxGOT modeli sonuçları", LOGO + "\n\nVeri kaynağı: StatsBomb Open Data",
        "Bu dosya `python -m xgot.npxgot evaluate` ile üretilir. Seçim yalnızca geliştirme maçlarında yapıldı.",
        f"Geliştirme: {len(dev_on)} isabetli şut. Test: {on['match_id'].nunique()} maç, {len(on)} isabetli şut, {int(y.sum())} gol.",
        "## Test sonuçları", table(["Model", *head], [metric_row(k, v) for k, v in scores.items()]),
        "## Karar noktası", table(["Ölçüt", "Sonuç", "Değer"], [[a, "Karşılandı" if ok else "**Karşılanmadı**", v] for a, ok, v in checks]),
        "## Seçim adımları (geliştirme)", table(["Seçenek", *head], [metric_row(k, v) for k, v in saved["cv"].items()]),
        "## Alt gruplar (test)", table(["Grup", "Şut", *head], [metric_row(k, ev.metrics(y[g], p[g]), int(g.sum())) for k, g in groups.items()]),
        f"## Oyuncu SGA duyarlılığı\n\nDört lig 2015/16, en az {MIN_SHOTS} şutu olan {len(ref)} oyuncu. Şut başına SGA'nın standart sapması {tr(float(ref.std()), 4)}; Gol − npxG için {tr(float(gol_xg.std()), 4)}.",
        table(["Senaryo", "Korelasyon", "İlk 20 ortak", "En büyük fark"], rows),
        "## Kurtarışın kaydedildiği yere göre ayrışma (tüm veri, kat dışı)",
        "Çizgide kaydedilen kurtarışlarda uzatma gerekmez. Diğer satırların AUC'si daha yüksekse farkın bir bölümü uzatma yönteminden gelebilir; bu tablo iki etkiyi ayırmaz.",
        table(["Bitiş x", "Kurtarış", "Ort. npxG", "Ort. npxGOT", "Tüm gollere karşı AUC"], end_rows),
        "## Seçilen model", f"Sütunlar: {', '.join(f'`{c}`' for c in columns_for(choice))}.",
        f"{choice['leaves']} yaprak, en az {choice['child']} şut, {choice['trees']} ağaç, kalibrasyon: {kind}.",
        f"Kat dışı tablo: `data/processed/npxgot_oof.parquet`. Tüm penaltı dışı şutlarda toplam npxG {result['npxg'].sum():.0f}, npxGOT {result['npxgot'].sum():.0f}, gol {int(result['is_goal'].sum())}.",
    ]) + "\n", "utf-8")
    print(out.read_text("utf-8"))


if __name__ == "__main__":
    main()
