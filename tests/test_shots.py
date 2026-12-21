import pandas as pd
import pytest

from xgot import features
from xgot.shots import add_derived, assist_type, parse_match

MATCH = {"match_id": 1, "competition": "L", "season": "S", "gender": "male", "home_team_id": 1, "away_team_id": 2}


def shot(i, team, outcome, end, period=1, **extra):
    return {
        "id": f"s{i}", "index": i, "period": period, "minute": i, "second": 0, "type": {"name": "Shot"},
        "team": {"id": team, "name": str(team)}, "player": {"id": 9, "name": "P"}, "location": [100, 40],
        "shot": {"outcome": {"name": outcome}, "type": {"name": "Open Play"}, "end_location": end,
                 "statsbomb_xg": 0.1, **extra},
    }


def own_goal(i, team):
    return {"id": f"o{i}", "index": i, "period": 1, "type": {"name": "Own Goal For"}, "team": {"id": team}}


def test_skor_sut_oncesini_gosterir():
    events = [shot(1, 1, "Goal", [120, 40, 1]), own_goal(2, 2), shot(3, 2, "Goal", [120, 40, 1]),
              shot(4, 1, "Off T", [120, 50, 1])]
    rows, _ = parse_match(events, MATCH)
    assert [r["score_diff"] for r in rows] == [0, 0, -1]


def test_seri_penalti_skoru_degistirmez():
    rows, _ = parse_match([shot(1, 1, "Goal", [120, 40, 1], period=5), shot(2, 1, "Goal", [120, 40, 1], period=5)], MATCH)
    assert [r["score_diff"] for r in rows] == [0, 0]


def test_isabetsiz_sutta_kale_agzi_bos():
    rows, _ = parse_match([shot(1, 1, "Blocked", [105, 41]), shot(2, 1, "Saved", [110, 41, 1.0])], MATCH)
    df = add_derived(pd.DataFrame(rows))
    assert df["goal_y_m"].isna().tolist() == [True, False]
    assert df["goal_y_m"][1] == pytest.approx(1.75)  # 1,83 m, 0,25 m ızgarasında


def test_asist_turu():
    assert assist_type(None) == "none"
    assert assist_type({"pass": {"cross": True, "cut_back": True}}) == "cutback"
    assert assist_type({"pass": {"height": {"name": "High Pass"}}}) == "high_pass"


@pytest.mark.parametrize("column", sorted(features.FORBIDDEN))
def test_yasakli_sutun_reddedilir(column):
    for stage in ("pre", "post"):
        with pytest.raises(ValueError):
            features.check(["distance_m", column], stage)


@pytest.mark.parametrize("column", features.POST_SHOT)
def test_sut_sonrasi_bilgi_npxg_modeline_giremez(column):
    with pytest.raises(ValueError):
        features.check([column], "pre")
