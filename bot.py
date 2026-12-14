# bot.py | language: python | runtime: discord.py 2.x | target: MoUsE ticket + konkurs bot
import discord
from discord import app_commands
from discord.ui import View, Select, Button
import asyncio
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

TOKEN = os.getenv("DISCORD_TOKEN", "MTU3NzA2MjgxNjAzMDkxNjY0OA.GJvIXV.FiRf17pCZPTYpEeydlMCYSt6iP4EdWlh7dn2N8")
SITE = "https://mouse-bp07.onrender.com"
GUILD_ID = 1507304737077461002
TICKET_CATEGORY_NAME = "TICKETY"
DATA_FILE = Path("konkursy.json")

def load_data():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except:
            return {"konkursy": {}}
    return {"konkursy": {}}

def save_data(data):
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

data = load_data()

class Client(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        self.add_view(TicketView())
        self.add_view(CloseView())
        for kid, k in data.get("konkursy", {}).items():
            try:
                if datetime.fromisoformat(k["end"]) > datetime.utcnow():
                    self.add_view(KonkursView(kid))
            except:
                pass

client = Client()

class TicketSelect(Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Zakup", description="Chcę coś kupić", emoji="🛒"),
            discord.SelectOption(label="Pomoc", description="Potrzebuję pomocy", emoji="❓"),
            discord.SelectOption(label="Współpraca", description="Propozycja współpracy", emoji="🤝"),
            discord.SelectOption(label="Inne", description="Inna sprawa", emoji="📌"),
        ]
        super().__init__(placeholder="Wybierz kategorię...", options=options, min_values=1, max_values=1, custom_id="ticket_select")

    async def callback(self, interaction: discord.Interaction):
        try:
            await interaction.response.defer(ephemeral=True)
            category = discord.utils.get(interaction.guild.categories, name=TICKET_CATEGORY_NAME)
            if not category:
                category = await interaction.guild.create_category(TICKET_CATEGORY_NAME)

            overwrites = {
                interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
                interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
                interaction.guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True, manage_messages=True)
            }
            channel = await interaction.guild.create_text_channel(
                name=f"ticket-{interaction.user.name}",
                category=category,
                overwrites=overwrites
            )

            embed = discord.Embed(
                title=f"Ticket — {self.values[0]}",
                description=f"Cześć {interaction.user.mention}!\n\nOpisz swoją sprawę. Odpowiadamy zwykle w ciągu godziny.\n\nMożesz pingować administratora maksymalnie raz na 6 godzin.",
                color=0xe11d48
            )
            embed.set_footer(text="Cheap Shop • Tickety")

            await channel.send(embed=embed, view=CloseView())
            await interaction.followup.send(f"Ticket utworzony: {channel.mention}", ephemeral=True)
        except Exception as e:
            try:
                await interaction.followup.send(f"Błąd: {e}", ephemeral=True)
            except:
                pass

class TicketView(View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())

class CloseView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Zamknij ticket", style=discord.ButtonStyle.danger, custom_id="close_ticket")
    async def close(self, interaction: discord.Interaction, button: Button):
        try:
            await interaction.response.send_message("Zamykam ticket...", ephemeral=True)
            await asyncio.sleep(1.5)
            await interaction.channel.delete()
        except Exception as e:
            try:
                await interaction.followup.send(f"Nie udało się zamknąć: {e}", ephemeral=True)
            except:
                pass

@client.tree.command(name="ticketpanel", description="Wyślij panel ticketów")
@app_commands.describe(zdjecie="Wrzuć zdjęcie do panelu ticketów (opcjonalnie)")
async def ticketpanel(interaction: discord.Interaction, zdjecie: discord.Attachment = None):
    embed = discord.Embed(
        title="CHEAP SHOP × TICKETY",
        description="Wybierz kategorię poniżej, aby utworzyć ticket i skontaktować się z supportem.",
        color=0xe11d48
    )
    if zdjecie:
        embed.set_image(url=zdjecie.url)
    embed.set_footer(text="© 2026 Cheap Shop")
    await interaction.response.send_message(embed=embed, view=TicketView())

@client.tree.command(name="cennik", description="Pokaż cennik Mouse RAT")
@app_commands.describe(zdjecie="Wrzuć zdjęcie cennika")
async def cennik(interaction: discord.Interaction, zdjecie: discord.Attachment):
    embed = discord.Embed(
        title="CHEAP SHOP × CENNIK",
        description="Kliknij przycisk poniżej, aby zobaczyć pełną ofertę Mouse RAT.",
        color=0xe11d48
    )
    embed.set_image(url=zdjecie.url)
    embed.set_footer(text="© 2026 Cheap Shop")
    view = View()
    view.add_item(Button(label="Zobacz ofertę", url=SITE, style=discord.ButtonStyle.link, emoji="🔴"))
    await interaction.response.send_message(embed=embed, view=view)

class KonkursView(View):
    def __init__(self, konkurs_id: str):
        super().__init__(timeout=None)
        self.konkurs_id = konkurs_id

    @discord.ui.button(label="Dołącz / Wyjdź", style=discord.ButtonStyle.primary, custom_id="konkurs_join", emoji="🎉")
    async def join(self, interaction: discord.Interaction, button: Button):
        try:
            kid = self.konkurs_id
            if kid not in data["konkursy"]:
                await interaction.response.send_message("Ten konkurs już nie istnieje.", ephemeral=True)
                return
            k = data["konkursy"][kid]
            if datetime.fromisoformat(k["end"]) < datetime.utcnow():
                await interaction.response.send_message("Konkurs się skończył.", ephemeral=True)
                return

            uid = str(interaction.user.id)
            participants = k.setdefault("participants", [])
            if uid in participants:
                participants.remove(uid)
                save_data(data)
                await interaction.response.send_message("Wyszedłeś z konkursu.", ephemeral=True)
            else:
                participants.append(uid)
                save_data(data)
                await interaction.response.send_message("Dołączyłeś do konkursu! 🎉", ephemeral=True)

            try:
                embed = interaction.message.embeds[0]
                embed.set_field_at(2, name="👥 Uczestnicy", value=str(len(participants)), inline=True)
                await interaction.message.edit(embed=embed)
            except:
                pass
        except Exception as e:
            try:
                await interaction.response.send_message(f"Błąd: {e}", ephemeral=True)
            except:
                pass

@client.tree.command(name="konkurs", description="Stwórz nowy konkurs")
@app_commands.describe(nagroda="Nagroda", czas="Czas trwania (np. 1h, 30m, 2d)", opis="Dodatkowy opis (opcjonalnie)")
async def konkurs(interaction: discord.Interaction, nagroda: str, czas: str, opis: str = None):
    try:
        unit = czas[-1].lower()
        num = int(czas[:-1])
        if unit == "m":
            delta = timedelta(minutes=num)
        elif unit == "h":
            delta = timedelta(hours=num)
        elif unit == "d":
            delta = timedelta(days=num)
        else:
            raise ValueError("Użyj m/h/d (np. 30m, 2h, 1d)")

        end = datetime.utcnow() + delta
        kid = f"k{int(datetime.utcnow().timestamp())}"

        data["konkursy"][kid] = {
            "nagroda": nagroda,
            "opis": opis or "",
            "end": end.isoformat(),
            "channel": interaction.channel_id,
            "message": None,
            "participants": [],
            "author": interaction.user.id
        }
        save_data(data)

        embed = discord.Embed(
            title="🎉 KONKURS",
            description=opis or "Kliknij przycisk poniżej aby wziąć udział!",
            color=0x22c55e
        )
        embed.add_field(name="🎁 Nagroda", value=nagroda, inline=False)
        embed.add_field(name="⏰ Kończy się", value=f"<t:{int(end.timestamp())}:R> (<t:{int(end.timestamp())}:f>)", inline=False)
        embed.add_field(name="👥 Uczestnicy", value="0", inline=True)
        embed.set_footer(text="Cheap Shop • Konkursy")
        embed.set_thumbnail(url="https://i.imgur.com/placeholder.png")  # możesz zmienić na swoje logo

        view = KonkursView(kid)
        msg = await interaction.channel.send(embed=embed, view=view)
        data["konkursy"][kid]["message"] = msg.id
        save_data(data)

        client.add_view(view)
        await interaction.response.send_message("Konkurs utworzony.", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"Błąd: {e}", ephemeral=True)

@client.tree.command(name="konkursy", description="Lista aktywnych konkursów")
async def konkursy(interaction: discord.Interaction):
    now = datetime.utcnow()
    active = []
    for kid, k in list(data["konkursy"].items()):
        try:
            end = datetime.fromisoformat(k["end"])
            if end > now:
                active.append(f"`{kid}` — **{k['nagroda']}** • kończy się <t:{int(end.timestamp())}:R> • {len(k.get('participants', []))} osób")
            else:
                del data["konkursy"][kid]
        except:
            pass
    save_data(data)

    if not active:
        await interaction.response.send_message("Brak aktywnych konkursów.", ephemeral=True)
        return
    embed = discord.Embed(title="Aktywne konkursy", description="\n".join(active), color=0x22c55e)
    await interaction.response.send_message(embed=embed, ephemeral=True)

@client.event
async def on_ready():
    guild = discord.Object(id=GUILD_ID)
    client.tree.copy_global_to(guild=guild)
    await client.tree.sync(guild=guild)
    print(f"Zalogowano jako {client.user} | Komendy zsynchronizowane")

client.run(TOKEN)
