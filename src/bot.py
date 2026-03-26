import discord
import re
import aiohttp
import os
import logging

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("DISCORD_TOKEN")

# Matches Spotify track, album, playlist, and artist share URLs (with optional query string)
SPOTIFY_PATTERN = re.compile(
    r"https?://open\.spotify\.com/(?:track|album|playlist|artist)/[a-zA-Z0-9]+"
    r"(?:\?[^\s]*)?"
)

ODESLI_API_URL = "https://api.song.link/v1-alpha.1/links"

# Platforms to surface in the reply embed, in display order
TARGET_PLATFORMS: dict[str, str] = {
    "youtubeMusic": "YouTube Music",
    "appleMusic": "Apple Music",
    "amazonMusic": "Amazon Music",
}

intents = discord.Intents.default()
intents.message_content = True

bot = discord.Client(intents=intents)


async def fetch_odesli_data(
    session: aiohttp.ClientSession, url: str
) -> dict | None:
    """Query the Odesli (song.link) API for cross-platform links.

    Returns the parsed JSON response dict on success, or ``None`` on failure.
    """
    params = {"url": url, "userCountry": "US"}
    try:
        async with session.get(
            ODESLI_API_URL,
            params=params,
            timeout=aiohttp.ClientTimeout(total=10),
        ) as resp:
            if resp.status == 200:
                return await resp.json()
            logger.warning(
                "Odesli API returned status %d for URL: %s", resp.status, url
            )
    except (aiohttp.ClientError, TimeoutError) as exc:
        logger.error("Network error while fetching Odesli data: %s", exc)
    return None


def build_embed(data: dict, original_url: str) -> discord.Embed:
    """Build a Discord embed from an Odesli API response.

    Args:
        data: Parsed JSON response from the Odesli API.
        original_url: The original Spotify URL (used as a fallback embed URL).

    Returns:
        A :class:`discord.Embed` populated with available platform links.
    """
    links_by_platform: dict = data.get("linksByPlatform", {})
    entities: dict = data.get("entitiesByUniqueId", {})

    # Extract metadata from the Spotify entity when available
    title = "Music Link"
    artist = ""
    thumbnail_url: str | None = None

    for entity in entities.values():
        if entity.get("apiProvider") == "spotify":
            title = entity.get("title", title)
            artist = entity.get("artistName", "")
            thumbnail_url = entity.get("thumbnailUrl")
            break

    embed_title = f"{title} — {artist}" if artist else title
    embed = discord.Embed(
        title=embed_title,
        url=data.get("pageUrl", original_url),
        color=discord.Color.green(),
    )

    if thumbnail_url:
        embed.set_thumbnail(url=thumbnail_url)

    for platform_key, platform_name in TARGET_PLATFORMS.items():
        link_info = links_by_platform.get(platform_key)
        if link_info:
            link_url = link_info.get("url", "")
            embed.add_field(
                name=platform_name,
                value=f"[Listen on {platform_name}]({link_url})",
                inline=False,
            )

    embed.set_footer(text="Powered by Odesli (song.link)")
    return embed


@bot.event
async def on_ready() -> None:
    logger.info("Logged in as %s (ID: %s)", bot.user, bot.user.id)


@bot.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot:
        return

    spotify_urls = [m.group(0) for m in SPOTIFY_PATTERN.finditer(message.content)]
    if not spotify_urls:
        return

    async with aiohttp.ClientSession() as session:
        for url in spotify_urls:
            data = await fetch_odesli_data(session, url)
            if data is None:
                await message.reply(
                    "⚠️ Could not fetch music links. Please try again later."
                )
                continue

            links_by_platform: dict = data.get("linksByPlatform", {})
            has_any_link = any(p in links_by_platform for p in TARGET_PLATFORMS)
            if not has_any_link:
                await message.reply("⚠️ No equivalent links found for this track.")
                continue

            embed = build_embed(data, url)
            await message.reply(embed=embed)


def main() -> None:
    if not TOKEN:
        raise ValueError(
            "DISCORD_TOKEN environment variable is not set. "
            "Copy .env.example to .env and fill in your token."
        )
    bot.run(TOKEN)


if __name__ == "__main__":
    main()
