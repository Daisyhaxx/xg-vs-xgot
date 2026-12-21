"""Sonuç raporunun grafikleri: rapor/img/*.svg, İngilizce sürümleri *-en.svg. Tek tek şut konumu içermezler.

Kullanım: uv run python -m xgot.figures   (matplotlib geliştirme bağımlılığıdır)
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from .config import ROOT
from .players import MIN_SHOTS, load, split_analysis

OUT = ROOT / "rapor" / "img"
BLUE, ORANGE, INK, MUTED, GRID, AXIS = "#257de0", "#f47230", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
RAMP = LinearSegmentedColormap.from_list("mavi", ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"])
plt.rcParams.update({
    "font.family": "Segoe UI", "font.size": 9, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED,
    "ytick.color": MUTED, "axes.edgecolor": AXIS, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.titlesize": 10,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "svg.hashsalt": "xgot",
})


EN = {
    "npxG, tüm şutlar": "npxG, all shots", "npxGOT, isabetli şutlar": "npxGOT, shots on target",
    "Ortalama tahmin": "Mean prediction", "Gerçekleşen gol oranı": "Observed goal rate",
    "kusursuz kalibrasyon": "perfect calibration",
    "Dört lig, ≥ 50 şut\n(birincil)": "Four leagues, ≥ 50 shots\n(primary)", "Dört lig, ≥ 30 şut": "Four leagues, ≥ 30 shots",
    "Dört lig, ≥ 80 şut": "Four leagues, ≥ 80 shots", "Tüm veri, ≥ 50 şut": "All data, ≥ 50 shots",
    "Gol − npxG": "Goals − npxG", "güvenilir sayılan düzey: 0,50": "level treated as reliable: 0.50",
    "Yarılar arası korelasyon (çizgiler %95 aralık)": "Correlation between halves (lines: 95% interval)",
    "bant: beceri farkı hiç olmasa\nşansın %95 aralığı": "band: 95% range of chance\nif skill did not differ at all",
    "Penaltı dışı şut sayısı (logaritmik)": "Non-penalty shots (log scale)", "100 şut başına SGA (gol)": "SGA per 100 shots (goals)",
    "Kale merkezine uzaklık (m), şutörün gözünden": "Distance from goal centre (m), shooter's view",
    "Yükseklik (m)": "Height (m)", "Ortalama npxGOT": "Mean npxGOT",
}
EN |= {"1.000": "1,000", "2.500": "2,500"}
LANG = "tr"


def tx(text):
    return text if LANG == "tr" else EN[text]


def num(value, digits):
    text = f"{value:.{digits}f}".replace("-", "−")
    return text.replace(".", ",") if LANG == "tr" else text


def comma(axis, digits):
    axis.set_major_formatter(lambda v, _: num(v, digits))


def save(fig, name):
    name += "" if LANG == "tr" else "-en"
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight", metadata={"Date": None})
    plt.close(fig)


def calibration(df):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.3), sharey=True)
    on = df[df["on_target"]]
    for ax, d, c, title in ((axes[0], df, "npxg", "npxG, tüm şutlar"), (axes[1], on, "npxgot", "npxGOT, isabetli şutlar")):
        g = d.groupby(pd.qcut(d[c], 15, duplicates="drop"), observed=True)
        ax.plot([0, 1], [0, 1], color=MUTED, lw=1.5, ls=(0, (4, 3)))
        ax.plot(g[c].mean(), g["is_goal"].mean(), "o", ms=7, color=BLUE, mec="white", mew=1.2)
        ax.set(title=tx(title), xlabel=tx("Ortalama tahmin"), xlim=(0, 1), ylim=(0, 1))
        comma(ax.xaxis, 1), comma(ax.yaxis, 1)
    axes[0].set_ylabel(tx("Gerçekleşen gol oranı"))
    axes[0].text(0.62, 0.5, tx("kusursuz kalibrasyon"), color=MUTED, fontsize=8)
    save(fig, "kalibrasyon")


def reliability(df):
    main = df[df["main"]].reset_index(drop=True)
    scopes = [("Dört lig, ≥ 50 şut\n(birincil)", main, 50), ("Dört lig, ≥ 30 şut", main, 30),
              ("Dört lig, ≥ 80 şut", main, 80), ("Tüm veri, ≥ 50 şut", df, 50)]
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    for i, (_, d, n) in enumerate(scopes):
        r = split_analysis(d, n)
        for key, color, shift, label in (("sga", BLUE, -0.14, "SGA"), ("gxg", ORANGE, 0.14, "Gol − npxG")):
            v, lo, hi = r[key]
            ax.plot([lo, hi], [i + shift] * 2, color=color, lw=2, solid_capstyle="round")
            ax.plot(v, i + shift, "o", ms=8, color=color, mec="white", mew=1.5, label=(label if key == "sga" else tx(label)) if i == 0 else None)
    ax.axvline(0, color=AXIS, lw=1)
    ax.axvline(0.5, color=MUTED, lw=1.5, ls=(0, (4, 3)))
    ax.text(0.49, 3.45, tx("güvenilir sayılan düzey: 0,50"), color=MUTED, fontsize=8, ha="right")
    ax.set(yticks=range(len(scopes)), yticklabels=[tx(s[0]) for s in scopes], xlim=(-0.25, 0.6), ylim=(3.6, -0.5),
           xlabel=tx("Yarılar arası korelasyon (çizgiler %95 aralık)"))
    ax.grid(axis="y", visible=False)
    comma(ax.xaxis, 1)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1), ncols=2)
    save(fig, "guvenilirlik")


def funnel(df):
    g = df.groupby("player_id").agg(player=("player", "first"), n=("sga", "size"), sga=("sga", "mean"))
    g = g[g["n"] >= MIN_SHOTS]
    mu, sigma = df["sga"].mean(), df["sga"].std()
    x = np.geomspace(MIN_SHOTS, 3000, 200)
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    band = 100 * 1.96 * sigma / np.sqrt(x)
    ax.fill_between(x, 100 * mu - band, 100 * mu + band, color=BLUE, alpha=0.1, lw=0)
    ax.axhline(100 * mu, color=AXIS, lw=1)
    ax.plot(g["n"], 100 * g["sga"], "o", ms=5, color=BLUE, mec="white", mew=0.7)
    messi = g[g["player"].str.contains("Messi")].iloc[0]
    ax.annotate("Messi", (messi["n"], 100 * messi["sga"]), xytext=(0, 9), textcoords="offset points", ha="center", weight="bold")
    ax.text(420, -5.6, tx("bant: beceri farkı hiç olmasa\nşansın %95 aralığı"), color=MUTED, fontsize=8)
    ax.set(xscale="log", xlabel=tx("Penaltı dışı şut sayısı (logaritmik)"), ylabel=tx("100 şut başına SGA (gol)"))
    ax.set_xticks([50, 100, 200, 500, 1000, 2500], ["50", "100", "200", "500", tx("1.000"), tx("2.500")])
    ax.minorticks_off()
    comma(ax.yaxis, 0)
    inside = ((g["sga"] - mu).abs() <= 1.96 * sigma / g["n"] ** 0.5).mean()
    print(f"huni: {len(g)} oyuncu, bant içinde %{100 * inside:.1f}")
    save(fig, "huni")


def goal_mouth(df):
    on = df[df["on_target"]]
    ys, zs = np.linspace(-3.66, 3.66, 7), np.array([0, 0.61, 1.22, 1.83, 2.44])
    row = np.clip(np.digitize(on["goal_z_m"], zs) - 1, 0, 3)
    col = np.clip(np.digitize(on["goal_y_m"], ys) - 1, 0, 5)
    value = on.groupby([row, col])["npxgot"].mean().unstack().to_numpy()
    fig, ax = plt.subplots(figsize=(7.2, 2.7))
    mesh = ax.pcolormesh(ys, zs, value, cmap=RAMP, vmin=0, vmax=0.8, edgecolors="white", linewidth=2)
    for i in range(4):
        for j in range(6):
            ax.text((ys[j] + ys[j + 1]) / 2, (zs[i] + zs[i + 1]) / 2, num(value[i, j], 2),
                    ha="center", va="center", color="white" if value[i, j] > 0.36 else INK)
    ax.set(xlabel=tx("Kale merkezine uzaklık (m), şutörün gözünden"), ylabel=tx("Yükseklik (m)"), aspect="equal", yticks=zs)
    ax.grid(visible=False)
    comma(ax.yaxis, 1), comma(ax.xaxis, 0)
    bar = fig.colorbar(mesh, ax=ax, fraction=0.02, pad=0.02, label=tx("Ortalama npxGOT"))
    comma(bar.ax.yaxis, 1)
    bar.outline.set_visible(False)
    save(fig, "kale-agzi")


def main() -> None:
    global LANG
    OUT.mkdir(parents=True, exist_ok=True)
    df = load()
    for LANG in ("tr", "en"):
        for draw in (calibration, reliability, funnel, goal_mouth):
            draw(df)


if __name__ == "__main__":
    main()
