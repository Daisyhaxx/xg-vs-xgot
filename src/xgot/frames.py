"""Freeze-frame satırlarından şut başına savunma ve kaleci öznitelikleri."""
import numpy as np
import pandas as pd

from . import geometry as geo

HALF_GOAL = geo.GOAL_WIDTH / 2


def in_cone(shot_dx, shot_dy, dx, dy):
    """Nokta, şutör ile iki direğin oluşturduğu üçgenin içinde mi?"""
    t = np.divide(shot_dx - dx, shot_dx, out=np.full_like(shot_dx, -1.0), where=shot_dx > 0)
    low = shot_dy + t * (-HALF_GOAL - shot_dy)
    high = shot_dy + t * (HALF_GOAL - shot_dy)
    return (t > 0) & (t <= 1) & (dy >= low) & (dy <= high)


def frame_features(shots: pd.DataFrame, frames: pd.DataFrame) -> pd.DataFrame:
    """shot_id ile indekslenen tablo. Freeze-frame'i olmayan şutlarda değerler boştur."""
    f = frames.merge(shots[["shot_id", "dx_m", "dy_m"]], on="shot_id")
    dx, dy = geo.dx_metres(f["x"]), geo.dy_metres(f["y"])
    sx, sy = f["dx_m"].to_numpy(float), f["dy_m"].to_numpy(float)
    f["dx"], f["dy"] = dx, dy
    f["cone"] = in_cone(sx, sy, dx, dy)
    f["to_shooter"] = np.hypot(dx - sx, dy - sy)
    f["to_goal"] = np.hypot(dx, dy)
    f["goal_side"] = f["to_goal"] < np.hypot(sx, sy)
    # Şutör–kale merkezi doğrusuna dik uzaklık
    f["off_line"] = np.abs(sx * dy - sy * dx) / np.maximum(np.hypot(sx, sy), 0.1)

    defenders = f[~f["teammate"] & ~f["keeper"]].groupby("shot_id")
    mates = f[f["teammate"]].groupby("shot_id")
    keeper = f[~f["teammate"] & f["keeper"]].drop_duplicates("shot_id").set_index("shot_id")

    out = pd.DataFrame(index=pd.Index(f["shot_id"].unique(), name="shot_id"))
    out["def_in_cone"] = defenders["cone"].sum()
    out["def_goal_side"] = defenders["goal_side"].sum()
    out["mates_in_cone"] = mates["cone"].sum()
    out = out.fillna(0)
    out["nearest_def_m"] = defenders["to_shooter"].min()
    out["gk_to_goal_m"] = keeper["to_goal"]
    out["gk_to_shooter_m"] = keeper["to_shooter"]
    out["gk_off_line_m"] = keeper["off_line"]
    # npxG girdisi değildir; şut sonrası kaleci uzaklığı bundan türetilir
    out["gk_dx_m"], out["gk_dy_m"] = keeper["dx"], keeper["dy"]
    out["gk_in_cone"] = keeper["cone"].astype(float)
    return out


def add_post_features(df: pd.DataFrame) -> pd.DataFrame:
    """goal_y_m ve goal_z_m'den türeyen npxGOT öznitelikleri.

    Yalnızca yuvarlanmış goal_y_m kullanılır; ham bitiş koordinatı buraya girmemelidir.
    """
    y, sy = df["goal_y_m"], df["dy_m"]
    # Topun, kalecinin bulunduğu derinlikteki yatay konumu
    t = ((df["dx_m"] - df["gk_dx_m"]) / df["dx_m"].where(df["dx_m"] > 0)).clip(0, 1)
    return df.assign(
        goal_y_abs=y.abs(),
        goal_y_side=y * np.sign(sy),  # pozitif: yakın direk tarafı
        gk_path_m=(df["gk_dy_m"] - (sy + t * (y - sy))).abs(),
        z_band=pd.cut(df["goal_z_m"], [-1, 0.6, 1.2, 1.8, 10], labels=False).astype(float),
    )
