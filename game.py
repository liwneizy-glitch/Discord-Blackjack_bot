import random

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]


class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit

    @property
    def value(self):
        if self.rank in ("J", "Q", "K"):
            return 10
        if self.rank == "A":
            return 11
        return int(self.rank)

    def __str__(self):
        return f"{self.rank}{self.suit}"


class Deck:
    """Bộ bài dùng 6 bộ 52 lá trộn chung, tự động trộn lại khi gần hết."""

    def __init__(self, num_decks: int = 6):
        self.num_decks = num_decks
        self.cards = []
        self._build()

    def _build(self):
        self.cards = [Card(r, s) for _ in range(self.num_decks) for s in SUITS for r in RANKS]
        random.shuffle(self.cards)

    def draw(self) -> Card:
        if len(self.cards) < 20:
            self._build()
        return self.cards.pop()


def hand_value(cards):
    """Trả về (tổng điểm, có phải soft hand không - tức còn Ace tính là 11)."""
    total = sum(c.value for c in cards)
    aces = sum(1 for c in cards if c.rank == "A")
    while total > 21 and aces > 0:
        total -= 10
        aces -= 1
    is_soft = aces > 0
    return total, is_soft


def is_blackjack(cards):
    return len(cards) == 2 and hand_value(cards)[0] == 21


def format_hand(cards, hide_second=False):
    if hide_second and len(cards) >= 2:
        shown = [str(cards[0]), "🂠"]
        return " ".join(shown)
    return " ".join(str(c) for c in cards)


class BlackjackGame:
    """Đại diện cho một ván Blackjack của một người chơi."""

    def __init__(self, bet: int, deck: Deck = None):
        self.bet = bet
        self.deck = deck or Deck()
        self.player = [self.deck.draw(), self.deck.draw()]
        self.dealer = [self.deck.draw(), self.deck.draw()]
        self.doubled = False
        self.finished = False
        self.result = None  # "win", "lose", "push", "blackjack"

        # Xử lý blackjack tự nhiên ngay từ đầu
        if is_blackjack(self.player) or is_blackjack(self.dealer):
            self.finished = True
            self._settle_naturals()

    def _settle_naturals(self):
        player_bj = is_blackjack(self.player)
        dealer_bj = is_blackjack(self.dealer)
        if player_bj and dealer_bj:
            self.result = "push"
        elif player_bj:
            self.result = "blackjack"
        elif dealer_bj:
            self.result = "lose"

    def player_hit(self):
        self.player.append(self.deck.draw())
        if hand_value(self.player)[0] > 21:
            self.finished = True
            self.result = "lose"

    def player_double(self):
        self.doubled = True
        self.bet *= 2
        self.player_hit()
        if not self.finished:
            self.dealer_play()

    def player_stand(self):
        self.dealer_play()

    def dealer_play(self):
        self.finished = True
        # Dealer rút đến khi >=17 (dealer đứng ở soft 17)
        while True:
            total, _ = hand_value(self.dealer)
            if total >= 17:
                break
            self.dealer.append(self.deck.draw())

        player_total, _ = hand_value(self.player)
        dealer_total, _ = hand_value(self.dealer)

        if dealer_total > 21:
            self.result = "win"
        elif dealer_total > player_total:
            self.result = "lose"
        elif dealer_total < player_total:
            self.result = "win"
        else:
            self.result = "push"

    def payout(self):
        """Trả về số tiền cộng/trừ vào số dư (đã trừ tiền cược trước đó chưa tính ở đây)."""
        if self.result == "blackjack":
            return int(self.bet * 1.5)
        if self.result == "win":
            return self.bet
        if self.result == "push":
            return 0
        return -self.bet
