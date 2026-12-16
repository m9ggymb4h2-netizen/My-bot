import os, json, random, time, datetime
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents, help_command=None,
                   allowed_mentions=discord.AllowedMentions(everyone=False, roles=False))

DATA = "data.json"
try:
    with open(DATA, encoding="utf-8") as f:
        db = json.load(f)
except FileNotFoundError:
    db = {"bank": {}, "jail": {}}

def save():
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False)

def account(m):
    return db["bank"].setdefault(f"{m.guild.id}-{m.id}", {"money": 0, "daily": 0, "work": 0, "rob": 0})

def wait_left(acc, key, seconds):
    left = int(acc[key] + seconds - time.time())
    return f"{left // 3600} ساعة و {left % 3600 // 60} دقيقة و {left % 60} ثانية" if left > 0 else None

def can_act(ctx, m):
    if m == ctx.guild.owner or m == ctx.guild.me:
        return False
    return ctx.author == ctx.guild.owner or ctx.author.top_role > m.top_role

# ===== التكت =====
class CloseView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="إغلاق التكت", emoji="🔒", style=discord.ButtonStyle.danger, custom_id="ticket_close")
    async def close(self, interaction, button):
        await interaction.response.send_message("جاري الإغلاق...")
        await interaction.channel.delete()

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="فتح تكت", emoji="🎫", style=discord.ButtonStyle.primary, custom_id="ticket_open")
    async def open(self, interaction, button):
        await interaction.response.defer(ephemeral=True)
        guild, user = interaction.guild, interaction.user
        old = discord.utils.get(guild.text_channels, topic=f"ticket-{user.id}")
        if old:
            return await interaction.followup.send(f"عندك تكت مفتوح: {old.mention}", ephemeral=True)
        cat = discord.utils.get(guild.categories, name="التكتات") or await guild.create_category("التكتات")
        perms = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True),
        }
        ch = await guild.create_text_channel(f"تكت-{user.name}", category=cat, overwrites=perms, topic=f"ticket-{user.id}")
        await ch.send(f"هلا {user.mention}، اكتب مشكلتك وبيرد عليك المسؤول.", view=CloseView())
        await interaction.followup.send(f"انفتح تكتك: {ch.mention}", ephemeral=True)

@bot.command(name="تكت")
@commands.has_permissions(administrator=True)
async def ticket_panel(ctx):
    await ctx.send("🎫 **الدعم الفني**\nاضغط الزر عشان تفتح تكت.", view=TicketView())

# ===== الإدارة =====
@bot.command(name="مسح")
@commands.has_permissions(manage_messages=True)
async def clear(ctx, number: int = 10):
    await ctx.channel.purge(limit=max(1, min(number, 100)) + 1)

@bot.command(name="طرد")
@commands.has_permissions(kick_members=True)
async def kick(ctx, m: discord.Member, *, reason="بدون سبب"):
    if not can_act(ctx, m):
        return await ctx.send("ما تقدر على هذا العضو.")
    await m.kick(reason=reason)
    await ctx.send(f"👢 انطرد {m.display_name}")

@bot.command(name="باند")
@commands.has_permissions(ban_members=True)
async def ban(ctx, m: discord.Member, *, reason="بدون سبب"):
    if not can_act(ctx, m):
        return await ctx.send("ما تقدر على هذا العضو.")
    await m.ban(reason=reason)
    await ctx.send(f"🔨 تبند {m.display_name}")

@bot.command(name="اسكت")
@commands.has_permissions(moderate_members=True)
async def mute(ctx, m: discord.Member, minutes: int = 10):
    if not can_act(ctx, m):
        return await ctx.send("ما تقدر على هذا العضو.")
    minutes = max(1, min(minutes, 40000))
    await m.timeout(datetime.timedelta(minutes=minutes))
    await ctx.send(f"🔇 {m.mention} ساكت {minutes} دقيقة")

@bot.command(name="تكلم")
@commands.has_permissions(moderate_members=True)
async def unmute(ctx, m: discord.Member):
    await m.timeout(None)
    await ctx.send(f"🔊 {m.mention} تقدر تتكلم")

@bot.command(name="قفل")
@commands.has_permissions(manage_channels=True)
async def lock(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
    await ctx.send("🔒 انقفلت القناة")

@bot.command(name="فتح")
@commands.has_permissions(manage_channels=True)
async def unlock(ctx):
    await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None)
    await ctx.send("🔓 انفتحت القناة")

# ===== السجن =====
@bot.command(name="سجن")
@commands.has_permissions(manage_roles=True)
async def jail(ctx, m: discord.Member, *, reason="بدون سبب"):
    key = f"{ctx.guild.id}-{m.id}"
    if key in db["jail"]:
        return await ctx.send("هو مسجون أصلاً.")
    if not can_act(ctx, m) or m.top_role >= ctx.guild.me.top_role:
        return await ctx.send("ما أقدر أسجنه، رتبته أعلى.")
    role = discord.utils.get(ctx.guild.roles, name="مسجون") or await ctx.guild.create_role(name="مسجون")
    cell = discord.utils.get(ctx.guild.text_channels, name="السجن")
    if not cell:
        cell = await ctx.guild.create_text_channel("السجن", overwrites={
            ctx.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            ctx.guild.me: discord.PermissionOverwrite(view_channel=True)})
    await cell.set_permissions(role, view_channel=True, send_messages=True)
    for ch in ctx.guild.channels:
        if ch != cell:
            await ch.set_permissions(role, view_channel=False, send_messages=False, connect=False)
    old = [r for r in m.roles[1:] if r.is_assignable()]
    db["jail"][key] = [r.id for r in old]
    save()
    if old:
        await m.remove_roles(*old)
    await m.add_roles(role)
    if m.voice:
        await m.move_to(None)
    await ctx.send(f"⛓️ انسجن {m.mention} | السبب: {reason}")

@bot.command(name="عفو")
@commands.has_permissions(manage_roles=True)
async def release(ctx, m: discord.Member):
    key = f"{ctx.guild.id}-{m.id}"
    if key not in db["jail"]:
        return await ctx.send("هو مو مسجون.")
    role = discord.utils.get(ctx.guild.roles, name="مسجون")
    if role:
        await m.remove_roles(role)
    old = [ctx.guild.get_role(i) for i in db["jail"][key]]
    old = [r for r in old if r and r.is_assignable()]
    if old:
        await m.add_roles(*old)
    del db["jail"][key]
    save()
    await ctx.send(f"🕊️ طلع {m.mention} من السجن")

# ===== البنك =====
@bot.command(name="فلوس")
async def balance(ctx, m: discord.Member = None):
    m = m or ctx.author
    await ctx.send(f"💰 رصيد {m.display_name}: {account(m)['money']}")

@bot.command(name="راتب")
async def daily(ctx):
    acc = account(ctx.author)
    left = wait_left(acc, "daily", 86400)
    if left:
        return await ctx.send(f"⏳ ارجع بعد {left}")
    acc["money"] += 1000
    acc["daily"] = time.time()
    save()
    await ctx.send("💵 استلمت راتبك 1000")

@bot.command(name="عمل")
async def work(ctx):
    acc = account(ctx.author)
    left = wait_left(acc, "work", 600)
    if left:
        return await ctx.send(f"⏳ ارتاح، ارجع بعد {left}")
    pay = random.randint(100, 500)
    acc["money"] += pay
    acc["work"] = time.time()
    save()
    await ctx.send(f"🛠️ اشتغلت وكسبت {pay}")

@bot.command(name="تحويل")
async def transfer(ctx, m: discord.Member, amount: int):
    a, b = account(ctx.author), account(m)
    if m.bot or m == ctx.author or amount <= 0 or a["money"] < amount:
        return await ctx.send("❌ التحويل ما يصير، تأكد من رصيدك والعضو.")
    a["money"] -= amount
    b["money"] += amount
    save()
    await ctx.send(f"✅ حولت {amount} إلى {m.display_name}")

@bot.command(name="نهب")
async def rob(ctx, m: discord.Member):
    a, b = account(ctx.author), account(m)
    if m.bot or m == ctx.author or b["money"] < 100:
        return await ctx.send("❌ ما تقدر تنهبه.")
    left = wait_left(a, "rob", 3600)
    if left:
        return await ctx.send(f"⏳ الشرطة تراقبك، ارجع بعد {left}")
    a["rob"] = time.time()
    if random.random() < 0.4:
        amount = random.randint(50, b["money"] // 2)
        a["money"] += amount
        b["money"] -= amount
        await ctx.send(f"🥷 نهبت {amount} من {m.display_name}")
    else:
        fine = min(a["money"], 200)
        a["money"] -= fine
        await ctx.send(f"🚓 انمسكت ودفعت غرامة {fine}")
    save()

@bot.command(name="توب")
async def top(ctx):
    prefix = f"{ctx.guild.id}-"
    rows = sorted(((k, v["money"]) for k, v in db["bank"].items() if k.startswith(prefix)), key=lambda x: -x[1])[:10]
    text = "\n".join(f"{i}. <@{k[len(prefix):]}> : {money}" for i, (k, money) in enumerate(rows, 1))
    await ctx.send("🏆 **أغنى الأعضاء**\n" + (text or "ما فيه أحد للحين"))

# ===== المساعدة =====
@bot.command(name="اوامر")
async def help_cmd(ctx):
    await ctx.send(
        "**🎫 التكت:** !تكت\n"
        "**🛡️ الإدارة:** !مسح 10 | !طرد @ | !باند @ | !اسكت @ 10 | !تكلم @ | !قفل | !فتح\n"
        "**⛓️ السجن:** !سجن @ | !عفو @\n"
        "**💰 البنك:** !راتب | !عمل | !فلوس | !تحويل @ 100 | !نهب @ | !توب")

@bot.event
async def setup_hook():
    bot.add_view(TicketView())
    bot.add_view(CloseView())

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ ما عندك صلاحية.")
    elif isinstance(error, (commands.MissingRequiredArgument, commands.BadArgument)):
        await ctx.send("❌ الأمر ناقص أو غلط، اكتب !اوامر")
    else:
        print(error)
        await ctx.send("❌ صار خطأ، تأكد إن رتبة البوت فوق وعنده صلاحيات.")

bot.run(os.getenv("TOKEN"))
