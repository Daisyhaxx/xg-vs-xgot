import numpy as np
import pytest

from xgot import evaluate as ev
from xgot.npxg import is_test_match


@pytest.fixture(scope="module")
def sample():
    rng = np.random.default_rng(1)
    p = rng.beta(1, 8, 60000)
    return p, rng.random(len(p)) < p


def test_kalibre_tahminde_egim_bir(sample):
    p, y = sample
    m = ev.metrics(y, p)
    assert m["slope"] == pytest.approx(1, abs=0.05) and m["total_ratio"] == pytest.approx(1, abs=0.03)
    assert m["ece"] < 0.01


def test_asiri_guvenli_tahminde_egim_dusuk(sample):
    p, y = sample
    assert ev.metrics(y, ev.sigmoid(2 * ev.logit(p)))["slope"] == pytest.approx(0.5, abs=0.05)


def test_bootstrap_iyi_modeli_ayirt_eder(sample):
    p, y = sample
    mean, low, high = ev.bootstrap_diff(y, p, np.full(len(p), y.mean()), np.arange(len(p)) // 25, n=300)["log_loss"]
    assert low < mean < high < 0


def test_test_ayrimi_sabit_ve_yaklasik_yuzde_yirmi():
    flags = [is_test_match(i) for i in range(20000)]
    assert np.mean(flags) == pytest.approx(0.2, abs=0.01)
    assert flags == [is_test_match(i) for i in range(20000)]
