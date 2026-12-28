"""Discord status bot for the Integrated Boogaloo Minecraft server on homeserver2.

`!panel` in a channel posts a status card that updates itself every minute
(online/offline, players, TPS, RAM, address) with buttons underneath:

  Start / Stop / Restart   -> only people with "Manage Server" (or the role in ADMIN_ROLE)
  Backup now / Refresh     -> anyone

Talks to Docker through the mounted socket (containers `minecraft` and
`minecraft-backups`) and to the server through RCON. The panel's message id is kept
in /state so the same card keeps updating after the bot restarts.
"""
import asyncio
import json
import os
import re
import socket
import struct
import time

import aiohttp
import discord
from discord.ext import commands, tasks

TOKEN = os.environ["DISCORD_TOKEN"]
MC = os.environ.get("MC_CONTAINER", "minecraft")
BACKUP = os.environ.get("BACKUP_CONTAINER", "minecraft-backups")
RCON_HOST = os.environ.get("RCON_HOST", "minecraft")
RCON_PASSWORD = os.environ.get("RCON_PASSWORD", "")
ADMIN_ROLE = os.environ.get("ADMIN_ROLE", "MC Admin")
TITLE = os.environ.get("TITLE", "Integrated Boogaloo")
ADDRESSES = os.environ.get("ADDRESSES", "192.168.0.102 (home) · HS2_TAILSCALE_IP (Tailscale)")
STATE = "/state/panel.json"
DOCKER = "http://docker"

intents = discord.Intents.default()
intents.message_content = True  # for the !panel command
bot = commands.Bot(command_prefix="!", intents=intents)


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- docker
def docker_session():
    return aiohttp.ClientSession(connector=aiohttp.UnixConnector(path="/var/run/docker.sock"))


async def docker(method, path, body=None, timeout=90):
    async with docker_session() as s:
        async with s.request(method, DOCKER + path, json=body, timeout=aiohttp.ClientTimeout(total=timeout)) as r:
            data = await r.read()
            return r.status, (json.loads(data) if data[:1] in (b"{", b"[") else data.decode(errors="replace"))


async def container_state(name):
    code, info = await docker("GET", f"/containers/{name}/json")
    if code != 200:
        return {"running": False, "status": "missing"}
    st = info["State"]
    return {"running": st["Running"], "status": st["Status"], "started": st["StartedAt"],
            "health": (st.get("Health") or {}).get("Status")}


async def mem_usage(name):
    code, s = await docker("GET", f"/containers/{name}/stats?stream=false", timeout=20)
    if code != 200 or not isinstance(s, dict):
        return None
    m = s.get("memory_stats", {})
    used = m.get("usage", 0) - (m.get("stats", {}).get("inactive_file", 0))
    return used / 2**30 if used > 0 else None


async def backup_now():
    code, ex = await docker("POST", f"/containers/{BACKUP}/exec",
                            {"Cmd": ["backup", "now"], "AttachStdout": True, "AttachStderr": True})
    if code != 201:
        return False, f"backup container not reachable ({code})"
    code, out = await docker("POST", f"/exec/{ex['Id']}/start", {"Detach": False}, timeout=600)
    ok = "Backing up content" in str(out)
    name = re.search(r"/backups/(\S+\.tar\.gz)", str(out))
    return ok, name.group(1) if name else ""


# ---------------------------------------------------------------- rcon
def _rcon(cmd):
    with socket.create_connection((RCON_HOST, 25575), timeout=5) as s:
        def send(i, t, body):
            p = struct.pack("<ii", i, t) + body.encode() + b"\x00\x00"
            s.sendall(struct.pack("<i", len(p)) + p)

        def recv():
            n = struct.unpack("<i", s.recv(4))[0]
            data = b""
            while len(data) < n:
                data += s.recv(n - len(data))
            return struct.unpack("<ii", data[:8])[0], data[8:-2].decode(errors="replace")

        send(1, 3, RCON_PASSWORD)
        if recv()[0] == -1:
            raise PermissionError("bad rcon password")
        send(2, 2, cmd)
        return re.sub(r"\x1b\[[0-9;]*m|§.", "", recv()[1])


async def rcon(cmd):
    return await asyncio.to_thread(_rcon, cmd)


# ---------------------------------------------------------------- status card
async def status_embed():
    st = await container_state(MC)
    e = discord.Embed(title=f"⛏️ {TITLE}")
    if not st["running"]:
        e.colour = discord.Colour.red()
        e.description = "🔴 **Offline**"
    else:
        try:
            lst = await rcon("list")
            m = re.search(r"There are (\d+) of a max of (\d+) players online:?\s*(.*)", lst)
            online, mx, names = (int(m.group(1)), m.group(2), m.group(3).strip()) if m else (0, "?", "")
            tps = re.search(r"Overworld: ([\d.]+) TPS \(([\d.]+) ms", await rcon("neoforge tps"))
            e.colour = discord.Colour.green()
            e.description = "🟢 **Online**"
            e.add_field(name="Players", value=f"{online}/{mx}" + (f"\n{names}" if names else ""), inline=True)
            if tps:
                e.add_field(name="TPS", value=f"{float(tps.group(1)):.1f} ({float(tps.group(2)):.0f} ms/tick)", inline=True)
        except Exception:
            e.colour = discord.Colour.orange()
            e.description = "🟠 **Starting…** (takes about a minute)"
        mem = await mem_usage(MC)
        if mem:
            e.add_field(name="RAM", value=f"{mem:.1f} GB", inline=True)
    e.add_field(name="Join", value=ADDRESSES, inline=False)
    e.set_footer(text="Updated")
    e.timestamp = discord.utils.utcnow()
    return e


def is_admin(member):
    perms = getattr(member, "guild_permissions", None)
    return bool(perms and (perms.manage_guild or perms.administrator)) or \
        any(r.name == ADMIN_ROLE for r in getattr(member, "roles", []))


class Panel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # buttons keep working after bot restarts (fixed custom_ids)

    async def _admin_only(self, it):
        if is_admin(it.user):
            return True
        await it.response.send_message(f"Only server admins or the **{ADMIN_ROLE}** role can do that.", ephemeral=True)
        return False

    async def _refresh(self, it):
        try:
            await it.message.edit(embed=await status_embed(), view=self)
        except Exception:
            pass

    @discord.ui.button(label="Start", style=discord.ButtonStyle.green, custom_id="mc:start")
    async def start(self, it, _):
        if not await self._admin_only(it):
            return
        await it.response.defer(ephemeral=True, thinking=True)
        code, _ = await docker("POST", f"/containers/{MC}/start")
        msg = {204: "Starting… give it about a minute.", 304: "It's already running."}.get(code, f"Couldn't start it ({code}).")
        log(it.user, "start", code)
        await it.followup.send(msg, ephemeral=True)
        await self._refresh(it)

    @discord.ui.button(label="Stop", style=discord.ButtonStyle.red, custom_id="mc:stop")
    async def stop(self, it, _):
        if not await self._admin_only(it):
            return
        await it.response.defer(ephemeral=True, thinking=True)
        try:
            await rcon("say Server stopping in 10 seconds (from Discord)")
            await asyncio.sleep(10)
        except Exception:
            pass
        code, _ = await docker("POST", f"/containers/{MC}/stop?t=90", timeout=150)
        log(it.user, "stop", code)
        await it.followup.send({204: "Stopped (world saved).", 304: "It was already stopped."}.get(code, f"Couldn't stop it ({code})."), ephemeral=True)
        await self._refresh(it)

    @discord.ui.button(label="Restart", style=discord.ButtonStyle.gray, custom_id="mc:restart")
    async def restart(self, it, _):
        if not await self._admin_only(it):
            return
        await it.response.defer(ephemeral=True, thinking=True)
        try:
            await rcon("say Server restarting in 10 seconds (from Discord)")
            await asyncio.sleep(10)
        except Exception:
            pass
        code, _ = await docker("POST", f"/containers/{MC}/restart?t=90", timeout=150)
        log(it.user, "restart", code)
        await it.followup.send("Restarting… back in about a minute." if code == 204 else f"Couldn't restart ({code}).", ephemeral=True)
        await self._refresh(it)

    @discord.ui.button(label="Backup now", style=discord.ButtonStyle.blurple, custom_id="mc:backup")
    async def backup(self, it, _):
        await it.response.defer(ephemeral=True, thinking=True)
        if not (await container_state(MC))["running"]:
            return await it.followup.send("Server is offline, nothing new to back up.", ephemeral=True)
        ok, name = await backup_now()
        log(it.user, "backup", ok, name)
        await it.followup.send(f"Backup saved: `{name}`" if ok else f"Backup failed: {name}", ephemeral=True)

    @discord.ui.button(label="Refresh", style=discord.ButtonStyle.gray, custom_id="mc:refresh")
    async def refresh(self, it, _):
        await it.response.defer()
        await self._refresh(it)


# ---------------------------------------------------------------- panel message
def load_state():
    try:
        return json.load(open(STATE))
    except Exception:
        return {}


def save_state(d):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(d, open(STATE, "w"))


@bot.command()
async def panel(ctx):
    """Post the live status card here (replaces the old one)."""
    if not is_admin(ctx.author):
        return await ctx.reply(f"Only server admins or the **{ADMIN_ROLE}** role can post the panel.")
    old = load_state()
    if old:
        try:
            ch = bot.get_channel(old["channel"]) or await bot.fetch_channel(old["channel"])
            await (await ch.fetch_message(old["message"])).delete()
        except Exception:
            pass
    msg = await ctx.send(embed=await status_embed(), view=Panel())
    save_state({"channel": ctx.channel.id, "message": msg.id})
    try:
        await ctx.message.delete()
    except Exception:
        pass


@bot.command()
async def status(ctx):
    """One-off status card."""
    await ctx.send(embed=await status_embed())


last_presence = None


@tasks.loop(seconds=60)
async def updater():
    global last_presence
    e = await status_embed()
    players = next((f.value.split("\n")[0] for f in e.fields if f.name == "Players"), None)
    text = f"{players} players" if players else ("starting…" if "Starting" in (e.description or "") else "server offline")
    if text != last_presence:
        await bot.change_presence(activity=discord.Game(text),
                                  status=discord.Status.online if players else discord.Status.idle)
        last_presence = text
    st = load_state()
    if not st:
        return
    try:
        ch = bot.get_channel(st["channel"]) or await bot.fetch_channel(st["channel"])
        await (await ch.fetch_message(st["message"])).edit(embed=e, view=Panel())
    except discord.NotFound:
        log("panel message gone; post a new one with !panel")
        save_state({})
    except Exception as ex:
        log("update failed:", ex.__class__.__name__, ex)


@updater.before_loop
async def _wait():
    await bot.wait_until_ready()


@bot.event
async def setup_hook():
    bot.add_view(Panel())
    updater.start()


@bot.event
async def on_ready():
    log(f"logged in as {bot.user} in {len(bot.guilds)} server(s): {', '.join(g.name for g in bot.guilds)}")


bot.run(TOKEN, log_handler=None)
