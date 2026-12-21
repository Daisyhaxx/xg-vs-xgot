"""npxG girdilerinde kayıt hassasiyetinden doğan sızıntı kontrolü (gerçek veri)."""
import numpy as np
import pytest
from sklearn.metrics import log_loss

from xgot.config import PROCESSED
from xgot.features import PRE_SHOT
from xgot.npxg import Boosted, load, oof

pytestmark = [
    pytest.mark.data,
    pytest.mark.skipif(not (PROCESSED / "shots.parquet").exists(), reason="işlenmiş veri yok"),
]
NOISE = {"angle": 0.01, **dict.fromkeys(
    ["distance_m", "dx_m", "dy_m", "nearest_def_m", "gk_to_goal_m", "gk_to_shooter_m", "gk_off_line_m"], 0.1)}


def test_konum_hassasiyeti_sizdirmaz():
    df = load()
    df = df[~df["is_test"]].reset_index(drop=True)
    rng = np.random.default_rng(0)
    noisy = df.assign(**{c: df[c] + rng.uniform(-s, s, len(df)) for c, s in NOISE.items()})
    clean, blurred = (log_loss(d["is_goal"], oof(lambda: Boosted(PRE_SHOT, 7, 50, 300), d)) for d in (df, noisy))
    assert blurred - clean < 0.001
