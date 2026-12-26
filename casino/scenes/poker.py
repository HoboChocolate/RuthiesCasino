"""Video poker: pick a game, then deal, hold and draw."""
import pygame

from .. import art
from .. import config as C
from .. import ui
from ..games import poker_logic as PL

CARD_W, CARD_H = 230, 320
CARD_Y = 386
CARD_X0 = (C.WIDTH - (5 * CARD_W + 4 * 30)) // 2
DENOMS = [1, 2, 5, 10, 25]


def card_rect(i):
    return pygame.Rect(CARD_X0 + i * (CARD_W + 30), CARD_Y, CARD_W, CARD_H)


def auto_holds(hand, variant):
    """Which cards a helpful machine holds for you after the deal."""
    cat = PL.evaluate(hand, variant)
    wild = [PL._is_wild(c, variant) for c in hand]
    if cat in ("royal", "natural_royal", "straight_flush", "full_house", "flush", "straight",
               "wild_royal", "five_kind", "four_deuces", "four_aces_kicker", "four_low_kicker"):
        return [True] * 5
    ranks = [c[0] for c in hand]
    counts = {}
    for c, w in zip(hand, wild):
        if not w:
            counts[c[0]] = counts.get(c[0], 0) + 1
    holds = list(wild)
    if cat is None:
        return holds
    if cat == "kings" and any(wild):
        top = max(r for r, w in zip(ranks, wild) if not w)
        return [w or r == top for r, w in zip(ranks, wild)]
    for i, (r, w) in enumerate(zip(ranks, wild)):
        if not w and counts.get(r, 0) >= 2:
            holds[i] = True
    if cat in ("jacks", "tens", "kings"):
        # keep only the paying pair
        pair = max(r for r, n in counts.items() if n >= 2)
        holds = [w or r == pair for r, w in zip(ranks, wild)]
    if any(wild) and cat == "three_kind":
        top = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
        holds = [w or r == top for r, w in zip(ranks, wild)]
    return holds


class PokerScene(ui.Scene):
    title = "Video Poker"
    unseen = ("reveal", "result_time", "result_delay", "_warm_todo", "_warm_style")

    def __init__(self, app):
        super().__init__(app)
        self.mode = "menu"
        self.variant = PL.VARIANTS[0]
        self.round = None
        self.hand = []
        self.holds = [False] * 5
        self.reveal = [0.0] * 5
        self.state = "ready"   # ready -> holding -> ready
        self.coins = 5
        self.denom = 1
        self.last_cat = None
        self.last_win = 0
        self.message = ""
        self.result_time = 0
        self._build_menu()
        self._build_play()

    # ------------------------------------------------------------------ menu
    def _build_menu(self):
        self.menu_buttons = []
        colors = [(30, 100, 210), (20, 140, 150), (200, 70, 40), (190, 40, 110),
                  (120, 60, 190), (150, 30, 30), (20, 140, 70), (210, 140, 20)]
        for i, v in enumerate(PL.VARIANTS):
            x = 60 + (i % 2) * 750
            y = 190 + (i // 2) * 128
            b = ui.Button((x, y, 730, 112), v.name, lambda v=v: self.start(v), color=colors[i],
                          size=44, sub=v.blurb, sound="bet")
            self.menu_buttons.append(b)
        self.style_rects = []
        for i in range(len(art.DECK_STYLES)):
            self.style_rects.append(pygame.Rect(200 + i * 210, 760, 110, 154))

    def start(self, variant):
        self.variant = variant
        self.title = variant.name
        self.mode = "play"
        self.hand = []
        self.state = "ready"
        self.last_cat = None
        self.last_win = 0
        self.message = "Press DEAL to play. BET MAX plays 5 coins."
        self._sync()

    # ------------------------------------------------------------------ play
    def _build_play(self):
        self.hold_buttons = []
        for i in range(5):
            r = card_rect(i)
            b = ui.Button((r.x, r.bottom + 12, r.w, 70), "HOLD", lambda i=i: self.toggle(i),
                          color=(230, 170, 20), text_color=(40, 20, 0), size=40, sound="hold")
            self.hold_buttons.append(b)
        y, h = 880, 105
        self.b_games = ui.Button((40, y, 190, h), "GAMES", self.to_menu, color=(150, 40, 160),
                                 size=36)
        self.b_style = ui.Button((250, y, 210, h), "CARDS", self.next_style, color=(60, 90, 160),
                                 size=34, sub="NEW LOOK")
        self.b_denom = ui.Button((480, y, 200, h), "COIN 1", self.next_denom,
                                 color=(20, 130, 130), size=34, sub="CREDITS")
        self.b_betone = ui.Button((700, y, 220, h), "BET ONE", self.bet_one, color=(200, 60, 40),
                                  size=36, sound="bet")
        self.b_betmax = ui.Button((940, y, 220, h), "BET MAX", self.bet_max, color=(200, 60, 40),
                                  size=36, sound="bet")
        self.b_deal = ui.Button((1180, y, 380, h), "DEAL", self.deal_or_draw, color=(25, 150, 75),
                                size=52, sound=None)
        self.play_buttons = self.hold_buttons + [self.b_games, self.b_style, self.b_denom,
                                                 self.b_betone, self.b_betmax, self.b_deal]

    def _sync(self):
        holding = self.state == "holding"
        for i, b in enumerate(self.hold_buttons):
            b.visible = holding
            b.lit = holding and self.holds[i]
            b.label = "HELD" if b.lit else "HOLD"
        for b in (self.b_games, self.b_style, self.b_denom, self.b_betone, self.b_betmax):
            b.enabled = not holding
        self.b_deal.label = "DRAW" if holding else "DEAL"
        self.b_deal.lit = True
        self.b_denom.label = f"COIN {self.denom}"
        self.b_denom.sub = "CREDIT" if self.denom == 1 else "CREDITS"
        self.buttons = self.play_buttons if self.mode == "play" else self.menu_buttons

    def enter(self):
        self._sync()

    # ------------------------------------------------------------------ memory
    def get_memory(self):
        return {"variant": self.variant.key if self.mode == "play" else None,
                "denom": self.denom, "coins": self.coins}

    def set_memory(self, mem):
        self.denom = mem.get("denom", 1) if mem.get("denom", 1) in DENOMS else 1
        self.coins = min(5, max(1, int(mem.get("coins", 5))))
        variant = PL.VARIANTS_BY_KEY.get(mem.get("variant"))
        if variant:
            self.start(variant)        # straight back to the game they were playing
        else:
            self.hand = []
            self.state = "ready"
            self.to_menu()

    def busy(self):
        return self.mode == "play" and (self.state == "holding" or
                                         getattr(self, "result_delay", 0) > 0)

    def to_menu(self):
        self.mode = "menu"
        self.title = "Video Poker"
        self._sync()

    def next_style(self):
        bank = self.app.bank
        bank.set_pref("deck_style", (bank.prefs.get("deck_style", 0) + 1) % len(art.DECK_STYLES))
        self.app.toast.show(art.DECK_STYLES[bank.prefs["deck_style"]]["name"], 1.2, C.WHITE)

    def next_denom(self):
        self.denom = DENOMS[(DENOMS.index(self.denom) + 1) % len(DENOMS)]
        self._sync()

    def bet_one(self):
        self.coins = self.coins % 5 + 1
        self.last_cat = None
        self._sync()

    def bet_max(self):
        self.coins = 5
        self.deal()

    def deal_or_draw(self):
        if self.state == "holding":
            self.draw_cards()
        else:
            self.deal()

    def toggle(self, i):
        if self.state != "holding":
            return
        self.holds[i] = not self.holds[i]
        self._sync()

    def deal(self):
        bet = self.coins * self.denom
        if not self.app.bank.bet(bet):
            self.app.need_credits()
            return
        self.app.status.shown = self.app.bank.credits
        self.round = PL.PokerRound(self.variant, C.luck("poker", self.app.bank.prefs))
        self.hand = list(self.round.hand)
        self.holds = auto_holds(self.hand, self.variant)
        self.reveal = [0.12 + i * 0.1 for i in range(5)]
        self.state = "holding"
        self.last_cat = None
        self.last_win = 0
        cat = PL.evaluate(self.hand, self.variant)
        if cat:
            self.message = f"You have {PL.NAMES[cat]}!  Pick cards to HOLD, then DRAW."
        else:
            self.message = "Touch the cards you want to HOLD, then press DRAW."
        self.app.sounds.play("deal")
        self._sync()

    def draw_cards(self):
        final = self.round.draw(self.holds)
        k = 0
        for i in range(5):
            if not self.holds[i]:
                self.reveal[i] = 0.12 + k * 0.1
                k += 1
        self.hand = final
        cat = PL.evaluate(final, self.variant)
        win = self.variant.payout(cat, self.coins, self.app.lucky) * self.denom
        self.last_cat = cat
        self.last_win = win
        self.state = "ready"
        self.result_delay = 0.15 + k * 0.1
        self.app.sounds.play("deal")
        self._sync()

    def _announce(self):
        cat, win = self.last_cat, self.last_win
        if cat:
            jackpot = cat in ("royal", "natural_royal", "four_deuces")
            self.app.bank.win(win, self.variant.name, jackpot=jackpot)
            self.message = f"{PL.NAMES[cat]}!   You win {ui.fmt(win)}!"
            big = win >= 50 * self.coins * self.denom
            self.app.sounds.play("bigwin" if big else "win")
            if big:
                self.app.toast.show(f"{PL.NAMES[cat]}!  {ui.fmt(win)}", 3.0)
        else:
            self.message = "So close! Press DEAL to play again."

    # ------------------------------------------------------------------ events
    def handle(self, ev):
        if self.mode == "menu":
            if super().handle(ev):
                return True
            if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                for i, r in enumerate(self.style_rects):
                    if r.inflate(20, 60).collidepoint(ev.pos):
                        self.app.bank.set_pref("deck_style", i)
                        self.app.sounds.play("click")
            return False
        if super().handle(ev):
            return True
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.state == "holding":
            for i in range(5):
                if card_rect(i).collidepoint(ev.pos):
                    self.toggle(i)
                    self.app.sounds.play("hold")
                    return True
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.deal_or_draw()
            elif pygame.K_1 <= ev.key <= pygame.K_5:
                self.toggle(ev.key - pygame.K_1)
        return False

    def update(self, dt):
        self._warm_cards()
        if self.mode != "play":
            return
        for i in range(5):
            if self.reveal[i] > 0:
                self.reveal[i] -= dt
                if self.reveal[i] <= 0:
                    self.app.sounds.play("deal")
        if getattr(self, "result_delay", 0) > 0:
            self.result_delay -= dt
            if self.result_delay <= 0:
                self._announce()
        self.result_time += dt

    def _warm_cards(self):
        """Draw the current deck ahead of time, one card a frame, so dealing never stutters."""
        style = self.app.bank.prefs.get("deck_style", 0)
        if getattr(self, "_warm_style", None) != style:
            self._warm_style = style
            self._warm_todo = [PL.JOKER] + [(r, s) for r in range(14, 1, -1) for s in "SHDC"]
        if self._warm_todo and not any(t > 0 for t in self.reveal):
            art.card_face(self._warm_todo.pop(), style, CARD_W, CARD_H)

    # ------------------------------------------------------------------ drawing
    def moment(self):
        done = getattr(self, "result_delay", 0) <= 0
        return ([t > 0 for t in self.reveal], done,
                self.last_cat and int(self.result_time * 4) % 2)

    def draw(self, surf):
        surf.blit(self._bg(), (0, 0))
        if self.mode == "menu":
            self._draw_menu(surf)
        else:
            self._draw_play(surf)

    SCREEN = pygame.Rect(26, 106, 1548, 752)
    MENU_SCREEN = pygame.Rect(26, 106, 1548, 880)

    @property
    def glass_rects(self):
        return (self.SCREEN if self.mode == "play" else self.MENU_SCREEN,)

    def _bg(self):
        from .. import cabinets
        if self.mode == "play":
            return cabinets.machine_front(C.CABINET_STYLE, (30, 90, 200), [self.SCREEN],
                                          (0, 872, C.WIDTH, C.HEIGHT - 872),
                                          fills=[((35, 70, 170), (12, 20, 80))])
        return cabinets.machine_front(C.CABINET_STYLE, (30, 90, 200), [self.MENU_SCREEN], None,
                                      fills=[((35, 70, 170), (12, 20, 80))])

    def _draw_menu(self, surf):
        ui.text(surf, "Choose Your Video Poker Game", 54, C.GOLD, center=(C.WIDTH // 2, 145),
                outline=2, outline_color=(60, 20, 0))
        self.draw_buttons(surf)
        ui.text(surf, "Pick your cards:", 36, C.WHITE, midleft=(60, 735))
        cur = self.app.bank.prefs.get("deck_style", 0)
        for i, r in enumerate(self.style_rects):
            if i == cur:
                ui.glow(surf, r, (255, 240, 120), spread=18, radius=12, strength=200)
                pygame.draw.rect(surf, C.GOLD, r.inflate(12, 12), 5, border_radius=12)
            surf.blit(art.card_back(i, r.w, r.h), r)
            face = art.card_face((14, "H"), i, 80, 112)
            surf.blit(face, (r.right - 30, r.y + 30))
            ui.fit_text(surf, art.DECK_STYLES[i]["name"], 20, C.WHITE,
                        pygame.Rect(r.x - 40, r.bottom + 6, r.w + 120, 30))

    def _draw_play(self, surf):
        self._draw_paytable(surf)
        style = self.app.bank.prefs.get("deck_style", 0)
        for i in range(5):
            r = card_rect(i)
            if not self.hand:
                surf.blit(art.card_back(style, CARD_W, CARD_H), r)
                continue
            ui.panel(surf, r.move(6, 8), color=(0, 0, 0), border=None, radius=18, alpha=90)
            if self.reveal[i] > 0:
                surf.blit(art.card_back(style, CARD_W, CARD_H), r)
            else:
                surf.blit(art.card_face(self.hand[i], style, CARD_W, CARD_H), r)
            if self.state == "holding" and self.holds[i]:
                pygame.draw.rect(surf, (255, 215, 0), r.inflate(10, 10), 6, border_radius=20)
                tag = pygame.Rect(0, 0, 150, 52)
                tag.midtop = (r.centerx, r.y - 30)
                ui.panel(surf, tag, color=(230, 30, 40), border=C.WHITE, radius=12, alpha=255, width=3)
                ui.text(surf, "HELD", 36, C.WHITE, center=tag.center, shadow=False)
        # message + meters
        y = 838
        ui.fit_text(surf, self.message, 34, C.WHITE, pygame.Rect(330, y - 26, 940, 52))
        bet = self.coins * self.denom
        ui.text(surf, f"BET {ui.fmt(bet)}", 40, C.GOLD, midleft=(50, y))
        done = getattr(self, "result_delay", 0) <= 0
        shown_win = self.last_win if done else 0
        wcol = (120, 255, 140) if shown_win else (200, 200, 220)
        ui.text(surf, f"WIN {ui.fmt(shown_win)}", 40, wcol, midright=(C.WIDTH - 50, y))
        self.draw_buttons(surf)

    def _draw_paytable(self, surf):
        v = self.variant
        box = pygame.Rect(44, 118, C.WIDTH - 88, 228)
        ui.panel(surf, box, color=(10, 15, 60), border=C.GOLD, radius=16, alpha=235)
        rows = v.table_for(self.app.lucky)
        half = (len(rows) + 1) // 2
        rh = min(44, (box.h - 20) // half)
        flash = int(self.result_time * 4) % 2 == 0
        win_cat = self.last_cat if getattr(self, "result_delay", 0) <= 0 else None
        for i, (cat, _) in enumerate(rows):
            col = i // half
            row = i % half
            x = box.x + 30 + col * (box.w // 2)
            y = box.y + 12 + row * rh
            rr = pygame.Rect(x - 12, y, box.w // 2 - 36, rh - 2)
            hit = cat == win_cat
            if hit and flash:
                pygame.draw.rect(surf, (230, 40, 50), rr, border_radius=8)
            pay = v.payout(cat, self.coins, self.app.lucky) * self.denom
            name_col = C.WHITE if hit else (255, 240, 120)
            ui.text(surf, PL.NAMES[cat], int(rh * 0.66), name_col,
                    midleft=(rr.x + 12, rr.centery), shadow=False)
            ui.text(surf, ui.fmt(pay), int(rh * 0.74), C.WHITE if hit else (120, 255, 150),
                    midright=(rr.right - 12, rr.centery), shadow=False)
        pygame.draw.line(surf, C.GOLD_DARK, (box.centerx, box.y + 12), (box.centerx, box.bottom - 12), 2)
