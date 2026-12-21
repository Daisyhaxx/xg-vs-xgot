"""Oyuncu ve kaleci analizleri: S1, S2, S3, S5.

Kullanım: uv run python -m xgot.players
"""
import json

import numpy as np
import pandas as pd

from . import evaluate as ev
from . import npxg, npxgot
from . import reliability as rel
from .config import LOGO, PROCESSED, ROOT
from .npxg_report import fit_predict, table, tr

# S1 için önceden sabitlenen tanım
MIN_SHOTS = 50
NEAR_LINE_X = 118.5
MIN_FACED = 60  # S5: karşılanan isabetli şut


def load() -> pd.DataFrame:
    df = npxg.load()
    oof = pd.read_parquet(PROCESSED / "npxgot_oof.parquet")[["shot_id", "npxg", "npxgot", "sga"]]
    df = df.merge(oof, on="shot_id", validate="1:1")
    df["gxg"] = df["is_goal"] - df["npxg"]
    df["gxgot"] = df["is_goal"] - df["npxgot"]
    df["main"] = df["competition"].isin(npxg.FULL_LEAGUES) & df["season"].eq("2015/2016")
    return df


def near_line_subset(df) -> pd.DataFrame:
    """Kale çizgisinden uzakta kaydedilen kurtarışlar atılır, iki model de kalan şutlara göre yeniden kurulur."""
    far = df["on_target"] & ~df["is_goal"] & df["end_x"].lt(NEAR_LINE_X)
    d = df[~far].reset_index(drop=True).rename(columns={"npxg": "npxg_oof"})
    choice = json.loads(npxgot.CHOICE.read_text("utf-8"))["choice"]
    d["npxg_oof"] = npxg.oof(npxgot.OnlyNpxg, d)
    pos = np.flatnonzero(d["on_target"])
    post = np.zeros(len(d))
    post[pos] = npxg.oof(npxgot.make_from(choice), d.iloc[pos].reset_index(drop=True))
    return d.assign(sga=post - d["npxg_oof"], gxg=d["is_goal"] - d["npxg_oof"], gxgot=d["is_goal"] - post)


def split_analysis(df, min_shots=MIN_SHOTS) -> dict:
    halves, index = rel.half_means(df, ["sga", "gxg", "gxgot"], min_shots)
    s, g, r = halves["sga"], halves["gxg"], halves["gxgot"]
    pairs = {"sga": (s, s), "gxg": (g, g), "gxgot": (r, r), "sga_to_gxg": (s, g)}
    boot = rel.bootstrap_split(pairs)
    boot["diff"], boot["pred_diff"] = boot["sga"] - boot["gxg"], boot["sga_to_gxg"] - boot["gxg"]
    point = {k: rel.split_corr(*v) for k, v in pairs.items()}
    point |= {"diff": point["sga"] - point["gxg"], "pred_diff": point["sga_to_gxg"] - point["gxg"]}
    return {"players": len(index), **{k: (point[k], *np.percentile(boot[k], [2.5, 97.5])) for k in point}}


def ci(v, digits=2):
    return f"{tr(v[0], digits)} [{tr(v[1], digits)}; {tr(v[2], digits)}]"


def component_row(label, values, groups):
    c, b = rel.variance_components(values, groups), rel.bootstrap_components(values, groups)
    lo, hi = np.percentile(b["tau"], [2.5, 97.5])
    n_lo, n_hi = np.percentile(b["n_star"].clip(upper=1e9), [2.5, 97.5])
    shots = lambda v: "belirsiz" if not np.isfinite(v) or v > 5000 else f"{v:.0f}"
    return [label, tr(c["sigma"], 3), f"{tr(c['tau'], 4)} [{tr(lo, 4)}; {tr(hi, 4)}]", f"{shots(c['n_star'])} [{shots(n_lo)}; {shots(n_hi)}]"]


def season_pairs(df, min_shots=20) -> list:
    """FA WSL'de art arda sezonlar (keşifsel)."""
    d = df[df["competition"].eq("FA Women's Super League")]
    rows = []
    for a, b in (("2018/2019", "2019/2020"), ("2019/2020", "2020/2021")):
        t = [d[d["season"].eq(s)].groupby("player_id")[["sga", "gxg"]].agg(["mean", "size"]) for s in (a, b)]
        both = t[0].add_suffix("_1", axis=1).join(t[1].add_suffix("_2", axis=1), how="inner")
        both = both[(both["sga_1", "size_1"] >= min_shots) & (both["sga_2", "size_2"] >= min_shots)]
        r = [np.corrcoef(both[f"{m}_1", "mean_1"], both[f"{m}_2", "mean_2"])[0, 1] for m in ("sga", "gxg")]
        rows.append([f"{a} → {b}", len(both), tr(r[0], 2), tr(r[1], 2)])
    return rows


def names(df, key, label):
    return df.groupby(key)[label].first()


def main() -> None:
    df = load()
    main_df = df[df["main"]].reset_index(drop=True)
    sections = ["# Oyuncu ve kaleci analizleri", LOGO + "\n\nVeri kaynağı: StatsBomb Open Data",
                "Bu dosya `python -m xgot.players` ile üretilir. Ana örneklem: Premier League, La Liga, Serie A ve Ligue 1, 2015/16, penaltı dışı şutlar. Köşeli parantezler %95 aralıktır."]

    # --- S1
    scopes = [("Dört lig, ≥ 50 şut (**birincil**)", main_df, 50), ("Dört lig, ≥ 30 şut", main_df, 30), ("Dört lig, ≥ 80 şut", main_df, 80),
              ("Tüm veri, ≥ 50 şut", df, 50), ("Yalnızca çizgiye yakın kurtarışlar, dört lig, ≥ 50", (near := near_line_subset(df))[near["main"]].reset_index(drop=True), 50)]
    results = [(label, split_analysis(d, n)) for label, d, n in scopes]
    primary = results[0][1]
    verdict = "desteklendi" if primary["diff"][1] > 0 else "desteklenmedi"
    sections += ["## S1. SGA, Gol − npxG'den daha güvenilir mi?", f"**Önceden tanımlanan ana hipotez {verdict}:** güvenilirlik farkı {ci(primary['diff'])}.",
                 table(["Örneklem", "Oyuncu", "SGA", "Gol − npxG", "Fark"], [[k, r["players"], ci(r["sga"]), ci(r["gxg"]), ci(r["diff"])] for k, r in results]),
                 "Değerler, oyuncunun maçları rastgele ikiye bölündüğünde yarılar arasındaki korelasyondur.",
                 "### SGA gelecekteki Gol − npxG'yi daha iyi öngörüyor mu?",
                 table(["Örneklem", "SGA → Gol − npxG", "Gol − npxG → Gol − npxG", "Fark"], [[k, ci(r["sga_to_gxg"]), ci(r["gxg"]), ci(r["pred_diff"])] for k, r in results]),
                 "### Gereken şut sayısı",
                 table(["Metrik", "Şut başına gürültü (σ)", "Gerçek oyuncu farkı (τ)", "Güvenilirlik 0,50 için şut"],
                       [component_row(f"{m}, {s}", d[c], d["player_id"]) for s, d in (("dört lig", main_df), ("tüm veri", df)) for m, c in (("SGA", "sga"), ("Gol − npxG", "gxg"), ("Gol − npxGOT", "gxgot"))]),
                 "### FA WSL, art arda sezonlar (keşifsel, iki sezonda da ≥ 20 şut)", table(["Sezonlar", "Oyuncu", "SGA", "Gol − npxG"], season_pairs(df))]

    # --- S2
    d = main_df.dropna(subset=["keeper_id"])
    on = d[d["on_target"]]
    models = [("Gol, npxG'ye göre (tüm şutlar)", rel.CrossedLogit(d["is_goal"], d["npxg"], d["player_id"], d["keeper_id"]).fit()),
              ("Gol, npxGOT'a göre (isabetli şutlar)", keeper_model := rel.CrossedLogit(on["is_goal"], on["npxgot"], on["player_id"], on["keeper_id"]).fit())]
    g = main_df.groupby("player_id")[["gxg", "sga", "gxgot"]].sum()[main_df.groupby("player_id").size() >= MIN_SHOTS]
    share = np.cov(g["sga"], g["gxg"])[0, 1] / g["gxg"].var()
    over = g[g["gxg"] > 0].sum()
    # LR, varyans sınırda (0) olduğu için ½χ²₀ + ½χ²₁ karışımıyla karşılaştırılır; %5 eşiği 2,71
    sections += ["## S2. Beklenti üstü gol kimden geliyor?",
                 f"En az {MIN_SHOTS} şutu olan {len(g)} oyuncuda Gol − npxG varyansındaki SGA payı %{tr(100 * share, 0)}; kalanı Gol − npxGOT. Beklentinin üstünde gol atan {int((g['gxg'] > 0).sum())} oyuncunun toplam fazlası {tr(over['gxg'], 0)} gol; bunun {tr(over['sga'], 0)} golü SGA'dan, {tr(over['gxgot'], 0)} golü Gol − npxGOT'tan geliyor.",
                 table(["Model", "Şutör etkisi (SS, log-odds)", "Şutör LR", "Kaleci etkisi (SS, log-odds)", "Kaleci LR"],
                       [[k, tr(m.sd_shooter, 3), tr(max(m.lr_shooter, 0), 1), tr(m.sd_keeper, 3), tr(max(m.lr_keeper, 0), 1)] for k, m in models]),
                 "LR 2,71'i aşarsa etki %5 düzeyinde sıfırdan ayrışır."]

    # --- S3
    comp = rel.variance_components(main_df["sga"], main_df["player_id"])
    best = rel.shrink(main_df["sga"], main_df["player_id"], comp)
    best = best[best["n"] >= MIN_SHOTS].copy()
    best["p10"] = rel.top_probability(best)
    agg = main_df.groupby("player_id").agg(player=("player", "first"), team=("team", "first"), gxg=("gxg", "sum"), goals=("is_goal", "sum"))
    best = best.join(agg).sort_values("eb", ascending=False)
    best.to_parquet(PROCESSED / "finishers.parquet")
    sections += ["## S3. En verimli bitiriciler (2015/16)", "SGA oyuncunun şut sayısına göre ortalamaya daraltılmıştır. Son sütun, oyuncunun gerçekten ilk 10'da olma olasılığıdır; "
                 f"en az {MIN_SHOTS} şutu olan {len(best)} oyuncudan rastgele biri için bu %{1000 / len(best):.0f} olurdu. **Bu tablo kesin bir sıralama değildir.**",
                 table(["Oyuncu", "Takım", "Şut", "Gol", "Toplam SGA", "Gol − npxG", "Daraltılmış SGA/100 şut", "İlk 10 olasılığı"],
                       [[r.player, r.team, int(r.n), int(r.goals), tr(r.total, 1), tr(r.gxg, 1), ci((100 * r.eb, 100 * (r.eb - 1.96 * r.sd), 100 * (r.eb + 1.96 * r.sd)), 1), f"%{100 * r.p10:.0f}"] for r in best.head(15).itertuples()])]

    volume = df.groupby("player_id").agg(player=("player", "first"), n=("sga", "size"), sga=("sga", "mean"), sga_sd=("sga", "std"), gxg=("gxg", "mean"), gxg_sd=("gxg", "std"))
    volume = volume[volume["n"] >= 200].sort_values("n", ascending=False)
    per100 = lambda m, s, n: ci(tuple(100 * (m + z * s / n**0.5) for z in (0, -1.96, 1.96)), 1)
    sections += ["### Çok şutlu oyuncular (tüm veri, ≥ 200 şut, keşifsel)", "Daraltılmamış değerler, 100 şut başına. Barcelona arşivi nedeniyle örneklem seçilmiştir; birden çok oyuncuya bakıldığı için tek tek aralıklar kanıt sayılmaz.",
                 table(["Oyuncu", "Şut", "SGA", "Gol − npxG"], [[r.player, r.n, per100(r.sga, r.sga_sd, r.n), per100(r.gxg, r.gxg_sd, r.n)] for r in volume.itertuples()])]

    # --- S5
    saved = -on["gxgot"]
    kc = rel.variance_components(saved, on["keeper_id"])
    keep = rel.shrink(saved, on["keeper_id"], kc)
    keep = keep[keep["n"] >= MIN_FACED].copy()
    keep["p10"] = rel.top_probability(keep)
    keep = keep.join(on.groupby("keeper_id").agg(keeper=("keeper", "first"), conceded=("is_goal", "sum"))).sort_values("eb", ascending=False)
    halves, idx = rel.half_means(on.assign(saved=saved, player_id=on["keeper_id"].astype(int)).reset_index(drop=True), ["saved"], MIN_FACED)
    boot = rel.bootstrap_split({"k": (halves["saved"], halves["saved"])})["k"]
    r_keep = (rel.split_corr(halves["saved"], halves["saved"]), *np.percentile(boot, [2.5, 97.5]))
    sections += ["## S5. En çok gol önleyen kaleciler (2015/16)", f"En az {MIN_FACED} isabetli şut karşılayan {len(keep)} kaleci; penaltılar ve kendi kalesine goller hariç. Yarıya bölme güvenilirliği {ci(r_keep)}. Rastgele bir kaleci için ilk 10 olasılığı %{1000 / len(keep):.0f} olurdu.",
                 table(["Metrik", "Şut başına gürültü (σ)", "Gerçek kaleci farkı (τ)", "Güvenilirlik 0,50 için şut"], [component_row("npxGOT − yenilen gol", saved, on["keeper_id"])]),
                 table(["Kaleci", "İsabetli şut", "Yenilen gol", "Önlenen gol", "Daraltılmış, 100 şutta", "İlk 10 olasılığı"],
                       [[r.keeper, int(r.n), int(r.conceded), tr(r.total, 1), ci((100 * r.eb, 100 * (r.eb - 1.96 * r.sd), 100 * (r.eb + 1.96 * r.sd)), 1), f"%{100 * r.p10:.0f}"] for r in keep.head(10).itertuples()])]
    keep.to_parquet(PROCESSED / "keepers.parquet")

    out = ROOT / "rapor" / "oyuncu-analizleri.md"
    out.write_text("\n\n".join(sections) + "\n", "utf-8")
    print(out.read_text("utf-8"))


if __name__ == "__main__":
    main()
