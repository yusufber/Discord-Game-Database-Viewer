import discord
from discord.ext import commands

from config import DATABASE, TOKEN
import logic

intents = discord.Intents.default()
intents.message_content = True  # prefix komutları için gerekli
bot = commands.Bot(command_prefix="/", intents=intents)

db = logic.DB_Manager(DATABASE)

MAX_LINES = 15  # tek mesajda çok uzamasın diye


def chunk_lines(lines, size=MAX_LINES):
    for i in range(0, len(lines), size):
        yield lines[i:i + size]


async def send_lines(ctx, title, lines):
    if not lines:
        await ctx.send("Sonuç bulunamadı.")
        return

    # Çok satır varsa parçalara böl
    for idx, part in enumerate(chunk_lines(lines), start=1):
        header = f"**{title}**" if idx == 1 else f"**{title} (devam {idx})**"
        await ctx.send(header + "\n" + "\n".join(part))


@bot.event
async def on_ready():
    print(f"{bot.user} çalışıyor")


@bot.command(help="Geliştiriciye göre oyunları listeler. Örn: /dev Nintendo")
async def dev(ctx, *, developer: str):
    games = db.games_by_dev(developer)
    lines = [row["title"] for row in games]
    await send_lines(ctx, f"🎮 Developer: {developer}", lines)


@bot.command(help="Tür'e göre oyunları listeler. Örn: /genre Action")
async def genre(ctx, *, genre: str):
    games = db.games_by_genre(genre)
    lines = [row["title"] for row in games]
    await send_lines(ctx, f"🏷️ Genre: {genre}", lines)


@bot.command(help="Konsola göre oyunları listeler. Örn: /console PS4")
async def console(ctx, *, console: str):
    games = db.games_by_console(console)
    lines = [row["title"] for row in games]
    await send_lines(ctx, f"🕹️ Console: {console}", lines)


@bot.command(help="Yayıncıya göre oyunları listeler. Örn: /pub Ubisoft")
async def pub(ctx, *, publisher: str):
    games = db.games_by_publisher(publisher)
    lines = [row["title"] for row in games]
    await send_lines(ctx, f"🏢 Publisher: {publisher}", lines)


@bot.command(help="Belirli puanın üstündeki oyunları listeler. Örn: /highscore 8.5")
async def highscore(ctx, threshold: float = 8.0):
    games = db.games_above_score(threshold)
    lines = [f'{row["title"]} (⭐ {row["critic_score"]})' for row in games]
    await send_lines(ctx, f"⭐ {threshold}+ puan oyunlar", lines)


@bot.command(help="Top 5 critic score. Örn: /top5")
async def top5(ctx):
    games = db.top_rated(5)
    lines = [f'{row["title"]} ⭐ {row["critic_score"]}' for row in games]
    await send_lines(ctx, "🏆 Top 5 (critic_score)", lines)


@bot.command(help="En düşük 5 critic score. Örn: /worst5")
async def worst5(ctx):
    games = db.worst_rated(5)
    lines = [f'{row["title"]} ⭐ {row["critic_score"]}' for row in games]
    await send_lines(ctx, "💀 Worst 5 (critic_score)", lines)


@bot.command(help="Tür sayımı. Örn: /count genre Action  | /count publisher Nintendo")
async def count(ctx, category: str, *, value: str):
    total = db.count_by_field(category, value)
    if total is None:
        await ctx.send("Kategori sadece: genre, publisher, developer, console olabilir.")
        return
    await ctx.send(f'**{value}** için ({category}) toplam **{total}** oyun var.')


@bot.command(help="Tür'e göre öneri verir. Örn: /recommend RPG")
async def recommend(ctx, *, genre: str):
    game = db.recommend_by_genre(genre)
    await ctx.send(f'Sana şunu öneriyorum: **{game[0]["title"]}**' if game else "Oyun bulunamadı.")


@bot.command(help="Yayıncının ortalama critic score'u. Örn: /pubscore EA")
async def pubscore(ctx, *, publisher: str):
    avg = db.avg_score_by_publisher(publisher)
    await ctx.send(f"{publisher} ortalama puan: **{avg:.2f}**" if avg is not None else "Veri yok.")


@bot.command(help="Bir türün en iyi oyununu söyler. Örn: /bestgenre Action")
async def bestgenre(ctx, *, genre: str):
    game = db.best_by_genre(genre)
    await ctx.send(
        f'{genre} türünün en iyisi: **{game[0]["title"]} (⭐ {game[0]["critic_score"]})**'
        if game else "Bulunamadı."
    )


@bot.command(help="Rastgele oyun. Örn: /randomgame")
async def randomgame(ctx):
    game = db.random_game()
    await ctx.send(f'🎲 Rastgele oyun: **{game[0]["title"]}**' if game else "Bulunamadı.")


@bot.command(help="Sürpriz: rastgele oyun + puan. Örn: /surprise")
async def surprise(ctx):
    game = db.select(
        "SELECT title, critic_score, console FROM games ORDER BY RANDOM() LIMIT 1"
    )
    if not game:
        await ctx.send("Bulunamadı.")
        return
    await ctx.send(f'🎁 **{game[0]["title"]}** | ⭐ {game[0]["critic_score"]} | 🕹️ {game[0]["console"]}')


@bot.command(help="En çok satan 5 oyun (total_sales). Örn: /topsales")
async def topsales(ctx):
    games = db.top_sales(5)
    lines = [f'{row["title"]} 💰 {row["total_sales"]}M' for row in games]
    await send_lines(ctx, "💰 Top 5 Sales (total_sales)", lines)


@bot.command(help="Belirli konsolda en çok satanlar. Örn: /sales PS4 10")
async def sales(ctx, console: str, limit: int = 10):
    limit = max(1, min(limit, 25))
    games = db.sales_by_console(console, limit)
    lines = [f'{row["title"]} 💰 {row["total_sales"]}M' for row in games]
    await send_lines(ctx, f"💰 {console} satış liderleri (Top {limit})", lines)


@bot.command(help="Yayıncı listesini gösterir (ilk 50). Örn: /publishers")
async def publishers(ctx):
    pubs = db.publisher_list(50)
    await ctx.send(", ".join(row["publisher"] for row in pubs) if pubs else "Bulunamadı.")


@bot.command(help="Konsol listesini gösterir (ilk 50). Örn: /consoles")
async def consoles(ctx):
    items = db.console_list(50)
    await ctx.send(", ".join(row["console"] for row in items) if items else "Bulunamadı.")


@bot.command(help="Tür listesini gösterir (ilk 50). Örn: /genres")
async def genres(ctx):
    items = db.genre_list(50)
    await ctx.send(", ".join(row["genre"] for row in items) if items else "Bulunamadı.")


bot.run(TOKEN)
