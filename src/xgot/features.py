"""Hangi sütunun hangi modele girebileceğini belirleyen tek yer."""
import pandas as pd

# Yalnızca konum ve aksiyon bilgisi (Model-Core)
CORE = [
    "distance_m", "angle", "dx_m", "dy_m", "body_part", "technique", "shot_type", "play_pattern",
    "assist_type", "first_time", "under_pressure", "score_diff",
]
# Oyuncu konumları ve onlardan türeyen etiketler (Model-360'ın ek girdileri)
FRAME = [
    "one_on_one", "open_goal", "def_in_cone", "def_goal_side", "mates_in_cone", "nearest_def_m",
    "gk_to_goal_m", "gk_to_shooter_m", "gk_off_line_m", "gk_in_cone",
]
PRE_SHOT = CORE + FRAME
POST_SHOT = ["goal_y_m", "goal_y_abs", "goal_y_side", "goal_z_m", "z_band", "gk_path_m", "deflected"]

# Sonucu doğrudan veya dolaylı olarak ele veren sütunlar
FORBIDDEN = {
    "end_x", "end_y", "end_z", "y_method", "y_outside", "duration", "outcome", "is_goal", "on_target", "statsbomb_xg",
}


def check(columns, stage: str) -> None:
    """stage: 'pre' (npxG) veya 'post' (npxGOT). İzinsiz sütunda hata verir."""
    allowed = set(PRE_SHOT) | ({*POST_SHOT, "npxg_oof"} if stage == "post" else set())
    if bad := sorted(set(columns) - allowed):
        raise ValueError(f"{stage} modeline giremeyecek sütunlar: {bad}")


def select(df: pd.DataFrame, stage: str, columns=None) -> pd.DataFrame:
    columns = list(columns or (PRE_SHOT if stage == "pre" else PRE_SHOT + POST_SHOT))
    check(columns, stage)
    return df[columns]
