"""Unit tests for the discoLink bot."""

import sys
import os

# Ensure src/ is importable without installing the package
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import aiohttp
import discord
import pytest
from unittest.mock import AsyncMock, MagicMock

from bot import SPOTIFY_PATTERN, build_embed, fetch_odesli_data


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sample_odesli_data() -> dict:
    """Return a realistic-looking Odesli API response fixture."""
    return {
        "pageUrl": "https://song.link/s/abc123",
        "entitiesByUniqueId": {
            "SPOTIFY_SONG::123": {
                "apiProvider": "spotify",
                "type": "song",
                "title": "Bohemian Rhapsody",
                "artistName": "Queen",
                "thumbnailUrl": "https://example.com/thumb.jpg",
            }
        },
        "linksByPlatform": {
            "youtubeMusic": {"url": "https://music.youtube.com/watch?v=abc"},
            "appleMusic": {"url": "https://music.apple.com/us/album/123"},
            "amazonMusic": {"url": "https://music.amazon.com/albums/123"},
        },
    }


# ---------------------------------------------------------------------------
# SPOTIFY_PATTERN tests
# ---------------------------------------------------------------------------

class TestSpotifyPattern:
    def test_detects_track_url(self):
        text = "Check this out: https://open.spotify.com/track/4iV5W9uYEdYUVa79Axb7Rh"
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 1
        assert matches[0] == "https://open.spotify.com/track/4iV5W9uYEdYUVa79Axb7Rh"

    def test_detects_track_url_with_query_string(self):
        text = "https://open.spotify.com/track/4iV5W9uYEdYUVa79Axb7Rh?si=abc123"
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 1

    def test_detects_album_url(self):
        text = "https://open.spotify.com/album/1A2GTWGtFfWp7KSQTwWOyo"
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 1

    def test_detects_playlist_url(self):
        text = "https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M"
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 1

    def test_detects_artist_url(self):
        text = "https://open.spotify.com/artist/1dfeR4HaWDbWqFHLkxsg1d"
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 1

    def test_no_match_for_non_spotify_url(self):
        text = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 0

    def test_no_match_for_plain_text(self):
        text = "No links here at all."
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 0

    def test_detects_multiple_urls_in_one_message(self):
        text = (
            "https://open.spotify.com/track/abc123 and "
            "https://open.spotify.com/album/def456"
        )
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 2

    def test_no_match_for_partial_spotify_domain(self):
        text = "spotify.com/track/abc123"
        matches = [m.group(0) for m in SPOTIFY_PATTERN.finditer(text)]
        assert len(matches) == 0


# ---------------------------------------------------------------------------
# build_embed tests
# ---------------------------------------------------------------------------

class TestBuildEmbed:
    def test_embed_title_includes_title_and_artist(self):
        data = _sample_odesli_data()
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        assert "Bohemian Rhapsody" in embed.title
        assert "Queen" in embed.title

    def test_embed_title_without_artist(self):
        data = _sample_odesli_data()
        data["entitiesByUniqueId"]["SPOTIFY_SONG::123"]["artistName"] = ""
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        assert embed.title == "Bohemian Rhapsody"

    def test_embed_url_uses_page_url(self):
        data = _sample_odesli_data()
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        assert embed.url == "https://song.link/s/abc123"

    def test_embed_url_falls_back_to_original_url_when_no_page_url(self):
        data = _sample_odesli_data()
        del data["pageUrl"]
        original = "https://open.spotify.com/track/abc"
        embed = build_embed(data, original)
        assert embed.url == original

    def test_embed_has_all_three_platform_fields(self):
        data = _sample_odesli_data()
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        field_names = [f.name for f in embed.fields]
        assert "YouTube Music" in field_names
        assert "Apple Music" in field_names
        assert "Amazon Music" in field_names

    def test_embed_omits_missing_platform(self):
        data = _sample_odesli_data()
        del data["linksByPlatform"]["amazonMusic"]
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        field_names = [f.name for f in embed.fields]
        assert "Amazon Music" not in field_names
        assert "YouTube Music" in field_names
        assert "Apple Music" in field_names

    def test_embed_thumbnail_is_set(self):
        data = _sample_odesli_data()
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        assert embed.thumbnail.url == "https://example.com/thumb.jpg"

    def test_embed_no_thumbnail_when_none_provided(self):
        data = _sample_odesli_data()
        data["entitiesByUniqueId"]["SPOTIFY_SONG::123"]["thumbnailUrl"] = None
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        # discord.py returns an EmbedProxy with url=None when no thumbnail is set
        assert embed.thumbnail.url is None

    def test_embed_color_is_green(self):
        data = _sample_odesli_data()
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        assert embed.color == discord.Color.green()

    def test_embed_footer_mentions_odesli(self):
        data = _sample_odesli_data()
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        assert embed.footer.text is not None
        assert "Odesli" in embed.footer.text or "song.link" in embed.footer.text

    def test_embed_handles_empty_entities(self):
        data = _sample_odesli_data()
        data["entitiesByUniqueId"] = {}
        embed = build_embed(data, "https://open.spotify.com/track/abc")
        # Should fall back to default title without crashing
        assert embed.title == "Music Link"


# ---------------------------------------------------------------------------
# fetch_odesli_data tests
# ---------------------------------------------------------------------------

class TestFetchOdesliData:
    @pytest.mark.asyncio
    async def test_returns_data_on_200(self):
        response_data = {"pageUrl": "https://song.link/s/abc"}

        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=response_data)
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get = MagicMock(return_value=mock_response)

        result = await fetch_odesli_data(
            mock_session, "https://open.spotify.com/track/abc"
        )
        assert result == response_data

    @pytest.mark.asyncio
    async def test_returns_none_on_404(self):
        mock_response = MagicMock()
        mock_response.status = 404
        mock_response.__aenter__ = AsyncMock(return_value=mock_response)
        mock_response.__aexit__ = AsyncMock(return_value=False)

        mock_session = MagicMock()
        mock_session.get = MagicMock(return_value=mock_response)

        result = await fetch_odesli_data(
            mock_session, "https://open.spotify.com/track/abc"
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_returns_none_on_client_error(self):
        mock_session = MagicMock()
        mock_session.get = MagicMock(
            side_effect=aiohttp.ClientError("Connection refused")
        )

        result = await fetch_odesli_data(
            mock_session, "https://open.spotify.com/track/abc"
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_returns_none_on_timeout(self):
        mock_session = MagicMock()
        mock_session.get = MagicMock(
            side_effect=aiohttp.ServerTimeoutError()
        )

        result = await fetch_odesli_data(
            mock_session, "https://open.spotify.com/track/abc"
        )
        assert result is None
