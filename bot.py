import discord
from discord.ext import commands, tasks
import os
import subprocess
from dotenv import load_dotenv
import asyncio
import json
import glob
from mcstatus import JavaServer
from datetime import datetime, timedelta
import time

# Load environment variables
load_dotenv()

TOKEN = os.getenv('DISCORD_TOKEN')
BAT_PATH = os.getenv('MINECRAFT_START_BAT_PATH')

# Configure intents
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Global variables
server_process = None
shutdown_after_close = False
server_start_time = None
status_channel = None
empty_since = None

# Toggles shutdown command so i can close my damn pc
@bot.command(aliases=['ts'])
async def toggleshutdown(ctx):
    global shutdown_after_close
    shutdown_after_close = not shutdown_after_close
    state = "ENABLED" if shutdown_after_close else "DISABLED"
    await ctx.send(f"PC Shutdown after closing server is now **{state}**.")

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}')
    print('we ready')
    if not auto_shutdown_check.is_running():
        auto_shutdown_check.start()

@bot.command()
async def help(ctx):
    embed = discord.Embed(title="Minecraft Bot Commands", description="Here are the available commands:", color=discord.Color.green())
    
    embed.add_field(name="!start", value="Starts server", inline=False)
    embed.add_field(name="!close", value="Stops the server (and my PC if shutdown enabled).", inline=False)
    embed.add_field(name="!status", value="Checks if the server is on or off.", inline=False)
    embed.add_field(name="!players (!p)", value="Shows whos on.", inline=False)
    embed.add_field(name="!leaderboard (!lb)", value="Shows playtime leaderboard.", inline=False)
    embed.add_field(name="!toggleshutdown", value="Makes my pc shutdown after close command (for degens)", inline=False)
    
    await ctx.send(embed=embed)

@bot.command()
async def start(ctx):
    global server_process, server_start_time, status_channel, empty_since
    
    if not BAT_PATH:
        await ctx.send("Error: MINECRAFT_START_BAT_PATH is not set in the .env file.")
        return

    if not os.path.exists(BAT_PATH):
        await ctx.send(f"Error: The file at {BAT_PATH} does not exist.")
        return

    # Check if the process is already running
    if server_process is not None and server_process.poll() is None:
        await ctx.send("The server is already on gang")
        return

    server_dir = os.path.dirname(BAT_PATH)
    
    try:
        await ctx.send("starting...")
        # Start the process
        # cwd=server_dir ensures the server runs in its own folder (important for accessing server files)
        # shell=True is required to run .bat files
        # stdin=subprocess.PIPE allows us to send commands (like 'stop') to the server
        server_process = subprocess.Popen(
            [BAT_PATH], 
            cwd=server_dir, 
            shell=True, 
            stdin=subprocess.PIPE,
            text=True
        )
        status_channel = ctx.channel
        server_start_time = datetime.now()
        empty_since = None
        await ctx.send("Minecraft server start script executed.")
    except Exception as e:
        await ctx.send(f"Failed to start server: {e}")

@bot.command()
async def status(ctx):
    global server_process

    if server_process is None:
        await ctx.send("The server is currently **OFFLINE**.")
    elif server_process.poll() is None:
        await ctx.send("The server is currently **ONLINE**")
    else:
        await ctx.send("The server process has terminated (OFFLINE).")

def get_server_directory():
    if not BAT_PATH:
        return None
    return os.path.dirname(BAT_PATH)

def get_world_name(server_dir):
    try:
        props_path = os.path.join(server_dir, 'server.properties')
        if os.path.exists(props_path):
            with open(props_path, 'r') as f:
                for line in f:
                    if line.strip().startswith('level-name='):
                        return line.split('=')[1].strip()
    except Exception:
        pass
    return 'world'

def get_server_properties(server_dir):
    props = {'server-port': 25565, 'server-ip': '127.0.0.1'}
    try:
        props_path = os.path.join(server_dir, 'server.properties')
        if os.path.exists(props_path):
            with open(props_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('server-port='):
                        try:
                            props['server-port'] = int(line.split('=')[1].strip())
                        except:
                            pass
                    elif line.startswith('server-ip='):
                        parts = line.split('=')
                        if len(parts) > 1:
                            val = parts[1].strip()
                            if val:
                                props['server-ip'] = val
    except Exception:
        pass
    return props

def load_user_cache(server_dir):
    cache = {}
    try:
        cache_path = os.path.join(server_dir, 'usercache.json')
        if os.path.exists(cache_path):
            with open(cache_path, 'r') as f:
                data = json.load(f)
                for entry in data:
                    cache[entry['uuid']] = entry['name']
    except Exception:
        pass
    return cache

@bot.command(aliases=['lb'])
async def leaderboard(ctx):
    server_dir = get_server_directory()
    if not server_dir or not os.path.exists(server_dir):
        await ctx.send("Error: wrong server directory gang")
        return

    world_name = get_world_name(server_dir)
    stats_dir = os.path.join(server_dir, world_name, 'stats')
    
    if not os.path.exists(stats_dir):
        await ctx.send(f"Error: Could not find stats directory at `{stats_dir}`. Probably cuz server hasn't been ran once.")
        return

    user_cache = load_user_cache(server_dir)
    leaderboard_data = []

    # Iterate over all JSON files in the stats directory
    for stat_file in glob.glob(os.path.join(stats_dir, '*.json')):
        try:
            with open(stat_file, 'r') as f:
                data = json.load(f)
                
            # Extract UUID from filename
            file_name = os.path.basename(stat_file)
            uuid = os.path.splitext(file_name)[0]
            
            # Get playtime (ticks)
            # Structure is usually stats -> minecraft:custom -> minecraft:play_time
            play_time_ticks = 0
            stats = data.get('stats', {})
            
            if 'minecraft:custom' in stats:
                play_time_ticks = stats['minecraft:custom'].get('minecraft:play_time', 0)
            elif 'minecraft:play_time' in stats: # Fallback
                 play_time_ticks = stats.get('minecraft:play_time', 0)
            
            if play_time_ticks > 0:
                # Convert to seconds
                total_seconds = play_time_ticks / 20
                name = user_cache.get(uuid, uuid) # Use name if found, else UUID
                leaderboard_data.append((name, total_seconds))
                
        except Exception as e:
            print(f"Error reading stat file {stat_file}: {e}")

    # Sort by playtime descending
    leaderboard_data.sort(key=lambda x: x[1], reverse=True)

    if not leaderboard_data:
        await ctx.send("No playtime data found.")
        return

    msg = "** TIME WASTED LEADERBOARD **\n"
    for i, (name, total_seconds) in enumerate(leaderboard_data[:10], 1): # Top 10
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        
        time_parts = []
        if hours > 0:
            time_parts.append(f"{hours}hr{'s' if hours != 1 else ''}")
        if minutes > 0:
            time_parts.append(f"{minutes}min{'s' if minutes != 1 else ''}")
            
        if not time_parts:
            time_str = "less than 1 minute"
        else:
            time_str = " ".join(time_parts)

        msg += f"{i}. **{name}**: {time_str}\n"

    await ctx.send(msg)

@bot.command(aliases=['p'])
async def players(ctx):
    server_dir = get_server_directory()
    if not server_dir:
        await ctx.send("Error: Cannot locate server directory.")
        return
        
    props = get_server_properties(server_dir)
    ip = props['server-ip']
    port = props['server-port']
    
    # If server-ip is empty/default, use localhost
    if ip == '127.0.0.1' or not ip:
        address_list = [f"127.0.0.1:{port}", f"localhost:{port}"]
    else:
        address_list = [f"{ip}:{port}"]

    connected = False
    last_error = None

    for address in address_list:
        try:
            server = JavaServer.lookup(address)
            status = server.status()
            connected = True
            break
        except Exception as e:
            last_error = e
            continue
            
    if not connected:
        print(f"Debug Error: {last_error}")
        if "10061" in str(last_error):
             await ctx.send("Could not connect to server. Its prolly **OFFLINE** or still starting up.")
        else:
             await ctx.send(f"Could not connect to server at `REDACTED`. Error: {last_error}")
        return

    if status.players.online == 0:
        await ctx.send("No one is on rn gng")
    else:
        # status.players.sample contains a list of Player objects (name, id)
        if status.players.sample:
            player_names = [p.name for p in status.players.sample]
            await ctx.send(f"**Online Players ({status.players.online}/{status.players.max}):**\n" + "\n".join(player_names))
        else:
            await ctx.send(f"There are {status.players.online} players online.")

async def shutdown_server(channel=None):
    global server_process, shutdown_after_close

    if server_process is None or server_process.poll() is not None:
        if channel:
            await channel.send("The Minecraft server is not even on gang")
        return

    try:
        if channel:
            await channel.send("Stopping server...")
        
        if server_process.stdin:
            try:
                server_process.stdin.write("stop\n")
                server_process.stdin.flush()
                if channel:
                    await channel.send("Pls shut down")
                
                for _ in range(10):
                    if server_process.poll() is not None:
                        if channel:
                            await channel.send("Server closed successfully.")
                        server_process = None
                        if shutdown_after_close:
                             if channel:
                                await channel.send("PC is shuttin down in 30 sec...")
                             os.system("shutdown /s /t 30")
                        return
                    await asyncio.sleep(1)
            except Exception as e:
                print(f"Error writing to stdin: {e}")

        if server_process.poll() is None:
            if channel:
                await channel.send("Forcing the shutdown")
            server_process.terminate()
            server_process = None
            if channel:
                await channel.send("Server process terminated.")
            if shutdown_after_close:
                 if channel:
                    await channel.send("PC shuttin down in 30 (debug purposes only)")
                 os.system("shutdown /s /t 30")
            
    except Exception as e:
        if channel:
            await channel.send(f"An error occurred while trying to close the server: {e}")

@bot.command()
async def close(ctx):
    await shutdown_server(ctx)

@tasks.loop(minutes=1)
async def auto_shutdown_check():
    global server_process, server_start_time, empty_since, status_channel
    
    if server_process is None or server_process.poll() is not None:
        empty_since = None
        return

    # Grace period check (5 minutes)
    if server_start_time and (datetime.now() - server_start_time).total_seconds() < 300:
        return

    # Check players
    server_dir = get_server_directory()
    if not server_dir: return
    
    props = get_server_properties(server_dir)
    port = props.get('server-port', 25565)
    ip = props.get('server-ip', '127.0.0.1')
    if not ip: ip = '127.0.0.1'
    
    player_count = -1
    
    # Try to get player count
    try:
        server = JavaServer.lookup(f"{ip}:{port}")
        status = server.status()
        player_count = status.players.online
    except:
        try:
             server = JavaServer.lookup(f"localhost:{port}")
             status = server.status()
             player_count = status.players.online
        except:
            pass
            
    if player_count == 0:
        if empty_since is None:
            empty_since = datetime.now()
            print(f"Server is empty. Timer started at {empty_since} YOU GOT 10 MINUTES TO JOIN AND SAVE THE SERVER FROM CLOSING!!!!")
        else:
            # Check if 10 minutes passed
            if (datetime.now() - empty_since).total_seconds() >= 600:
                if status_channel:
                    await status_channel.send("Server has been empty for 10 minutes. Auto shuttin down")
                await shutdown_server(status_channel)
                empty_since = None
    elif player_count > 0:
        if empty_since is not None:
            print("Someone joined, resetting timer")
        empty_since = None

if __name__ == "__main__":
    if not TOKEN:
        print("Error: DISCORD_TOKEN not found in .env file.")
    else:
        bot.run(TOKEN)
