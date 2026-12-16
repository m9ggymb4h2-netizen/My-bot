import json
import time
import re
import discord
from discord.ext import commands, tasks
from database import connect

def parse_duration(value: str) -> int:
    match = re.fullmatch(r"([1-9][0-9]*)(s|m|h|d)", value.lower())
    if not match:
        raise ValueError("اكتب المدة مثل 10m أو 2h أو 1d.")
    amount, unit = int(match.group(1)), match.group(2)
    seconds = amount * {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
    if seconds > 30 * 86400:
        raise ValueError("أقصى مدة مسموحة 30 يومًا.")
    return seconds

class Jail(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.expiry_check.start()

    def cog_unload(self):
        self.expiry_check.cancel()

    async def ensure_jail_setup(self, guild):
        role = discord.utils.get(guild.roles, name="سجين")
        if role is None:
            role = await guild.create_role(name="سجين", reason="إعداد نظام السجن")
        room = discord.utils.get(guild.text_channels, name="السجناء")
        if room is None:
            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)
            }
            room = await guild.create_text_channel("السجناء", overwrites=overwrites)
        await room.set_permissions(role, view_channel=True, send_messages=True, read_message_history=True)
        return role, room

    @commands.command(name="سجن")
    @commands.has_permissions(manage_roles=True)
    async def jail(self, ctx, member: discord.Member, duration: str):
        if member.bot or member == ctx.guild.owner or member.top_role >= ctx.author.top_role:
            return await ctx.send("ما أقدر أسجن هذا العضو بسبب ترتيب الرتب.")
        try:
            seconds = parse_duration(duration)
        except ValueError as exc:
            return await ctx.send(str(exc))
        role, room = await self.ensure_jail_setup(ctx.guild)
        key_exists = False
        with connect() as db:
            key_exists = db.execute(
                "SELECT 1 FROM jail_cases WHERE guild_id=? AND user_id=?",
                (ctx.guild.id, member.id)
            ).fetchone() is not None
        if key_exists:
            return await ctx.send("هذا العضو مسجون بالفعل.")
        old_roles = [r.id for r in member.roles if r != ctx.guild.default_role and r < ctx.guild.me.top_role]
        expires = time.time() + seconds
        with connect() as db:
            db.execute(
                "INSERT INTO jail_cases(guild_id,user_id,role_ids,expires_at) VALUES(?,?,?,?)",
                (ctx.guild.id, member.id, json.dumps(old_roles), expires)
            )
        removable = [r for r in member.roles if r != ctx.guild.default_role and r < ctx.guild.me.top_role]
        if removable:
            await member.remove_roles(*removable, reason=f"سجن بواسطة {ctx.author}")
        await member.add_roles(role, reason=f"سجن لمدة {duration}")
        await ctx.send(f"⛓️ تم سجن {member.mention} لمدة {duration}. مكانه: {room.mention}")

    async def release_member(self, guild, user_id):
        with connect() as db:
            row = db.execute(
                "SELECT role_ids FROM jail_cases WHERE guild_id=? AND user_id=?",
                (guild.id, user_id)
            ).fetchone()
        if row is None:
            return False
        member = guild.get_member(user_id)
        if member:
            role = discord.utils.get(guild.roles, name="سجين")
            if role and role in member.roles:
                await member.remove_roles(role, reason="انتهاء/إلغاء السجن")
            role_ids = json.loads(row["role_ids"])
            restore = [guild.get_role(rid) for rid in role_ids]
            restore = [r for r in restore if r and r < guild.me.top_role]
            if restore:
                await member.add_roles(*restore, reason="استعادة الرتب بعد السجن")
        with connect() as db:
            db.execute("DELETE FROM jail_cases WHERE guild_id=? AND user_id=?", (guild.id, user_id))
        return True

    @commands.command(name="عفو")
    @commands.has_permissions(manage_roles=True)
    async def pardon(self, ctx, member: discord.Member):
        if await self.release_member(ctx.guild, member.id):
            await ctx.send(f"🕊️ تم العفو عن {member.mention} وإرجاع الرتب الممكنة.")
        else:
            await ctx.send("هذا العضو ليس مسجونًا.")

    @tasks.loop(seconds=15)
    async def expiry_check(self):
        now = time.time()
        with connect() as db:
            rows = db.execute("SELECT guild_id,user_id FROM jail_cases WHERE expires_at<=?", (now,)).fetchall()
        for row in rows:
            guild = self.bot.get_guild(row["guild_id"])
            if guild:
                try:
                    await self.release_member(guild, row["user_id"])
                except discord.HTTPException:
                    pass

    @expiry_check.before_loop
    async def before_expiry_check(self):
        await self.bot.wait_until_ready()
