import pandas as pd
import pytest

from xgot.frames import frame_features

# Penaltı noktasından, tam karşıdan şut: dx = 11 m, dy = 0
SHOTS = pd.DataFrame({"shot_id": ["a", "b"], "dx_m": [11.0, 11.0], "dy_m": [0.0, 0.0]})


def row(x, y, teammate=False, keeper=False, shot="a"):
    return {"shot_id": shot, "x": x, "y": y, "teammate": teammate, "keeper": keeper}


def test_savunma_ve_kaleci():
    frames = pd.DataFrame([
        row(114, 40),                 # üçgenin içinde
        row(114, 50),                 # yanda
        row(100, 40),                 # şutörün arkasında
        row(114, 40, teammate=True),  # takım arkadaşı ayrı sayılır
        row(120, 41, keeper=True),
    ])
    r = frame_features(SHOTS, frames).loc["a"]
    assert (r["def_in_cone"], r["def_goal_side"], r["mates_in_cone"]) == (1, 2, 1)
    assert r["nearest_def_m"] == pytest.approx(5.5)
    assert r["gk_to_goal_m"] == pytest.approx(0.915)
    assert r["gk_off_line_m"] == pytest.approx(0.915)
    assert r["gk_in_cone"] == 1


def test_kaleci_yoksa_bos_kalir():
    r = frame_features(SHOTS, pd.DataFrame([row(114, 40, shot="b")])).loc["b"]
    assert pd.isna(r["gk_to_goal_m"]) and r["def_in_cone"] == 1
