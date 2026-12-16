import discord
from discord.ext import commands
from database import connect

TICKET_TYPES = [
    ("شكوى على إداري", "complaint"),
    ("طلب أونر", "owner"),
    ("ثغرة بالماب", "map_bug"),
    ("دعم فني", "support"),
    ("استفسار", "question"),
]

class TicketSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=label, value=value) for label, value in TICKET_TYPES]
        super().__init__(placeholder="اختر نوع التذكرة", options=options, custom_id="ticket:type")

    async def callback(self, interaction: discord.Interaction):
        guild, user = interaction.guild, interaction.user
        with connect() as db:
            existing = db.execute(
                "SELECT channel_id FROM tickets WHERE guild_id=? AND user_id=? AND status='open'",
                (guild.id, user.id)
            ).fetchone()
        if existing and guild.get_channel(existing["channel_id"]):
            return await interaction.response.send_message(
                f"عندك تذكرة مفتوحة: {guild.get_channel(existing['channel_id']).mention}",
                ephemeral=True
            )
        category = discord.utils.get(guild.categories, name="التذاكر")
        if category is None:
            category = await guild.create_category("التذاكر")
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True)
        }
        channel = await guild.create_text_channel(
            f"تذكرة-{user.name}"[:90], category=category, overwrites=overwrites
        )
        with connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO tickets(channel_id,guild_id,user_id,ticket_type,status) VALUES(?,?,?,?,?)",
                (channel.id, guild.id, user.id, self.values[0], "open")
            )
        await channel.send(f"{user.mention} أهلًا بك. نوع التذكرة: **{self.values[0]}**")
        await interaction.response.send_message(f"تم فتح تذكرتك: {channel.mention}", ephemeral=True)

class TicketPanel(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())

class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        bot.add_view(TicketPanel())

    @commands.command(name="لوحة_تكت")
    @commands.has_permissions(administrator=True)
    async def ticket_panel(self, ctx):
        await ctx.send("🎫 **الدعم الفني — اختر نوع التذكرة من القائمة:**", view=TicketPanel())
