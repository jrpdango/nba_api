from datetime import date

from fastapi import FastAPI

from nba_api.stats.endpoints import CommonAllPlayers
from nba_api.stats.static import teams

from .utils import calculate_players, fetch_league_stats, get_games, get_team_df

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


if __name__ == "__main__":
    print(get_games(of_date=date(2024, 2, 12)))

    # merged, metrics = fetch_league_stats()

    # for abbr in ["DEN", "NYK"]:
    #     team = teams.find_team_by_abbreviation(abbr)
    #     assert team is not None
    #     df = get_team_df(team["id"], merged, metrics)
    #     print(f"=== {team['abbreviation']} ===")
    #     res = calculate_players(df, 107.7)
    #     print(res)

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
