"""Yöntemler, gerçek cevabın bilindiği yapay veride sınanır."""
import numpy as np
import pandas as pd
import pytest

from xgot import reliability as rel
from xgot.evaluate import logit, sigmoid


@pytest.fixture(scope="module")
def league():
    rng = np.random.default_rng(3)
    n = rng.integers(20, 160, 600)
    player = np.repeat(np.arange(600), n)
    skill = rng.normal(0, 0.03, 600)
    return pd.DataFrame({"player_id": player, "match_id": rng.integers(0, 38, len(player)),
                         "skill": skill[player] + rng.normal(0, 0.2, len(player)),
                         "noise": rng.normal(0, 0.2, len(player))})


def test_varyans_bilesenleri(league):
    c = rel.variance_components(league["skill"], league["player_id"])
    assert c["tau"] == pytest.approx(0.03, rel=0.15) and c["sigma"] == pytest.approx(0.2, rel=0.02)
    assert rel.variance_components(league["noise"], league["player_id"])["tau"] < 0.01


@pytest.mark.parametrize("tau", [0.0, 0.03])
def test_varyans_bilesenleri_farkli_gurultu(tau):
    """Az şut çekenlerin gürültüsü düşükse de tau doğru bulunmalı."""
    rng = np.random.default_rng(7)
    n = rng.integers(2, 120, 2000)
    player = np.repeat(np.arange(2000), n)
    values = rng.normal(0, tau, 2000)[player] + rng.normal(0, (0.1 + 0.2 * n / 120)[player])
    tau2 = rel.variance_components(values, player)["tau2"]
    assert tau2 == pytest.approx(tau**2, abs=0.00012)


def test_yariya_bolme(league):
    halves, index = rel.half_means(league, ["skill", "noise"], 50, splits=40)
    d = league[league["player_id"].isin(index)]
    n = d.groupby("player_id").size().mean() / 2
    assert rel.split_corr(halves["skill"], halves["skill"]) == pytest.approx(n / (n + (0.2 / 0.03) ** 2), abs=0.07)
    assert abs(rel.split_corr(halves["noise"], halves["noise"])) < 0.08


def test_yarilar_mac_paylasmaz():
    # Her maçta sabit değer: yarılar maçı paylaşsaydı korelasyon yükselirdi
    rng = np.random.default_rng(0)
    d = pd.DataFrame({"player_id": np.repeat(np.arange(300), 60), "match_id": np.tile(np.repeat(np.arange(10), 6), 300)})
    d["v"] = rng.normal(size=3000)[d["player_id"] * 10 + d["match_id"]]
    halves, _ = rel.half_means(d, ["v"], 50, splits=40)
    assert abs(rel.split_corr(halves["v"], halves["v"])) < 0.12


def test_daraltma_araligi_kapsar(league):
    c = rel.variance_components(league["skill"], league["player_id"])
    t = rel.shrink(league["skill"], league["player_id"], c)
    truth = np.random.default_rng(3)
    truth.integers(20, 160, 600)
    covered = (truth.normal(0, 0.03, 600) - t["eb"]).abs() < 1.96 * t["sd"]
    assert covered.mean() == pytest.approx(0.95, abs=0.03)
    assert rel.top_probability(t, 10).sum() == pytest.approx(10, abs=0.01)


def test_capraz_model_etkiyi_dogru_yere_yazar():
    rng = np.random.default_rng(5)
    s, k = rng.integers(0, 250, 15000), rng.integers(0, 80, 15000)
    p = rng.beta(2, 5, 15000)
    y = rng.random(15000) < sigmoid(logit(p) + rng.normal(0, 0.35, 80)[k])
    m = rel.CrossedLogit(y, p, s, k).fit()
    assert m.sd_keeper == pytest.approx(0.35, abs=0.1) and m.lr_keeper > 20
    assert m.sd_shooter < 0.15 and m.lr_shooter < 6
