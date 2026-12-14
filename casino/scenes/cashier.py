"""The cashier's cage: get credits, cash out, and see how the day is going."""
import pygame

from .. import config as C
from .. import ui
from .lobby import floor_background


class Cashier(ui.Scene):
    title = "Cashier"

    def __init__(self, app):
        super().__init__(app)
        self.bg = floor_background()
        self.confirm = False
        self.voucher = 0
        self.voucher_time = 0
        green = (25, 150, 75)
        self.buy_buttons = []
        for i, amt in enumerate([100, 500, 1000, 5000]):
            x = 90 + (i % 2) * 330
            y = 470 + (i // 2) * 140
            b = ui.Button((x, y, 300, 115), f"+{ui.fmt(amt)}", lambda a=amt: self.buy(a),
                          color=green, size=50, sub="GET CREDITS", sound="coin")
            self.buy_buttons.append(b)
        self.b_cashout = ui.Button((90, 770, 630, 100), "CASH OUT", self.ask_cashout,
                                   color=(190, 40, 50), size=46)
        self.b_yes = ui.Button((90, 770, 300, 100), "YES, CASH OUT", self.cashout,
                               color=(190, 40, 50), size=30)
        self.b_no = ui.Button((420, 770, 300, 100), "NO, KEEP", self.cancel,
                              color=(60, 90, 160), size=34)
        self.b_floor = ui.Button((C.WIDTH - 420, 890, 380, 90), "BACK TO FLOOR",
                                 lambda: app.go("lobby"), color=(150, 40, 160), size=38)
        self._sync()

    def _sync(self):
        self.b_yes.visible = self.b_no.visible = self.confirm
        self.b_cashout.visible = not self.confirm
        self.b_cashout.enabled = self.app.bank.credits > 0
        self.buttons = self.buy_buttons + [self.b_cashout, self.b_yes, self.b_no, self.b_floor]

    def enter(self):
        self.confirm = False
        self._sync()

    def buy(self, amt):
        self.app.bank.buy(amt)
        self.app.toast.show(f"+{ui.fmt(amt)} CREDITS. GOOD LUCK!", 1.6)
        self._sync()

    def ask_cashout(self):
        self.confirm = True
        self._sync()

    def cancel(self):
        self.confirm = False
        self._sync()

    def cashout(self):
        self.voucher = self.app.bank.cash_out()
        self.voucher_time = 6.0
        self.app.status.shown = 0
        self.app.sounds.play("bigwin")
        self.confirm = False
        self._sync()

    def update(self, dt):
        self.voucher_time = max(0, self.voucher_time - dt)
        self.b_cashout.enabled = self.app.bank.credits > 0

    def draw(self, surf):
        surf.blit(self.bg, (0, 0))
        # the cage window with bars
        cage = pygame.Rect(40, 112, C.WIDTH - 80, 300)
        ui.panel(surf, cage, color=(255, 245, 215), border=C.GOLD_DARK, radius=22, alpha=255, width=6)
        ui.text(surf, "CASHIER'S CAGE", 64, (20, 120, 60), center=(cage.centerx, cage.y + 60),
                kind="serif", outline=2, outline_color=(255, 255, 255))
        bank = self.app.bank
        ui.text(surf, f"Welcome, {bank.name}! How can we help?", 38, (90, 50, 20),
                center=(cage.centerx, cage.y + 135), shadow=False)
        ui.text(surf, f"{bank.name}'s balance", 34, (90, 50, 20), center=(cage.centerx, cage.y + 200),
                shadow=False)
        ui.text(surf, f"{ui.fmt(bank.credits)} credits", 60, (20, 130, 60),
                center=(cage.centerx, cage.y + 255), shadow=False)
        for x in range(cage.x + 20, cage.right - 10, 44):
            pygame.draw.line(surf, (215, 170, 50), (x, cage.y + 6), (x, cage.y + 22), 6)
        # left: buttons area
        left = pygame.Rect(60, 430, 690, 460)
        ui.panel(surf, left, color=(40, 15, 60), alpha=215)
        # right: the day's numbers
        right = pygame.Rect(790, 430, 770, 440)
        ui.panel(surf, right, color=(40, 15, 60), alpha=215)
        ui.text(surf, "YOUR LUCKY NUMBERS", 40, C.GOLD, center=(right.centerx, right.y + 45))
        st = bank.stats
        rows = [
            ("Total won", ui.fmt(st["total_won"])),
            ("Biggest win", ui.fmt(st["biggest_win"])),
            ("  won at", st.get("biggest_win_game") or "-"),
            ("Games played", ui.fmt(st["games_played"])),
            ("Jackpots hit", ui.fmt(st["jackpots"])),
            ("Credits taken", ui.fmt(st["bought"])),
            ("Cashed out", ui.fmt(st["cashed_out"])),
        ]
        for i, (k, v) in enumerate(rows):
            y = right.y + 105 + i * 46
            ui.text(surf, k, 32, C.WHITE, midleft=(right.x + 40, y))
            ui.fit_text(surf, v, 34, (120, 255, 150), pygame.Rect(right.centerx + 20, y - 20,
                                                                  right.w // 2 - 50, 40))
        self.draw_buttons(surf)
        if self.confirm:
            ui.text(surf, "Cash out all credits?", 34, C.WHITE, center=(405, 742))
        if self.voucher_time > 0:
            self._draw_voucher(surf)

    def _draw_voucher(self, surf):
        r = pygame.Rect(0, 0, 760, 380)
        r.center = (C.WIDTH // 2, C.HEIGHT // 2 + 30)
        shade = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 140))
        surf.blit(shade, (0, 0))
        pygame.draw.rect(surf, (255, 255, 240), r, border_radius=12)
        pygame.draw.rect(surf, (40, 140, 70), r.inflate(-24, -24), 4, border_radius=8)
        ui.text(surf, "CASH OUT VOUCHER", 50, (40, 140, 70), center=(r.centerx, r.y + 70),
                kind="serif", shadow=False)
        ui.text(surf, "Ruthie's Casino", 30, (90, 60, 20), center=(r.centerx, r.y + 130),
                shadow=False)
        ui.text(surf, f"{ui.fmt(self.voucher)} CREDITS", 64, (20, 20, 20),
                center=(r.centerx, r.y + 215), shadow=False)
        ui.text(surf, "Thanks for playing! Come back soon!", 30, (90, 60, 20),
                center=(r.centerx, r.y + 300), shadow=False)

    def handle(self, ev):
        if self.voucher_time > 0 and ev.type == pygame.MOUSEBUTTONUP:
            self.voucher_time = 0
            return True
        return super().handle(ev)
