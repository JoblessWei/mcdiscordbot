# Minecraft Server Discord Bot

A Discord bot built in Python to easily manage, monitor, and interact with your self-hosted Minecraft server directly from Discord.

## Features

- **Start/Stop Server**: Start and gracefully shut down your Minecraft server via Discord commands.
- **Server Status**: Check if the server is online or offline.
- **Player Monitoring**: View exactly who is currently online.
- **Playtime Leaderboard**: See who has wasted the most time on the server!
- **Auto-Shutdown**: Automatically shuts down the server if it has been empty for 10 minutes.
- **PC Shutdown Integration**: Toggle a feature that turns off your host PC after the Minecraft server closes.

## Commands

- `!start` - Starts the Minecraft server.
- `!close` - Stops the server gracefully (and shuts down your PC if `!toggleshutdown` is enabled).
- `!status` - Checks if the server is currently online or offline.
- `!players` (or `!p`) - Shows the number of online players and their names.
- `!leaderboard` (or `!lb`) - Shows the playtime leaderboard for the server.
- `!toggleshutdown` (or `!ts`) - Toggles the feature to automatically shut down the host PC 30 seconds after the server closes.
- `!help` - Displays the help menu.

## Prerequisites

- Python 3.8 or higher
- A relatively standard Minecraft Server setup (Java Edition) running on Windows (since the bot uses Windows paths and `.bat` files).
- A documented `run.bat` or `start.bat` file to start your Minecraft server.

## Installation & Setup

1. **Create a Discord Bot Application**
   - Go to the [Discord Developer Portal](https://discord.com/developers/applications).
   - Create a new Application and add a "Bot".
   - Enable **Message Content Intent** under the Bot settings.
   - Invite the bot to your server.

2. **Clone the Repository**
   ```bash
   git clone <your-repository-url>
   cd "Minecraft Discord bot"
   ```

3. **Install Dependencies**
   It's recommended to create a virtual environment first, then install the packages:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
   *(Main requirements include `discord.py`, `python-dotenv`, and `mcstatus`)*

4. **Configure Environment Variables**
   - Rename the `.env.example` file to `.env`
   - Open `.env` and configure your settings:
     ```env
     DISCORD_TOKEN=your_bot_token_here
     MINECRAFT_START_BAT_PATH=C:\Path\To\Your\Minecraft\Server\start.bat
     ```

5. **Run the Bot**
   - You can simply double-click the provided `run_bot.bat` file to start the bot.
   - Alternatively, run it via command line:
     ```bash
     python bot.py
     ```

## Important Notes

- **Hosting Environment**: This bot is tailored for a Windows environment where the server runs locally on the same machine the bot is hosted on. It relies on Windows shutdown commands and `.bat` file execution.
- **Stats & Leaderboard**: For the leaderboard to work, the bot looks at your world's `stats` folder. Make sure your `server.properties` generates a level name correctly, which the bot reads to locate the map folder.

## License

Feel free to use and modify it.
