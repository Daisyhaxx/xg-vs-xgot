"""Ham olaylardan şut ve freeze-frame tablolarını üretir.

Kullanım: uv run python -m xgot.shots
"""
import os
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

from . import geometry as geo
from .config import ON_TARGET, PROCESSED, RAW
from .download import read
from .frames import add_post_features, frame_features


def _name(value):
    return value["name"] if value else None


def assist_type(event) -> str:
    """Şuttan önceki pasın türü. Pas yoksa 'none'."""
    if event is None:
        return "none"
    p = event["pass"]
    if p.get("cut_back"):
        return "cutback"
    if p.get("cross"):
        return "cross"
    if p.get("through_ball") or _name(p.get("technique")) == "Through Ball":
        return "through_ball"
    if _name(p.get("type")) in ("Corner", "Free Kick"):
        return "set_piece"
    return "high_pass" if _name(p.get("height")) == "High Pass" else "pass"


def parse_match(events: list[dict], match: dict) -> tuple[list[dict], list[dict]]:
    """Bir maçın şut satırlarını ve freeze-frame satırlarını döndürür."""
    by_id = {e["id"]: e for e in events}
    score = {match["home_team_id"]: 0, match["away_team_id"]: 0}
    shots, frames = [], []
    for e in sorted(events, key=lambda e: e["index"]):
        kind, team = e["type"]["name"], e["team"]["id"]
        shootout = e["period"] == 5
        if kind == "Own Goal For" and not shootout:
            score[team] += 1
        if kind != "Shot":
            continue
        s = e["shot"]
        opponent = sum(v for t, v in score.items() if t != team)
        end = s["end_location"]
        keeper = next((f["player"] for f in s.get("freeze_frame", [])
                       if not f["teammate"] and f["position"]["name"] == "Goalkeeper"), {})
        shots.append({
            "shot_id": e["id"], "match_id": match["match_id"],
            "competition": match["competition"], "season": match["season"], "gender": match["gender"],
            "period": e["period"], "minute": e["minute"], "second": e["second"],
            "team_id": team, "team": e["team"]["name"],
            "player_id": e["player"]["id"], "player": e["player"]["name"],
            "keeper_id": keeper.get("id"), "keeper": keeper.get("name"),
            "position": _name(e.get("position")), "play_pattern": _name(e.get("play_pattern")),
            "x": e["location"][0], "y": e["location"][1],
            "end_x": end[0], "end_y": end[1], "end_z": end[2] if len(end) == 3 else None,
            "outcome": s["outcome"]["name"], "shot_type": s["type"]["name"],
            "body_part": _name(s.get("body_part")), "technique": _name(s.get("technique")),
            "first_time": s.get("first_time", False), "one_on_one": s.get("one_on_one", False),
            "open_goal": s.get("open_goal", False), "under_pressure": e.get("under_pressure", False),
            "deflected": s.get("deflected", False), "duration": e.get("duration"),
            "assist_type": assist_type(by_id.get(s.get("key_pass_id"))),
            "score_diff": score[team] - opponent,
            "statsbomb_xg": s.get("statsbomb_xg"), "has_frame": "freeze_frame" in s,
        })
        for f in s.get("freeze_frame", []):
            frames.append({
                "shot_id": e["id"], "player_id": f["player"]["id"], "teammate": f["teammate"],
                "keeper": f["position"]["name"] == "Goalkeeper",
                "x": f["location"][0], "y": f["location"][1],
            })
        if s["outcome"]["name"] == "Goal" and not shootout:
            score[team] += 1  # skor şut satırı yazıldıktan sonra güncellenir
    return shots, frames


def add_derived(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["is_goal"] = df["outcome"].eq("Goal")
    df["on_target"] = df["outcome"].isin(ON_TARGET)
    df["is_penalty"] = df["shot_type"].eq("Penalty")
    df["is_shootout"] = df["period"].eq(5)
    df["dx_m"], df["dy_m"] = geo.dx_metres(df["x"]), geo.dy_metres(df["y"])
    df["distance_m"] = (df["dx_m"] ** 2 + df["dy_m"] ** 2) ** 0.5
    df["angle"] = geo.goal_angle(df["dx_m"], df["dy_m"])
    y_star, method = geo.project_y(df["x"], df["y"], df["end_x"], df["end_y"])
    # Kale ağzı değişkenleri yalnızca isabetli şutlarda tanımlıdır
    df["goal_y_m"] = pd.Series(geo.goal_mouth_y(y_star), df.index).where(df["on_target"])
    # Yalnızca denetim: uzatmanın direk dışına düşürdüğü şutlar
    df["y_outside"] = pd.Series(abs(geo.dy_metres(y_star)) > geo.GOAL_WIDTH / 2, df.index) & df["on_target"]
    df["goal_z_m"] = pd.Series(geo.dz_metres(df["end_z"]), df.index).where(df["on_target"])
    df["y_method"] = pd.Series(method, df.index).where(df["on_target"])
    return df


def load_matches() -> list[dict]:
    rows = []
    for c in read("competitions.json"):
        for m in read(f"matches/{c['competition_id']}/{c['season_id']}.json"):
            rows.append({
                "match_id": m["match_id"], "date": m["match_date"],
                "competition": c["competition_name"], "season": c["season_name"],
                "gender": c["competition_gender"],
                "home_team_id": m["home_team"]["home_team_id"], "home_team": m["home_team"]["home_team_name"],
                "away_team_id": m["away_team"]["away_team_id"], "away_team": m["away_team"]["away_team_name"],
                "home_score": m["home_score"], "away_score": m["away_score"],
            })
    return rows


def _work(match):
    shots, frames = parse_match(events := read(f"events/{match['match_id']}.json"), match)
    own = sum(e["type"]["name"] == "Own Goal For" and e["period"] != 5 for e in events)
    return shots, frames, {**match, "own_goals": own, "events": len(events)}


def main() -> None:
    if not (RAW / "manifest.json").exists():
        raise SystemExit("Önce veriyi indirin: uv run python -m xgot.download")
    shots, frames, matches = [], [], []
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        for s, f, m in pool.map(_work, load_matches(), chunksize=20):
            shots += s
            frames += f
            matches.append(m)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    table = add_derived(pd.DataFrame(shots))
    frames = pd.DataFrame(frames)
    table = table.merge(frame_features(table, frames), left_on="shot_id", right_index=True, how="left")
    table = add_post_features(table)
    table.to_parquet(PROCESSED / "shots.parquet", index=False)
    frames.to_parquet(PROCESSED / "freeze_frames.parquet", index=False)
    pd.DataFrame(matches).to_parquet(PROCESSED / "matches.parquet", index=False)
    print(f"{len(matches)} maç, {len(table)} şut, {len(frames)} freeze-frame satırı")


if __name__ == "__main__":
    main()
