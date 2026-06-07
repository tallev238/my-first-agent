import pygame
import sqlite3
import hashlib
import random
import math
import sys
import os

# ── Constants ────────────────────────────────────────────────────────────────
WIN_W, WIN_H = 480, 640
FPS = 60
DB_PATH = os.path.join(os.path.dirname(__file__), "users.db")

# Colors — Neon City theme
SKY_TOP    = (10,  6,   32)    # deep night purple
SKY_BOT    = (28,  16,  56)    # lighter purple near horizon
GROUND_COL = (16,  10,  30)    # dark ground
PIPE_COL   = (83, 164, 56)
PIPE_DARK  = (60, 120, 40)
# Neon palette
NEON_CYAN   = (0,   240, 255)
NEON_PINK   = (255, 40,  170)
NEON_PURPLE = (170, 70,  255)
NEON_YELLOW = (255, 230, 80)
NEON_GREEN  = (80,  255, 160)
WINDOW_COLS = [(255, 220, 120), (120, 220, 255), (255, 140, 200), (180, 255, 180)]
WHITE      = (255, 255, 255)
BLACK      = (0,   0,   0)
RED        = (220, 50,  50)
DARK_BLUE  = (30,  60, 120)
BTN_GREEN  = (60, 180,  80)
BTN_HOVER  = (80, 210, 100)
BTN_RED    = (200, 60,  60)
BTN_RHOV   = (230, 90,  90)
BTN_BLUE   = (60, 120, 200)
BTN_BHOV   = (90, 150, 230)
BTN_PURPLE = (130, 60, 200)
BTN_PHOV   = (160, 90, 230)
GOLD       = (255, 215, 0)

GRAVITY    = 0.45
FLAP_VEL   = -8.5
PIPE_GAP   = 175
PIPE_SPEED = 3.0
GROUND_H   = 60

# ── Character definitions ─────────────────────────────────────────────────────
CHARACTERS = [
    {
        "id":   "bird",
        "name": "Bird",
        "desc": "The classic!",
        "bg":   (255, 240, 100),
    },
    {
        "id":   "frog",
        "name": "Frog",
        "desc": "Ribbit ribbit!",
        "bg":   (140, 220, 100),
    },
    {
        "id":   "cat",
        "name": "Cat",
        "desc": "9 lives!",
        "bg":   (255, 180, 120),
    },
    {
        "id":   "panda",
        "name": "Panda",
        "desc": "Bamboo lover!",
        "bg":   (210, 220, 240),
    },
]


# ── Draw character (reused for preview + gameplay) ────────────────────────────
def draw_character(surface, char_id, cx, cy, r=20, wing_frame=0):
    """Draw any animal character centered at (cx, cy) with radius r."""

    if char_id == "bird":
        # Wing animation offsets
        wing_offsets = [(-4, -10), (-4, 0), (-4, 8)]
        wx, wy = wing_offsets[wing_frame % 3]
        wing_pts = [
            (cx + wx,      cy + wy),
            (cx + wx - int(r * 0.9), cy + wy - 4),
            (cx + wx - int(r * 0.7), cy + wy + int(r * 0.5)),
        ]
        pygame.draw.polygon(surface, (255, 170, 0), wing_pts)
        # Body
        pygame.draw.circle(surface, (255, 220, 0), (cx, cy), r)
        pygame.draw.circle(surface, (220, 180, 0), (cx, cy), r, 2)
        # Eye
        pygame.draw.circle(surface, WHITE, (cx + int(r * 0.4), cy - int(r * 0.3)), int(r * 0.3))
        pygame.draw.circle(surface, BLACK, (cx + int(r * 0.5), cy - int(r * 0.25)), int(r * 0.15))
        # Beak
        beak_pts = [
            (cx + r - 2, cy),
            (cx + r + int(r * 0.5), cy + int(r * 0.15)),
            (cx + r - 2, cy + int(r * 0.4)),
        ]
        pygame.draw.polygon(surface, (255, 120, 0), beak_pts)

    elif char_id == "frog":
        # Eye bumps on top
        eye_lx = cx - int(r * 0.55)
        eye_rx = cx + int(r * 0.55)
        eye_y  = cy - int(r * 0.85)
        for ex in (eye_lx, eye_rx):
            pygame.draw.circle(surface, (50, 160, 50), (ex, eye_y), int(r * 0.38))
            pygame.draw.circle(surface, WHITE,          (ex, eye_y), int(r * 0.26))
            pygame.draw.circle(surface, BLACK,          (ex, eye_y), int(r * 0.13))
        # Body
        pygame.draw.circle(surface, (60, 180, 60), (cx, cy), r)
        # Belly
        pygame.draw.ellipse(surface, (150, 230, 130),
                            pygame.Rect(cx - int(r * 0.55), cy - int(r * 0.45),
                                        int(r * 1.1), int(r * 1.0)))
        # Mouth (smile arc via lines)
        for dx in range(-int(r * 0.4), int(r * 0.4), 2):
            dy = int((dx ** 2) / (r * 1.5))
            pygame.draw.circle(surface, (30, 120, 30),
                               (cx + dx, cy + int(r * 0.45) + dy), 1)
        # Front feet / flippers (wing analog)
        flip_offsets = [(-6, -8), (-2, 0), (2, 6)]
        fx, fy = flip_offsets[wing_frame % 3]
        pygame.draw.ellipse(surface, (50, 160, 50),
                            pygame.Rect(cx - r - 14 + fx, cy + fy, 14, 9))

    elif char_id == "cat":
        # Tail animation (behind body)
        tail_pts_list = [
            [(cx - r + 4, cy + r - 6), (cx - r - 14, cy + r + 8), (cx - r - 8, cy + r + 14)],
            [(cx - r + 4, cy + r - 6), (cx - r - 10, cy + r + 12), (cx - r - 4, cy + r + 16)],
            [(cx - r + 4, cy + r - 6), (cx - r - 6, cy + r + 10),  (cx - r + 2, cy + r + 14)],
        ]
        pygame.draw.polygon(surface, (240, 130, 50), tail_pts_list[wing_frame % 3])
        # Ears
        ear_l = [(cx - int(r * 0.7), cy - r), (cx - int(r * 0.25), cy - r),
                 (cx - int(r * 0.5), cy - r - int(r * 0.7))]
        ear_r = [(cx + int(r * 0.25), cy - r), (cx + int(r * 0.7), cy - r),
                 (cx + int(r * 0.5), cy - r - int(r * 0.7))]
        pygame.draw.polygon(surface, (255, 160, 70), ear_l)
        pygame.draw.polygon(surface, (255, 160, 70), ear_r)
        # Inner ear
        pygame.draw.polygon(surface, (255, 200, 180),
                            [(cx - int(r * 0.6), cy - r - 2),
                             (cx - int(r * 0.3), cy - r - 2),
                             (cx - int(r * 0.45), cy - r - int(r * 0.5))])
        pygame.draw.polygon(surface, (255, 200, 180),
                            [(cx + int(r * 0.3), cy - r - 2),
                             (cx + int(r * 0.6), cy - r - 2),
                             (cx + int(r * 0.45), cy - r - int(r * 0.5))])
        # Body
        pygame.draw.circle(surface, (255, 160, 70), (cx, cy), r)
        pygame.draw.circle(surface, (230, 130, 50), (cx, cy), r, 2)
        # Eyes
        for ex, ey in [(cx - int(r * 0.35), cy - int(r * 0.2)),
                       (cx + int(r * 0.35), cy - int(r * 0.2))]:
            pygame.draw.circle(surface, (180, 220, 100), (ex, ey), int(r * 0.28))
            pygame.draw.ellipse(surface, BLACK,
                                pygame.Rect(ex - int(r * 0.08), ey - int(r * 0.22),
                                            int(r * 0.16), int(r * 0.44)))
        # Nose
        pygame.draw.circle(surface, (255, 130, 160), (cx, cy + int(r * 0.2)), int(r * 0.12))
        # Whiskers
        for side, sign in [(-1, -1), (1, 1)]:
            for wy_off in [-3, 0, 3]:
                x1 = cx + sign * int(r * 0.15)
                x2 = cx + sign * int(r * 1.1)
                y  = cy + int(r * 0.2) + wy_off
                pygame.draw.line(surface, (80, 50, 30), (x1, y), (x2, y), 1)

    elif char_id == "panda":
        # Wing / paw animation
        paw_offsets = [(-4, -8), (-2, 0), (0, 6)]
        px, py = paw_offsets[wing_frame % 3]
        pygame.draw.circle(surface, BLACK,
                           (cx - r - 8 + px, cy + py), int(r * 0.35))
        # Body
        pygame.draw.circle(surface, WHITE, (cx, cy), r)
        pygame.draw.circle(surface, (180, 180, 180), (cx, cy), r, 2)
        # Black ears
        for ex in (cx - int(r * 0.65), cx + int(r * 0.65)):
            pygame.draw.circle(surface, BLACK, (ex, cy - r + 2), int(r * 0.38))
        # Eye patches
        for ex in (cx - int(r * 0.38), cx + int(r * 0.38)):
            pygame.draw.ellipse(surface, BLACK,
                                pygame.Rect(ex - int(r * 0.25), cy - int(r * 0.28),
                                            int(r * 0.5), int(r * 0.45)))
            pygame.draw.circle(surface, WHITE, (ex, cy - int(r * 0.1)), int(r * 0.18))
            pygame.draw.circle(surface, BLACK, (ex, cy - int(r * 0.1)), int(r * 0.1))
        # Nose
        pygame.draw.ellipse(surface, BLACK,
                            pygame.Rect(cx - int(r * 0.18), cy + int(r * 0.1),
                                        int(r * 0.36), int(r * 0.22)))
        # Mouth
        for dx, dy_add in [(-5, 3), (5, 3)]:
            pygame.draw.arc(surface, BLACK,
                            pygame.Rect(cx + dx - 5, cy + int(r * 0.28),
                                        10, 8), 3.3, 6.0, 2)


# ── Database ─────────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    UNIQUE NOT NULL,
            password_hash TEXT    NOT NULL,
            high_score    INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def register_user(username: str, password: str) -> tuple[bool, str]:
    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(password) < 4:
        return False, "Password must be at least 4 characters."
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username.strip(), _hash(password))
        )
        conn.commit()
        conn.close()
        return True, "Account created!"
    except sqlite3.IntegrityError:
        return False, "Username already taken."


def login_user(username: str, password: str) -> tuple[bool, str]:
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT password_hash FROM users WHERE username = ?",
        (username.strip(),)
    ).fetchone()
    conn.close()
    if row is None:
        return False, "User not found."
    if row[0] != _hash(password):
        return False, "Wrong password."
    return True, "OK"


def get_high_score(username: str) -> int:
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute(
        "SELECT high_score FROM users WHERE username = ?", (username,)
    ).fetchone()
    conn.close()
    return row[0] if row else 0


def update_high_score(username: str, score: int):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE users SET high_score = ? WHERE username = ? AND high_score < ?",
        (score, username, score)
    )
    conn.commit()
    conn.close()


# ── Input Box ────────────────────────────────────────────────────────────────
class InputBox:
    def __init__(self, x, y, w, h, placeholder="", secret=False):
        self.rect        = pygame.Rect(x, y, w, h)
        self.placeholder = placeholder
        self.secret      = secret
        self.text        = ""
        self.active      = False
        self.cursor_vis  = True
        self.cursor_tick = 0
        self.font        = pygame.font.SysFont("Arial", 22)
        self.ph_font     = pygame.font.SysFont("Arial", 22, italic=True)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key not in (pygame.K_RETURN, pygame.K_TAB):
                if len(self.text) < 32:
                    self.text += event.unicode

    def update(self):
        self.cursor_tick += 1
        if self.cursor_tick >= 30:
            self.cursor_vis  = not self.cursor_vis
            self.cursor_tick = 0

    def draw(self, surface):
        border_color = WHITE if self.active else (150, 180, 220)
        pygame.draw.rect(surface, (20, 40, 80), self.rect, border_radius=8)
        pygame.draw.rect(surface, border_color, self.rect, 2, border_radius=8)

        if self.text:
            display = "●" * len(self.text) if self.secret else self.text
            txt_surf = self.font.render(display, True, WHITE)
            surface.blit(txt_surf, (self.rect.x + 10, self.rect.y + (self.rect.h - txt_surf.get_height()) // 2))
        else:
            ph_surf = self.ph_font.render(self.placeholder, True, (120, 150, 190))
            surface.blit(ph_surf, (self.rect.x + 10, self.rect.y + (self.rect.h - ph_surf.get_height()) // 2))

        if self.active and self.cursor_vis:
            display = "●" * len(self.text) if self.secret else self.text
            cx = self.rect.x + 10 + self.font.size(display)[0] + 2
            cy1 = self.rect.y + 8
            cy2 = self.rect.y + self.rect.h - 8
            pygame.draw.line(surface, WHITE, (cx, cy1), (cx, cy2), 2)


# ── Button ────────────────────────────────────────────────────────────────────
class Button:
    def __init__(self, x, y, w, h, label, color, hover_color):
        self.rect        = pygame.Rect(x, y, w, h)
        self.label       = label
        self.color       = color
        self.hover_color = hover_color
        self.font        = pygame.font.SysFont("Arial", 22, bold=True)

    def draw(self, surface):
        mouse = pygame.mouse.get_pos()
        col = self.hover_color if self.rect.collidepoint(mouse) else self.color
        pygame.draw.rect(surface, col, self.rect, border_radius=10)
        pygame.draw.rect(surface, WHITE, self.rect, 2, border_radius=10)
        txt = self.font.render(self.label, True, WHITE)
        surface.blit(txt, (
            self.rect.centerx - txt.get_width() // 2,
            self.rect.centery - txt.get_height() // 2
        ))

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and
                event.button == 1 and
                self.rect.collidepoint(event.pos))


# ── Bird (player entity) ──────────────────────────────────────────────────────
class Bird:
    X = 90

    def __init__(self, char_id="bird"):
        self.y          = WIN_H // 2 - 50
        self.vel        = 0.0
        self.alive      = True
        self.angle      = 0
        self.wing_frame = 0
        self.wing_tick  = 0
        self.radius     = 20
        self.char_id    = char_id

    def flap(self):
        self.vel = FLAP_VEL

    def update(self):
        self.vel   += GRAVITY
        self.y     += self.vel
        self.angle  = max(-30, min(90, self.vel * 4))

        self.wing_tick += 1
        if self.wing_tick >= 8:
            self.wing_frame = (self.wing_frame + 1) % 3
            self.wing_tick  = 0

        if self.y - self.radius <= 0:
            self.y   = self.radius
            self.vel = 0
        if self.y + self.radius >= WIN_H - GROUND_H:
            self.alive = False

    def get_rect(self):
        return pygame.Rect(
            self.X - self.radius + 4,
            int(self.y) - self.radius + 4,
            self.radius * 2 - 8,
            self.radius * 2 - 8,
        )

    def draw(self, surface):
        draw_character(surface, self.char_id, self.X, int(self.y),
                       self.radius, self.wing_frame)


# ── Pipe ──────────────────────────────────────────────────────────────────────
class Pipe:
    WIDTH = 70

    def __init__(self, x):
        gap_center = random.randint(180, WIN_H - GROUND_H - 180)
        self.top_rect = pygame.Rect(x, 0, self.WIDTH, gap_center - PIPE_GAP // 2)
        self.bot_rect = pygame.Rect(
            x,
            gap_center + PIPE_GAP // 2,
            self.WIDTH,
            WIN_H - GROUND_H - (gap_center + PIPE_GAP // 2)
        )
        self.passed = False

    def scroll(self, speed):
        self.top_rect.x -= speed
        self.bot_rect.x -= speed

    def off_screen(self):
        return self.top_rect.right < 0

    def collides(self, bird_rect):
        return (bird_rect.colliderect(self.top_rect) or
                bird_rect.colliderect(self.bot_rect))

    @staticmethod
    def _crystal(surface, rect):
        """Draw a translucent glowing crystal block."""
        body = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        body.fill((20, 200, 255, 60))                       # translucent cyan glass
        sheen_w = max(4, rect.w // 5)
        pygame.draw.rect(body, (180, 255, 255, 95),
                         pygame.Rect(rect.w // 4, 0, sheen_w, rect.h))   # sheen
        pygame.draw.rect(body, (255, 255, 255, 60),
                         pygame.Rect(rect.w - rect.w // 3, 0, 3, rect.h))  # highlight
        surface.blit(body, rect.topleft)
        pygame.draw.rect(surface, NEON_PURPLE, rect, 3, border_radius=6)  # outer glow
        pygame.draw.rect(surface, NEON_CYAN,   rect, 2, border_radius=6)  # bright edge

    def draw(self, surface):
        for rect in (self.top_rect, self.bot_rect):
            self._crystal(surface, rect)
            cap = pygame.Rect(rect.x - 6,
                              rect.bottom - 26 if rect == self.top_rect else rect.y,
                              self.WIDTH + 12, 26)
            self._crystal(surface, cap)
            pygame.draw.rect(surface, NEON_CYAN, cap, 2, border_radius=6)


# ── Background — Neon City (pre-generated star field + skyline) ───────────────
def _gen_stars(n=80):
    """Generate a static star field: (x, y, size, twinkle_phase)."""
    return [(random.randint(0, WIN_W),
             random.randint(0, WIN_H - GROUND_H - 130),
             random.randint(1, 2),
             random.uniform(0, 6.28)) for _ in range(n)]


def _gen_buildings():
    """Generate a static city skyline: list of [x, w, h, color, windows]."""
    buildings = []
    x = -15
    while x < WIN_W + 30:
        w   = random.randint(42, 72)
        h   = random.randint(80, 200)
        col = random.choice([(28, 18, 58), (38, 22, 70), (22, 16, 48)])
        wins = []
        for wy in range(14, h - 12, 18):
            for wx in range(8, w - 8, 15):
                if random.random() < 0.55:
                    wins.append((wx, wy, random.choice(WINDOW_COLS)))
        buildings.append((x, w, h, col, wins))
        x += w + random.randint(2, 9)
    return buildings


_STARS     = _gen_stars()
_BUILDINGS = _gen_buildings()


def draw_background(surface, tick=0):
    # Night-sky gradient
    for row in range(WIN_H - GROUND_H):
        t = row / (WIN_H - GROUND_H)
        r = int(SKY_TOP[0] + (SKY_BOT[0] - SKY_TOP[0]) * t)
        g = int(SKY_TOP[1] + (SKY_BOT[1] - SKY_TOP[1]) * t)
        b = int(SKY_TOP[2] + (SKY_BOT[2] - SKY_TOP[2]) * t)
        pygame.draw.line(surface, (r, g, b), (0, row), (WIN_W, row))

    # Twinkling stars
    for (sx, sy, size, phase) in _STARS:
        tw     = (math.sin(tick * 0.05 + phase) + 1) * 0.5     # 0..1
        bright = int(110 + 145 * tw)
        col    = (bright, bright, min(255, bright + 25))
        if size == 1:
            surface.set_at((sx, sy), col)
        else:
            pygame.draw.circle(surface, col, (sx, sy), size)

    base_y = WIN_H - GROUND_H

    # City skyline with glowing windows
    for (bx, bw, bh, bcol, wins) in _BUILDINGS:
        pygame.draw.rect(surface, bcol, pygame.Rect(bx, base_y - bh, bw, bh))
        pygame.draw.line(surface, NEON_PURPLE,
                         (bx, base_y - bh), (bx + bw, base_y - bh), 1)
        for (wx, wy, wcol) in wins:
            flick = (math.sin(tick * 0.04 + wx * 0.7 + wy + bx) + 1) * 0.5
            if flick > 0.22:
                a = flick
                c = (int(wcol[0] * a), int(wcol[1] * a), int(wcol[2] * a))
                pygame.draw.rect(surface, c,
                                 pygame.Rect(bx + wx, base_y - bh + wy, 5, 7))

    # Dark ground + neon strip
    pygame.draw.rect(surface, GROUND_COL, pygame.Rect(0, base_y, WIN_W, GROUND_H))
    pygame.draw.line(surface, NEON_CYAN, (0, base_y),     (WIN_W, base_y),     3)
    pygame.draw.line(surface, NEON_PINK, (0, base_y + 5), (WIN_W, base_y + 5), 1)


# ── Translucent panel helper ──────────────────────────────────────────────────
def draw_panel(surface, x, y, w, h, alpha=210):
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    panel.fill((15, 35, 75, alpha))
    surface.blit(panel, (x, y))
    pygame.draw.rect(surface, (80, 130, 200), pygame.Rect(x, y, w, h), 2, border_radius=12)


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    init_db()
    pygame.init()
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("Flappy Bird")
    clock  = pygame.time.Clock()

    font_big   = pygame.font.SysFont("Arial", 42, bold=True)
    font_med   = pygame.font.SysFont("Arial", 28, bold=True)
    font_small = pygame.font.SysFont("Arial", 20)
    font_tiny  = pygame.font.SysFont("Arial", 16, italic=True)
    font_title = pygame.font.SysFont("Arial", 54, bold=True)

    # ── State ─────────────────────────────────────────────────────────────────
    # login | register | char_select | playing | game_over
    game_state    = "login"
    current_user  = None
    selected_char = "bird"     # currently highlighted in char_select
    active_char   = "bird"     # character used in gameplay
    score         = 0
    high_score    = 0
    new_best      = False
    bird          = None
    pipes         = []
    pipe_timer    = 0
    pipe_speed    = PIPE_SPEED
    score_pop     = 0.0        # score-flash animation (1.0 = full pop, decays)
    error_msg     = ""
    success_msg   = ""
    msg_timer     = 0
    anim_tick     = 0          # global tick for preview animations

    PANEL_W = 360
    PANEL_X = (WIN_W - PANEL_W) // 2

    # ── Login widgets ─────────────────────────────────────────────────────────
    login_user_box = InputBox(PANEL_X + 30, 260, PANEL_W - 60, 46, "Username")
    login_pass_box = InputBox(PANEL_X + 30, 326, PANEL_W - 60, 46, "Password", secret=True)
    login_boxes    = [login_user_box, login_pass_box]
    btn_login    = Button(PANEL_X + 30,  400, 140, 46, "Login",    BTN_GREEN, BTN_HOVER)
    btn_to_reg   = Button(PANEL_X + 190, 400, 140, 46, "Register", BTN_BLUE,  BTN_BHOV)

    # ── Register widgets ──────────────────────────────────────────────────────
    reg_user_box = InputBox(PANEL_X + 30, 260, PANEL_W - 60, 46, "New username")
    reg_pass_box = InputBox(PANEL_X + 30, 326, PANEL_W - 60, 46, "Password (min 4 chars)", secret=True)
    reg_boxes    = [reg_user_box, reg_pass_box]
    btn_create = Button(PANEL_X + 30,  400, 140, 46, "Create", BTN_GREEN, BTN_HOVER)
    btn_back   = Button(PANEL_X + 190, 400, 140, 46, "Back",   BTN_RED,   BTN_RHOV)

    # ── Char-select Play button ───────────────────────────────────────────────
    btn_play = Button(WIN_W // 2 - 80, 560, 160, 50, "Play!", BTN_GREEN, BTN_HOVER)

    # ── Game-over buttons ─────────────────────────────────────────────────────
    btn_restart    = Button(WIN_W // 2 - 170, 455, 110, 44, "Play Again",  BTN_GREEN,  BTN_HOVER)
    btn_change_chr = Button(WIN_W // 2 - 55,  455, 110, 44, "Change",      BTN_PURPLE, BTN_PHOV)
    btn_logout     = Button(WIN_W // 2 + 60,  455, 110, 44, "Logout",      BTN_RED,    BTN_RHOV)

    # ── Card layout (2 × 2 grid) ──────────────────────────────────────────────
    CARD_W, CARD_H = 170, 145
    CARD_GAP       = 14
    GRID_X         = (WIN_W - (2 * CARD_W + CARD_GAP)) // 2
    GRID_Y         = 150
    card_rects = []
    for i, ch in enumerate(CHARACTERS):
        col = i % 2
        row = i // 2
        cx  = GRID_X + col * (CARD_W + CARD_GAP)
        cy  = GRID_Y + row * (CARD_H + CARD_GAP)
        card_rects.append(pygame.Rect(cx, cy, CARD_W, CARD_H))

    # ── Helpers ───────────────────────────────────────────────────────────────
    def reset_game(char_id):
        nonlocal bird, pipes, pipe_timer, score, pipe_speed, new_best, active_char, score_pop
        active_char = char_id
        bird        = Bird(char_id)
        pipes       = []
        pipe_timer  = 0
        score       = 0
        pipe_speed  = PIPE_SPEED
        score_pop   = 0.0
        new_best    = False

    def set_error(msg):
        nonlocal error_msg, success_msg, msg_timer
        error_msg   = msg
        success_msg = ""
        msg_timer   = FPS * 3

    def set_success(msg):
        nonlocal error_msg, success_msg, msg_timer
        success_msg = msg
        error_msg   = ""
        msg_timer   = FPS * 3

    # ── Main loop ─────────────────────────────────────────────────────────────
    running = True
    while running:
        clock.tick(FPS)
        anim_tick += 1
        events = pygame.event.get()

        for event in events:
            if event.type == pygame.QUIT:
                running = False

        # ──────────────────────── LOGIN ──────────────────────────────────────
        if game_state == "login":
            for box in login_boxes:
                for event in events:
                    box.handle_event(event)
                box.update()

            for event in events:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
                    login_user_box.active, login_pass_box.active = (
                        not login_user_box.active, not login_pass_box.active)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    ok, msg = login_user(login_user_box.text, login_pass_box.text)
                    if ok:
                        current_user = login_user_box.text.strip()
                        high_score   = get_high_score(current_user)
                        login_pass_box.text = ""
                        game_state = "char_select"
                    else:
                        set_error(msg)
                if btn_login.clicked(event):
                    ok, msg = login_user(login_user_box.text, login_pass_box.text)
                    if ok:
                        current_user = login_user_box.text.strip()
                        high_score   = get_high_score(current_user)
                        login_pass_box.text = ""
                        game_state = "char_select"
                    else:
                        set_error(msg)
                if btn_to_reg.clicked(event):
                    reg_user_box.text = reg_pass_box.text = ""
                    error_msg = success_msg = ""
                    game_state = "register"

            if msg_timer > 0:
                msg_timer -= 1

            draw_background(screen, anim_tick)
            draw_panel(screen, PANEL_X, 140, PANEL_W, 310)
            title = font_title.render("Flappy Bird", True, GOLD)
            screen.blit(title, (WIN_W // 2 - title.get_width() // 2, 60))
            label = font_med.render("Login", True, WHITE)
            screen.blit(label, (WIN_W // 2 - label.get_width() // 2, 190))
            for box in login_boxes:
                box.draw(screen)
            btn_login.draw(screen)
            btn_to_reg.draw(screen)
            if error_msg and msg_timer > 0:
                e = font_small.render(error_msg, True, RED)
                screen.blit(e, (WIN_W // 2 - e.get_width() // 2, 462))
            if success_msg and msg_timer > 0:
                s = font_small.render(success_msg, True, BTN_GREEN)
                screen.blit(s, (WIN_W // 2 - s.get_width() // 2, 462))

        # ──────────────────────── REGISTER ───────────────────────────────────
        elif game_state == "register":
            for box in reg_boxes:
                for event in events:
                    box.handle_event(event)
                box.update()

            for event in events:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
                    reg_user_box.active, reg_pass_box.active = (
                        not reg_user_box.active, not reg_pass_box.active)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    ok, msg = register_user(reg_user_box.text, reg_pass_box.text)
                    if ok:
                        set_success("Account created! You can now login.")
                        game_state = "login"
                    else:
                        set_error(msg)
                if btn_create.clicked(event):
                    ok, msg = register_user(reg_user_box.text, reg_pass_box.text)
                    if ok:
                        set_success("Account created! You can now login.")
                        game_state = "login"
                    else:
                        set_error(msg)
                if btn_back.clicked(event):
                    error_msg = success_msg = ""
                    game_state = "login"

            if msg_timer > 0:
                msg_timer -= 1

            draw_background(screen, anim_tick)
            draw_panel(screen, PANEL_X, 140, PANEL_W, 310)
            title = font_title.render("Flappy Bird", True, GOLD)
            screen.blit(title, (WIN_W // 2 - title.get_width() // 2, 60))
            label = font_med.render("Create Account", True, WHITE)
            screen.blit(label, (WIN_W // 2 - label.get_width() // 2, 190))
            for box in reg_boxes:
                box.draw(screen)
            btn_create.draw(screen)
            btn_back.draw(screen)
            if error_msg and msg_timer > 0:
                e = font_small.render(error_msg, True, RED)
                screen.blit(e, (WIN_W // 2 - e.get_width() // 2, 462))
            if success_msg and msg_timer > 0:
                s = font_small.render(success_msg, True, BTN_GREEN)
                screen.blit(s, (WIN_W // 2 - s.get_width() // 2, 462))

        # ──────────────────────── CHAR SELECT ────────────────────────────────
        elif game_state == "char_select":
            for event in events:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for i, rect in enumerate(card_rects):
                        if rect.collidepoint(event.pos):
                            selected_char = CHARACTERS[i]["id"]
                if btn_play.clicked(event):
                    reset_game(selected_char)
                    game_state = "playing"

            # Animation frame for previews (slow cycle)
            preview_frame = (anim_tick // 12) % 3

            draw_background(screen, anim_tick)

            # Title
            title = font_title.render("Choose Your Character", True, GOLD)
            # Slightly smaller to fit
            title_s = pygame.font.SysFont("Arial", 34, bold=True).render(
                "Choose Your Character", True, GOLD)
            screen.blit(title_s, (WIN_W // 2 - title_s.get_width() // 2, 90))

            sub = font_small.render(f"Welcome, {current_user}!", True, WHITE)
            screen.blit(sub, (WIN_W // 2 - sub.get_width() // 2, 128))

            # Draw 4 character cards
            for i, ch in enumerate(CHARACTERS):
                rect = card_rects[i]
                is_sel = (ch["id"] == selected_char)

                # Card background
                card_surf = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
                if is_sel:
                    card_surf.fill((40, 80, 30, 220))
                else:
                    card_surf.fill((15, 35, 75, 200))
                screen.blit(card_surf, rect.topleft)

                # Border — gold if selected, blue otherwise
                border_col  = GOLD if is_sel else (80, 130, 200)
                border_w    = 3 if is_sel else 2
                pygame.draw.rect(screen, border_col, rect, border_w, border_radius=10)

                # Preview animal (centered in top portion of card)
                preview_cx = rect.centerx
                preview_cy = rect.y + 55
                draw_character(screen, ch["id"], preview_cx, preview_cy,
                               r=24, wing_frame=preview_frame)

                # Checkmark for selected
                if is_sel:
                    ck = pygame.font.SysFont("Arial", 18, bold=True).render("✓ Selected", True, GOLD)
                    screen.blit(ck, (rect.centerx - ck.get_width() // 2, rect.y + 4))

                # Name
                name_font = pygame.font.SysFont("Arial", 18, bold=True)
                n = name_font.render(ch["name"], True, GOLD if is_sel else WHITE)
                screen.blit(n, (rect.centerx - n.get_width() // 2, rect.y + CARD_H - 48))

                # Description
                d = font_tiny.render(ch["desc"], True, (180, 220, 255))
                screen.blit(d, (rect.centerx - d.get_width() // 2, rect.y + CARD_H - 28))

            btn_play.draw(screen)

        # ──────────────────────── PLAYING ────────────────────────────────────
        elif game_state == "playing":
            for event in events:
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    bird.flap()
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    bird.flap()

            bird.update()

            pipe_timer += 1
            if pipe_timer >= 90:
                pipes.append(Pipe(WIN_W + 10))
                pipe_timer = 0

            for pipe in pipes:
                pipe.scroll(pipe_speed)
                if not pipe.passed and pipe.top_rect.right < Bird.X:
                    pipe.passed = True
                    score += 1
                    score_pop = 1.0                         # trigger score flash
                    if score % 5 == 0:
                        pipe_speed = min(pipe_speed + 0.4, 8.0)
                if pipe.collides(bird.get_rect()):
                    bird.alive = False

            pipes = [p for p in pipes if not p.off_screen()]
            score_pop = max(0.0, score_pop - 0.06)          # decay flash

            if not bird.alive:
                new_best = score > high_score
                update_high_score(current_user, score)
                high_score = get_high_score(current_user)
                game_state = "game_over"

            draw_background(screen, anim_tick)
            for pipe in pipes:
                pipe.draw(screen)
            bird.draw(screen)

            # Neon score with glow + pop animation
            num       = str(score)
            glow_col  = NEON_YELLOW if score_pop > 0.01 else NEON_CYAN
            base_surf = font_big.render(num, True, WHITE)
            glow_surf = font_big.render(num, True, glow_col)
            scale     = 1.0 + 0.6 * score_pop
            if scale > 1.001:
                nw = int(base_surf.get_width()  * scale)
                nh = int(base_surf.get_height() * scale)
                base_surf = pygame.transform.smoothscale(base_surf, (nw, nh))
                glow_surf = pygame.transform.smoothscale(glow_surf, (nw, nh))
            scx, scy = WIN_W // 2, 46
            for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3),
                           (-2, -2), (2, 2), (2, -2), (-2, 2)]:
                screen.blit(glow_surf, (scx - glow_surf.get_width() // 2 + dx,
                                        scy - glow_surf.get_height() // 2 + dy))
            screen.blit(base_surf, (scx - base_surf.get_width() // 2,
                                    scy - base_surf.get_height() // 2))

            # Show active character name in HUD
            char_name = next(c["name"] for c in CHARACTERS if c["id"] == active_char)
            user_txt = font_small.render(
                f"  {current_user} [{char_name}]  |  Best: {high_score}", True, WHITE)
            screen.blit(user_txt, (8, 8))

        # ──────────────────────── GAME OVER ──────────────────────────────────
        elif game_state == "game_over":
            for event in events:
                if btn_restart.clicked(event):
                    reset_game(active_char)
                    game_state = "playing"
                if btn_change_chr.clicked(event):
                    game_state = "char_select"
                if btn_logout.clicked(event):
                    current_user = None
                    login_user_box.text = login_pass_box.text = ""
                    error_msg = success_msg = ""
                    game_state = "login"

            draw_background(screen, anim_tick)
            for pipe in pipes:
                pipe.draw(screen)
            bird.draw(screen)

            draw_panel(screen, PANEL_X, 155, PANEL_W, 320)

            go_txt = font_big.render("Game Over", True, RED)
            screen.blit(go_txt, (WIN_W // 2 - go_txt.get_width() // 2, 168))

            if new_best:
                nb = font_med.render("★ NEW BEST! ★", True, GOLD)
                screen.blit(nb, (WIN_W // 2 - nb.get_width() // 2, 222))

            sc_txt = font_med.render(f"Score: {score}", True, WHITE)
            screen.blit(sc_txt, (WIN_W // 2 - sc_txt.get_width() // 2, 262))

            hs_txt = font_small.render(f"Personal Best: {high_score}", True, (180, 220, 255))
            screen.blit(hs_txt, (WIN_W // 2 - hs_txt.get_width() // 2, 305))

            char_name = next(c["name"] for c in CHARACTERS if c["id"] == active_char)
            un_txt = font_small.render(
                f"Player: {current_user}  |  Character: {char_name}", True, (160, 200, 240))
            screen.blit(un_txt, (WIN_W // 2 - un_txt.get_width() // 2, 335))

            # Draw small preview of used character
            draw_character(screen, active_char,
                           WIN_W // 2, 402, r=18, wing_frame=(anim_tick // 12) % 3)

            btn_restart.draw(screen)
            btn_change_chr.draw(screen)
            btn_logout.draw(screen)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
