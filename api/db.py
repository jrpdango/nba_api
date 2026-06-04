import os
from datetime import date

from supabase import Client, create_client

_client: Client | None = None


def get_client() -> Client:
    global _client
    if _client is None:
        _client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])
    return _client


def upsert_roster(
    discord_user_id: str, guild_id: str, game_date: date, player_ids: list[int]
) -> dict:
    result = (
        get_client()
        .table("rosters")
        .upsert(
            {
                "discord_user_id": discord_user_id,
                "guild_id": guild_id,
                "game_date": game_date.isoformat(),
                "player_ids": player_ids,
            },
            on_conflict="discord_user_id,guild_id,game_date",
        )
        .execute()
    )
    return result.data[0]


def get_rosters_for_date(game_date: date) -> list[dict]:
    result = (
        get_client()
        .table("rosters")
        .select("*")
        .eq("game_date", game_date.isoformat())
        .execute()
    )
    return result.data


def update_roster_fp(roster_id: str, total_fp: float) -> None:
    (
        get_client()
        .table("rosters")
        .update({"total_fp": total_fp})
        .eq("id", roster_id)
        .execute()
    )


def upsert_guild(guild_id: str, webhook_url: str) -> None:
    get_client().table("guilds").upsert(
        {"guild_id": guild_id, "webhook_url": webhook_url}
    ).execute()


def get_guilds_for_date(game_date: date) -> dict[str, str]:
    """Return {guild_id: webhook_url} for guilds with at least one roster on game_date."""
    rosters = (
        get_client()
        .table("rosters")
        .select("guild_id")
        .eq("game_date", game_date.isoformat())
        .execute()
    )
    guild_ids = list({r["guild_id"] for r in rosters.data})
    if not guild_ids:
        return {}
    guilds = (
        get_client()
        .table("guilds")
        .select("guild_id,webhook_url")
        .in_("guild_id", guild_ids)
        .execute()
    )
    return {g["guild_id"]: g["webhook_url"] for g in guilds.data}
