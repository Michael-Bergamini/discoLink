# discoLink

A containerized Discord bot that listens for Spotify share links and replies with equivalent links for **YouTube Music**, **Apple Music**, and **Amazon Music** — all in a single embed.

Link conversion is powered by the free [Odesli (song.link)](https://odesli.co/) API. No Spotify credentials are required.

---

## Features

- Detects Spotify **track**, **album**, **playlist**, and **artist** URLs in any message
- Replies with a rich embed containing links to:
  - YouTube Music
  - Apple Music
  - Amazon Music
- Displays song/album title, artist name, and artwork thumbnail
- Ignores messages from other bots

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.12+ |
| Docker & Docker Compose | any recent version |

---

## Quick Start (Docker Compose)

1. **Clone the repository**

   ```bash
   git clone https://github.com/Michael-Bergamini/discoLink.git
   cd discoLink
   ```

2. **Create a Discord application and bot**

   - Go to the [Discord Developer Portal](https://discord.com/developers/applications).
   - Create a new application, then add a bot under the **Bot** tab.
   - Enable the **Message Content Intent** under *Privileged Gateway Intents*.
   - Copy the bot token.

3. **Configure environment variables**

   ```bash
   cp .env.example .env
   # Edit .env and paste your bot token
   ```

4. **Build and run**

   ```bash
   docker compose up --build -d
   ```

5. **Invite the bot to your server**

   In the Developer Portal, go to **OAuth2 → URL Generator**, select the `bot` scope and the `Send Messages` + `Read Message History` permissions, then open the generated URL.

---

## Running Without Docker

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # fill in DISCORD_TOKEN
python src/bot.py
```

---

## Development & Testing

```bash
pip install -r requirements.txt -r requirements-dev.txt
pytest
```

---

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `DISCORD_TOKEN` | ✅ | Your Discord bot token |

---

## How It Works

1. The bot listens for messages in every channel it can read.
2. When a message contains one or more Spotify URLs, it queries the [Odesli API](https://odesli.co/) for each URL.
3. For each result, it sends a reply embed with links to YouTube Music, Apple Music, and Amazon Music (where available).

---

## License

See [LICENSE.md](LICENSE.md).
