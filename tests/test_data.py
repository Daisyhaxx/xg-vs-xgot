"""İşlenmiş gerçek veri üzerindeki kalite ve sızıntı testleri."""
import json

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from xgot.config import COMMIT, PROCESSED, RAW
from xgot.features import POST_SHOT, PRE_SHOT
from xgot.frames import add_post_features

pytestmark = [
    pytest.mark.data,
    pytest.mark.skipif(not (PROCESSED / "matches.parquet").exists(), reason="işlenmiş veri yok"),
]
AUC_LIMIT = 0.95  # rapordaki sızıntı alarmı


@pytest.fixture(scope="module")
def shots():
    return pd.read_parquet(PROCESSED / "shots.parquet")


@pytest.fixture(scope="module")
def matches():
    return pd.read_parquet(PROCESSED / "matches.parquet")


@pytest.fixture(scope="module")
def on_target(shots):
    return shots[shots["on_target"] & ~shots["is_penalty"]]


def test_indirme_tam(matches):
    manifest = json.loads((RAW / "manifest.json").read_text("utf-8"))
    assert manifest["complete"] and manifest["commit"] == COMMIT
    assert len(matches) == manifest["matches"] and matches["match_id"].is_unique


def test_sut_kimlikleri_tekil(shots):
    assert shots["shot_id"].is_unique


def test_goller_resmi_skorla_ayni(shots, matches):
    goals = shots[shots["is_goal"] & ~shots["is_shootout"]].groupby("match_id").size()
    m = matches.set_index("match_id")
    found = goals.reindex(m.index, fill_value=0) + m["own_goals"]
    wrong = m[found != m["home_score"] + m["away_score"]]
    assert wrong.empty, f"{len(wrong)} maç uyuşmuyor: {wrong.index.tolist()[:10]}"


def test_koordinatlar_makul(shots):
    assert shots["x"].between(0, 120.5).all() and shots["y"].between(-0.5, 80.5).all()
    assert shots["angle"].between(0, np.pi).all()
    assert shots[["distance_m", "angle"]].notna().all().all()


def test_isabetli_sutlarda_kale_agzi_dolu(on_target):
    assert on_target[["goal_y_m", "goal_z_m"]].notna().all().all()


def test_goller_kale_cercevesinde(on_target):
    goals = on_target[on_target["is_goal"]]
    inside = goals["goal_y_m"].abs().le(3.66 + 0.15) & goals["goal_z_m"].between(0, 2.44 + 0.15)
    assert inside.mean() > 0.99


def test_freeze_frame_kapsami(shots):
    assert shots.loc[~shots["is_penalty"], "has_frame"].mean() > 0.98


def test_ham_bitis_x_sizinti_yapar(on_target):
    """Alarmın gerçekten çaldığını gösteren kontrol: bilinen sızıntı yakalanmalı."""
    assert roc_auc_score(on_target["is_goal"], on_target["end_x"]) > AUC_LIMIT


@pytest.mark.parametrize("column", PRE_SHOT + POST_SHOT)
def test_tek_oznitelik_golu_ele_vermez(on_target, column):
    values = on_target[column]
    if not pd.api.types.is_numeric_dtype(values):
        values = on_target.groupby(values.fillna("yok"))["is_goal"].transform("mean")
    auc = roc_auc_score(on_target["is_goal"], values.astype(float).fillna(-1))
    assert max(auc, 1 - auc) < AUC_LIMIT


def oof_auc(df, **override):
    from lightgbm import LGBMClassifier
    from sklearn.model_selection import GroupKFold, cross_val_predict

    # Türetilmiş sütunlar da gürültülü konumdan yeniden hesaplanır
    x = add_post_features(df.assign(**override))[PRE_SHOT + POST_SHOT].copy()
    for c in x.columns:
        if not pd.api.types.is_numeric_dtype(x[c]):
            x[c] = x[c].astype("category")
    model = LGBMClassifier(n_estimators=150, learning_rate=0.05, num_leaves=15, n_jobs=4, verbose=-1)
    p = cross_val_predict(model, x, df["is_goal"], groups=df["match_id"],
                          cv=GroupKFold(5), method="predict_proba")[:, 1]
    return roc_auc_score(df["is_goal"], p)


@pytest.fixture(scope="module")
def full_auc(on_target):
    return oof_auc(on_target)


def test_birlesik_model_alarm_esiginin_altinda(full_auc):
    assert 0.75 < full_auc < AUC_LIMIT


@pytest.mark.parametrize("column,noise", [("goal_y_m", 0.125), ("goal_z_m", 0.05)])
def test_kayit_hassasiyeti_sizdirmaz(on_target, full_auc, column, noise):
    """Ölçüm adımından küçük gürültü başarıyı düşürüyorsa model konumu değil hassasiyeti okuyordur."""
    jitter = np.random.default_rng(0).uniform(-noise, noise, len(on_target))
    assert full_auc - oof_auc(on_target, **{column: on_target[column] + jitter}) < 0.01
