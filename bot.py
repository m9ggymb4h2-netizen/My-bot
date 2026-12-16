import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
from database import init_db
from jail import Jail
from tickets import Tickets

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("ضع DISCORD_TOKEN في متغيرات البيئة قبل التشغيل.")

intents = discord.Intents.default()
intents.message_content = True
intents.members = True


class ShalihMatar(commands.Bot):
    async def setup_hook(self):
        init_db()
        await self.add_cog(Jail(self))
        await self.add_cog(Tickets(self))
        await self.tree.sync()


bot = ShalihMatar(
    command_prefix="!",
    intents=intents,
    help_command=None,
    allowed_mentions=discord.AllowedMentions(
        everyone=False,
        roles=False
    )
)


@bot.event
async def on_ready():
    print(f"تم تسجيل الدخول باسم: {bot.user}")


bot.run(TOKEN)
