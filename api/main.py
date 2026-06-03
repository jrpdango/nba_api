from datetime import datetime
from typing import cast

import pandas as pd
from fastapi import FastAPI

from nba_api.stats.endpoints import (
    CommonAllPlayers,
    LeagueDashPlayerStats,
    PlayerCareerStats,
    PlayerGameLog,
    TeamEstimatedMetrics,
)
from nba_api.stats.static import teams

app = FastAPI()


@app.get("/players/search")
async def search_players(search_string: str):
    """Search for NBA players by name using CommonAllPlayers endpoint."""
    players = CommonAllPlayers(is_only_current_season=1)
    player_data = players.common_all_players.get_data_frame()

    search_lower = search_string.lower()
    results = player_data[
        player_data["DISPLAY_FIRST_LAST"]
        .str.lower()
        .str.contains(search_lower, na=False)
    ]

    return results.to_dict(orient="records")


def get_player_last_game_stats(
    player_id: int | str, season_type: str = "Regular Season"
):
    """Return a Series with the player's stats from their most recent game.

    season_type: "Regular Season", "Playoffs", "Pre Season", or "PlayIn"
    """
    log = PlayerGameLog(player_id=player_id, season_type_all_star=season_type)
    df = log.player_game_log.get_data_frame()
    return df.iloc[0]


def _current_nba_season() -> str:
    now = datetime.now()
    year = now.year if now.month >= 10 else now.year - 1
    return f"{year}-{str(year + 1)[2:]}"


def fetch_league_stats(season: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fetch all player stats and team metrics for a season.

    Returns (merged_players, team_metrics) DataFrames.
    """
    if season is None:
        season = _current_nba_season()

    base_all = (
        LeagueDashPlayerStats(
            measure_type_detailed_defense="Base",
            per_mode_detailed="PerGame",
            season=season,
        ).league_dash_player_stats.get_data_frame()
    )[["PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "PTS", "REB", "AST", "BLK", "TOV", "STL"]]
    base_all = base_all.rename(
        columns={"PTS": "PPG", "REB": "RPG", "AST": "APG", "BLK": "BPG"}
    )

    adv_all = (
        LeagueDashPlayerStats(
            measure_type_detailed_defense="Advanced",
            per_mode_detailed="PerGame",
            season=season,
        ).league_dash_player_stats.get_data_frame()
    )[["PLAYER_ID", "USG_PCT", "OFF_RATING"]]
    adv_all = adv_all.rename(columns={"OFF_RATING": "ORTG"})

    metrics = TeamEstimatedMetrics(
        season=season
    ).team_estimated_metrics.get_data_frame()
    merged = pd.merge(base_all, adv_all, on="PLAYER_ID", how="inner")

    return merged, metrics


def get_team_df(
    team_id: int, merged: pd.DataFrame, metrics: pd.DataFrame
) -> pd.DataFrame:
    """Filter pre-fetched league stats for a single team."""
    drtg = metrics.loc[metrics["TEAM_ID"] == team_id, "E_DEF_RATING"].iloc[0]
    df = merged[merged["TEAM_ID"] == team_id].copy()
    df["TEAM_DRTG"] = drtg
    return cast(
        pd.DataFrame,
        df[
            [
                "PLAYER_NAME",
                "PPG",
                "RPG",
                "APG",
                "BPG",
                "STL",
                "TOV",
                "USG_PCT",
                "ORTG",
                "TEAM_DRTG",
            ]
        ],
    ).reset_index(drop=True)


def get_team_comparison(
    team_id_1: int, team_id_2: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return per-player season averages + team DRTG for two teams."""
    merged, metrics = fetch_league_stats()
    return get_team_df(team_id_1, merged, metrics), get_team_df(
        team_id_2, merged, metrics
    )


def get_player_stats(player_id: int | str):
    """Return a dict with per-season and career regular-season stats for a player."""
    stats = PlayerCareerStats(player_id=player_id)
    return {
        "season_totals": stats.season_totals_regular_season.get_data_frame(),
        "career_totals": stats.career_totals_regular_season.get_data_frame(),
    }


if __name__ == "__main__":
    merged, metrics = fetch_league_stats()

    for abbr in ["DEN", "NYK", "LAL", "OKC", "SAS"]:
        team = teams.find_team_by_abbreviation(abbr)
        assert team is not None
        df = get_team_df(team["id"], merged, metrics)
        print(f"=== {team['abbreviation']} ===")
        print(df)

    # results = search_players("holmgren")
    # print(
    #     results[["PERSON_ID", "DISPLAY_FIRST_LAST", "TEAM_ABBREVIATION", "PLAYER_SLUG"]]
    # )
    # if len(results) == 1:
    #     player_id = results["PERSON_ID"].iloc[0]
    #     print(
    #         get_player_stats(player_id)["career_totals"].drop(
    #             columns=["LEAGUE_ID", "TEAM_ID"]
    #         )
    #     )

    #     last = get_player_last_game_stats(player_id, "Playoffs")
    #     print(last[["GAME_DATE", "MATCHUP", "PTS", "REB", "AST", "STL", "BLK", "MIN"]])
    #     print(
    #         f"IMAGE URL: https://cdn.nba.com/headshots/nba/latest/1040x760/{player_id}.png"
    #     )
