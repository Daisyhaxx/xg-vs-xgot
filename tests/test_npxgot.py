import pandas as pd
import pytest

from xgot import features, npxgot
from xgot.config import PROCESSED


def test_basit_secenek_kazanir():
    assert npxgot.simplest({"yok": 0.3405, "bölge": 0.3401, "ham": 0.3400}) == "yok"
    assert npxgot.simplest({"yok": 0.3450, "bölge": 0.3405, "ham": 0.3400}) == "bölge"


@pytest.mark.parametrize("height", npxgot.HEIGHT)
def test_secilebilir_sutunlar_izinli(height):
    features.check(npxgot.columns_for({"context": True, "height": height, "deflected": True}), "post")


@pytest.mark.data
@pytest.mark.skipif(not (PROCESSED / "npxgot_oof.parquet").exists(), reason="kat dışı tablo yok")
def test_kat_disi_tablo_tutarli():
    t = pd.read_parquet(PROCESSED / "npxgot_oof.parquet")
    assert t["shot_id"].is_unique and t.notna().all().all()
    assert (t.loc[~t["on_target"], "npxgot"] == 0).all()
    assert t["npxgot"].between(0, 1).all() and t["npxg"].between(0, 1).all()
    assert t["npxgot"].sum() == pytest.approx(t["is_goal"].sum(), rel=0.02)
