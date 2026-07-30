import os
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

import economy
from game import BlackjackGame, Deck, hand_value, format_hand, is_blackjack

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
print(f"Token đọc được: {repr(TOKEN)}")

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Lưu game đang diễn ra của mỗi user để tránh mở nhiều ván cùng lúc
active_games: dict[int, BlackjackGame] = {}
shared_deck = Deck()


def build_embed(game: BlackjackGame, user: discord.User, reveal_dealer: bool = False):
    player_total, _ = hand_value(game.player)
    embed = discord.Embed(title="🎰 Blackjack", color=discord.Color.gold())
    embed.add_field(
        name=f"Bài của {user.display_name} ({player_total})",
        value=format_hand(game.player),
        inline=False,
    )

    if reveal_dealer or game.finished:
        dealer_total, _ = hand_value(game.dealer)
        embed.add_field(
            name=f"Bài của Dealer ({dealer_total})",
            value=format_hand(game.dealer),
            inline=False,
        )
    else:
        embed.add_field(
            name="Bài của Dealer (?)",
            value=format_hand(game.dealer, hide_second=True),
            inline=False,
        )

    embed.add_field(name="Tiền cược", value=f"💰 {game.bet}", inline=True)

    if game.finished:
        result_text = {
            "win": "🎉 Bạn thắng!",
            "lose": "😢 Bạn thua.",
            "push": "🤝 Hòa, hoàn lại tiền cược.",
            "blackjack": "🂡 Blackjack! Thắng 3:2!",
        }.get(game.result, "")
        embed.add_field(name="Kết quả", value=result_text, inline=False)

    return embed


class BlackjackView(discord.ui.View):
    def __init__(self, game: BlackjackGame, user_id: int):
        super().__init__(timeout=60)
        self.game = game
        self.user_id = user_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Đây không phải ván của bạn!", ephemeral=True)
            return False
        return True

    async def _finish(self, interaction: discord.Interaction):
        for child in self.children:
            child.disabled = True
        payout = self.game.payout()
        new_balance = await economy.change_balance(self.user_id, payout)
        embed = build_embed(self.game, interaction.user, reveal_dealer=True)
        embed.add_field(name="Số dư hiện tại", value=f"💰 {new_balance}", inline=False)
        await interaction.response.edit_message(embed=embed, view=self)
        active_games.pop(self.user_id, None)
        self.stop()

    @discord.ui.button(label="Rút bài (Hit)", style=discord.ButtonStyle.primary, emoji="🃏")
    async def hit(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.game.player_hit()
        if self.game.finished:
            await self._finish(interaction)
        else:
            embed = build_embed(self.game, interaction.user)
            await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="Dừng (Stand)", style=discord.ButtonStyle.secondary, emoji="✋")
    async def stand(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.game.player_stand()
        await self._finish(interaction)

    @discord.ui.button(label="Gấp đôi (Double)", style=discord.ButtonStyle.danger, emoji="⏫")
    async def double(self, interaction: discord.Interaction, button: discord.ui.Button):
        balance = await economy.get_balance(self.user_id)
        if balance < self.game.bet:
            await interaction.response.send_message(
                "Bạn không đủ tiền để gấp đôi cược!", ephemeral=True
            )
            return
        self.game.player_double()
        await self._finish(interaction)

    async def on_timeout(self):
        if not self.game.finished:
            self.game.player_stand()
            payout = self.game.payout()
            await economy.change_balance(self.user_id, payout)
        active_games.pop(self.user_id, None)


@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Đã đăng nhập với tên {bot.user} (ID: {bot.user.id})")


@bot.tree.command(name="balance", description="Xem số dư tiền ảo của bạn")
async def balance(interaction: discord.Interaction):
    bal = await economy.get_balance(interaction.user.id)
    await interaction.response.send_message(f"💰 Số dư của bạn: **{bal}**")


@bot.tree.command(name="daily", description="Nhận tiền thưởng hàng ngày")
async def daily(interaction: discord.Interaction):
    success, value = await economy.claim_daily(interaction.user.id)
    if success:
        await interaction.response.send_message(f"🎁 Bạn đã nhận **{value}** tiền thưởng hàng ngày!")
    else:
        hours = value // 3600
        minutes = (value % 3600) // 60
        await interaction.response.send_message(
            f"⏳ Bạn cần chờ thêm **{hours} giờ {minutes} phút** để nhận thưởng tiếp theo."
        )


@bot.tree.command(name="leaderboard", description="Bảng xếp hạng người giàu nhất")
async def leaderboard(interaction: discord.Interaction):
  top = await economy.leaderboard(10)
  if not top:
    await interaction.response.send_message("Chưa có dữ liệu xếp hạng.")
    return

  # Thông báo cho Discord biết bot đang xử lý dữ liệu (tránh bị timeout 3s)
  await interaction.response.defer()

  lines = []
  for i, (user_id, bal) in enumerate(top, start=1):
    # 1. Thử lấy từ cache trước
    user = bot.get_user(user_id)

    # 2. Nếu không có trong cache, gọi API lấy tên thật từ Discord
    if user is None:
      try:
        user = await bot.fetch_user(user_id)
      except discord.NotFound:
        user = None

    name = user.display_name if user else f"User {user_id}"
    lines.append(f"**{i}.** {name} — 💰 **{bal:,}**")

  embed = discord.Embed(
      title="🏆 Bảng xếp hạng đại gia",
      description="\n".join(lines),
      color=discord.Color.gold(),
  )
  await interaction.followup.send(embed=embed)


@bot.tree.command(name="blackjack", description="Chơi Blackjack với tiền cược")
@app_commands.describe(bet="Số tiền bạn muốn cược")
async def blackjack(interaction: discord.Interaction, bet: int):
    user_id = interaction.user.id

    if bet <= 0:
        await interaction.response.send_message("Tiền cược phải lớn hơn 0!", ephemeral=True)
        return

    if user_id in active_games:
        await interaction.response.send_message(
            "Bạn đang có một ván chưa kết thúc!", ephemeral=True
        )
        return

    balance_amount = await economy.get_balance(user_id)
    if bet > balance_amount:
        await interaction.response.send_message(
            f"Bạn không đủ tiền! Số dư hiện tại: 💰 {balance_amount}", ephemeral=True
        )
        return

    game = BlackjackGame(bet, deck=shared_deck)
    active_games[user_id] = game

    if game.finished:
        payout = game.payout()
        new_balance = await economy.change_balance(user_id, payout)
        embed = build_embed(game, interaction.user, reveal_dealer=True)
        embed.add_field(name="Số dư hiện tại", value=f"💰 {new_balance}", inline=False)
        active_games.pop(user_id, None)
        await interaction.response.send_message(embed=embed)
        return

    view = BlackjackView(game, user_id)
    embed = build_embed(game, interaction.user)
    await interaction.response.send_message(embed=embed, view=view)


if __name__ == "__main__":
    if not TOKEN:
        raise RuntimeError(
            "Không tìm thấy DISCORD_TOKEN. Hãy tạo file .env và điền token vào (xem README.md)."
        )
    bot.run(TOKEN)
