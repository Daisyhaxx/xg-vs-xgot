"""Barcelona arşivinin eğitimde olması Messi'nin ve diğer oyuncuların SGA'sını değiştiriyor mu?

Kullanım: uv run python -m xgot.bias
"""
import json

import numpy as np

from . import npxg, npxgot
from .config import LOGO, ROOT
from .npxg_report import table, tr
from .players import MIN_SHOTS, load

MESSI = 5503


def without_archive(df):
    """Arşiv maçları hiçbir eğitim katına girmez; tüm şutlar yine kat dışı tahmin edilir."""
    keep = ~npxg.is_single_team_archive(df)
    d = df.assign(npxg_oof=npxg.oof(npxgot.npxg_maker(), df, keep))
    pos = np.flatnonzero(d["on_target"])
    post = np.zeros(len(d))
    choice = json.loads(npxgot.CHOICE.read_text("utf-8"))["choice"]
    post[pos] = npxg.oof(npxgot.make_from(choice), d.iloc[pos].reset_index(drop=True), keep.iloc[pos])
    return d["npxg_oof"].to_numpy(), post


def main() -> None:
    df = load()
    pre, post = without_archive(df)
    df["sga_clean"], df["gxg_clean"] = post - pre, df["is_goal"] - pre
    messi = df[df["player_id"].eq(MESSI)]
    assert messi["player"].str.contains("Messi").all() and len(messi)
    m = df[df["main"]]
    g = m.groupby("player_id")[["sga", "sga_clean"]].mean()[m.groupby("player_id").size() >= MIN_SHOTS]
    top = [set(g[c].nlargest(20).index) for c in g]
    per100 = lambda c: tr(100 * messi[c].mean(), 2)
    out = ROOT / "rapor" / "barcelona-yanliligi.md"
    out.write_text("\n\n".join([
        "# Barcelona arşivinin etkisi", LOGO + "\n\nVeri kaynağı: StatsBomb Open Data",
        "Bu dosya `python -m xgot.bias` ile üretilir. İkinci sütunda arşiv maçları iki modelin de eğitiminden çıkarılmıştır.",
        table(["Messi, 100 şut başına", "Arşiv eğitimde", "Arşiv eğitim dışında"], [["SGA", per100("sga"), per100("sga_clean")], ["Gol − npxG", per100("gxg"), per100("gxg_clean")]]),
        f"Messi: {len(messi)} şut; tüm verideki şutların %{tr(100 * len(messi) / len(df), 1)} kadarı.",
        f"Dört ligde en az {MIN_SHOTS} şutu olan {len(g)} oyuncuda iki SGA'nın korelasyonu {tr(g.corr().iloc[0, 1], 3)}; ilk 20'de ortak oyuncu {len(top[0] & top[1])}.",
    ]) + "\n", "utf-8")
    print(out.read_text("utf-8"))


if __name__ == "__main__":
    main()
