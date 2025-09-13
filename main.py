import json
import math
import discord
from discord.ext import commands
import logging
from dotenv import load_dotenv
import os
from datetime import datetime, timezone
from pathlib import Path
load_dotenv()
token = os.getenv('DISCORD_TOKEN')
DATA_FILE = Path("countdowns.json")
handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
intents = discord.Intents.default()
intents.members = True
intents.messages = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)
def _load():
    if DATA_FILE.exists():
        with DATA_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def _save(data):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
def _scope_key(ctx: commands.Context) -> str:
    # Per-server in guilds; per-user in DMs
    if ctx.guild:
        return f"guild:{ctx.guild.id}"
    return f"user:{ctx.author.id}"

def _days_until(target_date: datetime) -> int:
    # Days remaining, rounded up so “11:59 PM today” counts as 1 day left.
    now = datetime.now(timezone.utc)
    seconds = (target_date - now).total_seconds()
    return math.ceil(seconds / 86400)
countdowns = _load()

# -------- commands --------
@bot.command()
async def say(ctx, *, text: str):
    await ctx.send(f"you said: {text}")
@bot.event
async def on_ready():
        print(f'We are ready to go in, {bot.user.name}')

@bot.command(name="setcountdown")
async def setcountdown(ctx, date_str: str, *, event_name: str = ""):
    """
    Save a countdown target for this server (or DM).
    Usage:
      !setcountdown 2025-12-31
      !setcountdown 2025-12-31 New Year
    """
    try:
        # Parse as UTC midnight of that day
        target = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        await ctx.send("❌ Use date format `YYYY-MM-DD` (e.g., `!setcountdown 2025-12-31 New Year`).")
        return

    # Must be today or later (allow setting today; it will show 0 or 1 based on rounding)
    if target < datetime.now(timezone.utc):
        await ctx.send("⏳ That date is in the past—pick today or a future date.")
        return

    key = _scope_key(ctx)
    countdowns[key] = {"date": date_str, "name": event_name.strip()}
    _save(countdowns)

    label = f" **{event_name.strip()}**" if event_name.strip() else ""
    await ctx.send(f"✅ Saved countdown to **{date_str}**{label} for this {'server' if ctx.guild else 'DM'}.")

@bot.command(name="countdown")
async def countdown(ctx):
    """
    Show days left to the saved date for this server (or DM).
    Usage: !countdown
    """
    key = _scope_key(ctx)
    data = countdowns.get(key)
    if not data:
        await ctx.send("ℹ️ No countdown is set here yet. Use `!setcountdown YYYY-MM-DD [name]`.")
        return

    # Read the saved target
    date_str = data["date"]
    name = data.get("name", "")
    target = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)

    days = _days_until(target)

    label = f" **{name}**" if name else ""
    if days > 1:
        await ctx.send(f"📆 {days} days until **{date_str}**{label}.")
    elif days == 1:
        await ctx.send(f"📆 **1 day** left until **{date_str}**{label}.")
    elif days == 0:
        await ctx.send(f"🎉 Today is **{date_str}**{label}!")
    else:
        await ctx.send(f"⏱️ **{date_str}**{label} has passed.")




bot.run(token,log_handler=handler, log_level=logging.DEBUG)