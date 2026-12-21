"""Veri kapsamı ve kalite raporunu üretir: rapor/veri-denetimi.md

Kullanım: uv run python -m xgot.coverage
"""
import duckdb

from .config import COMMIT, LOGO, PROCESSED, ROOT


def table(rows, headers) -> str:
    fmt = lambda v: f"{v:.3f}".replace(".", ",") if isinstance(v, float) else str(v)
    lines = [headers, ["---"] * len(headers), *[[fmt(v) for v in r] for r in rows]]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def main() -> None:
    db = duckdb.connect()
    for name in ("shots", "matches", "freeze_frames"):
        path = (PROCESSED / f"{name}.parquet").as_posix().replace("'", "''")
        db.execute(f"create view {name} as select * from read_parquet('{path}')")
    q = lambda sql: db.execute(sql).fetchall()
    base = "from shots where not is_penalty and not is_shootout"

    totals = q(f"""select (select count(*) from matches), (select count(*) from shots), count(*),
        count(*) filter (on_target), count(*) filter (is_goal), avg(is_goal::int) {base}""")
    coverage = q("""
        with t as (select match_id, unnest([home_team, away_team]) team, competition, season, gender from matches),
        g as (select competition, season, gender, team, count(*) n from t group by all),
        top as (select competition, season, gender, count(*) teams, arg_max(team, n) team, max(n) n from g group by all),
        m as (select competition, season, gender, count(*) matches from matches group by all),
        s as (select competition, season, gender, count(*) shots from shots group by all)
        select m.competition, m.season, case m.gender when 'male' then 'Erkek' else 'Kadın' end, m.matches, s.shots,
               top.teams, case when top.n = m.matches and m.matches > 1 then top.team else '' end
        from m join top using (competition, season, gender) left join s using (competition, season, gender)
        order by m.matches desc, 1, 2""")
    outcomes = q(f"""select outcome, count(*), median(end_x), avg((end_x >= 119.5)::int), avg((end_z is not null)::int)
        {base} group by 1 order by 2 desc""")
    methods = q(f"""select y_method, count(*), avg(is_goal::int),
        avg(y_outside::int) {base} and on_target group by 1 order by 2 desc""")
    players = q(f"""select n, count(*) from (select unnest([30, 50, 100]) n) c join
        (select player_id, count(*) shots {base} and season = '2015/2016' and gender = 'male'
         and competition in ('Premier League', 'La Liga', 'Serie A', 'Ligue 1') group by 1) p
        on p.shots >= c.n group by 1 order by 1""")

    out = ROOT / "rapor" / "veri-denetimi.md"
    out.write_text("\n\n".join([
        "# Veri denetimi",
        LOGO,
        f"Kaynak: StatsBomb Open Data, commit `{COMMIT[:10]}`. Bu dosya `python -m xgot.coverage` ile üretilir.",
        "## Toplamlar",
        table(totals, ["Maç", "Şut", "Penaltı dışı", "İsabetli", "Gol", "Gol oranı"]),
        "İlk iki sütun tüm veriyi, diğerleri penaltı dışı şutları gösterir.",
        "## Şut sonucuna göre bitiş koordinatı",
        table(outcomes, ["Sonuç", "Şut", "Medyan bitiş x", "x ≥ 119,5 oranı", "z var oranı"]),
        "## Kale çizgisine uzatma",
        table(methods, ["Yöntem", "Şut", "Gol oranı", "Direk dışına düşen oran"]),
        "Yöntem sütunu golü ele verdiği için modele giremez.",
        "## Dört ligde 2015/16 oyuncu örneklemi",
        table(players, ["En az şut", "Oyuncu"]),
        "## Yarışma ve sezon kapsamı",
        table(coverage, ["Yarışma", "Sezon", "Kategori", "Maç", "Şut", "Takım", "Her maçta oynayan takım"]),
    ]) + "\n", "utf-8")
    print(out)


if __name__ == "__main__":
    main()
