from contextlib import asynccontextmanager
from datetime import date

import pandas as pd
from fastapi import FastAPI

from nba_api.stats.endpoints import CommonAllPlayers

from .utils import (
    calculate_costs_for_games,
    calculate_players,
    fetch_league_stats,
    get_games,
    get_team_df,
)

_player_costs: pd.DataFrame | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _player_costs
    merged, metrics = fetch_league_stats()
    games = get_games()
    _player_costs = calculate_costs_for_games(merged, metrics, games)
    yield


app = FastAPI(lifespan=lifespan)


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


@app.get("/players/costs")
async def get_player_costs():
    if _player_costs is None:
        return []
    return _player_costs.to_dict(orient="records")


if __name__ == "__main__":
    merged, metrics = fetch_league_stats()
    games = get_games()

    all_results = []
    for game in games:
        away = game["away_team"]
        home = game["home_team"]

        away_drtg = metrics.loc[
            metrics["TEAM_ID"] == away["teamId"], "E_DEF_RATING"
        ].iloc[0]
        home_drtg = metrics.loc[
            metrics["TEAM_ID"] == home["teamId"], "E_DEF_RATING"
        ].iloc[0]

        away_df = get_team_df(away["teamId"], merged, metrics)
        away_calc = calculate_players(away_df, home_drtg)
        away_calc["TEAM"] = away["teamTricode"]
        away_calc["OPP"] = home["teamTricode"]

        home_df = get_team_df(home["teamId"], merged, metrics)
        home_calc = calculate_players(home_df, away_drtg)
        home_calc["TEAM"] = home["teamTricode"]
        home_calc["OPP"] = away["teamTricode"]

        all_results.extend([away_calc, home_calc])

    final_df = pd.concat(all_results, ignore_index=True)
    print(final_df)
