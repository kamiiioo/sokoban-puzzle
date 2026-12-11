"""Pygame interface: play Sokoban yourself or watch BFS / A* solve it."""
from __future__ import annotations

import pygame

from .levels import LEVELS, LEVEL_NAMES
from .puzzle import SokobanPuzzle
from .search import ALGORITHMS

TILE = 56
PANEL_W = 340
MIN_BOARD_W, MIN_BOARD_H = 9 * TILE, 9 * TILE
WIN_MIN_H = 740
FPS = 60

# ---------------------------------------------------------------- cute pastel palette
BG = (255, 238, 245)            # candy pink background
BG_DOT = (255, 225, 238)        # polka dots
PANEL = (255, 251, 254)         # panel card
PANEL_EDGE = (245, 200, 225)
SHADOW = (235, 205, 225)
FLOOR = (216, 246, 230)         # mint checker
FLOOR_ALT = (204, 240, 222)
WALL = (200, 182, 240)          # lilac jelly blocks
WALL_LIGHT = (222, 210, 252)
WALL_DARK = (165, 145, 215)
BOX = (255, 204, 150)           # caramel box
BOX_EDGE = (232, 160, 100)
BOX_DONE = (255, 170, 205)      # happy pink box on target
BOX_DONE_EDGE = (230, 120, 170)
HEART = (255, 150, 190)
HEART_EDGE = (235, 105, 160)
FACE = (110, 70, 90)
BLUSH = (255, 160, 180)
TEXT = (105, 70, 120)           # plum
MUTED = (170, 140, 180)
GOOD = (80, 190, 140)
ROW_PLAY = (210, 245, 228)

# button colours: (normal, hover, pressed)
BTN_BLUE = ((190, 225, 255), (120, 185, 255), (95, 160, 235))
BTN_MINT = ((195, 240, 215), (110, 215, 160), (85, 190, 135))
BTN_PEACH = ((255, 220, 190), (255, 170, 115), (240, 145, 90))
BTN_PINK = ((255, 205, 225), (255, 135, 180), (235, 110, 160))

KEY_ACTIONS = {
    pygame.K_UP: "UP", pygame.K_w: "UP",
    pygame.K_DOWN: "DOWN", pygame.K_s: "DOWN",
    pygame.K_LEFT: "LEFT", pygame.K_a: "LEFT",
    pygame.K_RIGHT: "RIGHT", pygame.K_d: "RIGHT",
}


def lerp(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


class Button:
    """Rounded pastel button: colour fades to a brighter shade on hover and lifts up."""

    def __init__(self, rect, label, callback, key_hint="", colours=BTN_BLUE):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.callback = callback
        self.key_hint = key_hint
        self.colours = colours
        self.hover_t = 0.0  # 0 = normal, 1 = fully hovered (animated)

    def draw(self, surf, font, small, mouse, pressed):
        hover = self.rect.collidepoint(mouse)
        self.hover_t += ((1.0 if hover else 0.0) - self.hover_t) * 0.35
        normal, hot, down = self.colours
        colour = down if (hover and pressed) else lerp(normal, hot, self.hover_t)
        lift = 0 if (hover and pressed) else round(2 * self.hover_t)
        body = self.rect.move(0, -lift)
        pygame.draw.rect(surf, SHADOW, self.rect.move(0, 3), border_radius=14)
        pygame.draw.rect(surf, colour, body, border_radius=14)
        pygame.draw.rect(surf, lerp(colour, (255, 255, 255), 0.35),
                         (body.x + 10, body.y + 4, body.w - 20, 5), border_radius=3)  # shine
        text_col = lerp(TEXT, (255, 255, 255), self.hover_t)
        txt = font.render(self.label, True, text_col)
        surf.blit(txt, txt.get_rect(midleft=(body.x + 14, body.centery)))
        if self.key_hint:
            k = small.render(self.key_hint, True, text_col)
            pill = k.get_rect(midright=(body.right - 10, body.centery)).inflate(12, 4)
            pygame.draw.rect(surf, lerp(colour, (255, 255, 255), 0.55), pill, border_radius=8)
            surf.blit(k, k.get_rect(center=pill.center))
        return hover


class SokobanGame:
    def __init__(self, screen=None):
        pygame.init()
        pygame.display.set_caption("Sokoban — BFS & A*")
        rows = max(len(g) for g in LEVELS.values())
        cols = max(max(len(r) for r in g) for g in LEVELS.values())
        self.board_w = max(MIN_BOARD_W, cols * TILE + 40)
        self.board_h = max(MIN_BOARD_H, rows * TILE + 40)
        self.screen = screen or pygame.display.set_mode((self.board_w + PANEL_W, max(self.board_h, WIN_MIN_H)))
        cute = "comicsansms,segoeprint,segoeui,arial"
        self.font = pygame.font.SysFont(cute, 17, bold=True)
        self.small = pygame.font.SysFont("segoeui,arial", 14, bold=True)
        self.big = pygame.font.SysFont(cute, 30, bold=True)
        self.mouse_down = False
        self._hand_cursor = False
        self._bg = None
        self.clock = pygame.time.Clock()
        self.level_index = 0
        self.speed = 6  # moves per second during playback
        self.results = {}  # algorithm -> SearchResult for current level
        self.message = ""
        self._build_buttons()
        self.load_level(0)

    # ------------------------------------------------------------------ state
    def load_level(self, index):
        self.level_index = index % len(LEVEL_NAMES)
        self.start = SokobanPuzzle(LEVELS[LEVEL_NAMES[self.level_index]])
        self.results = {}
        self.reset()

    def reset(self):
        self.state = self.start
        self.history = []
        self.moves = 0
        self.pushes = 0
        self.playback = None  # list of remaining actions
        self.playback_algo = None
        self.playback_timer = 0.0
        self.playback_paused = False
        self.message = ""

    def apply(self, action):
        nxt = self.state.move(action)
        if nxt is None:
            return False
        if nxt.boxes != self.state.boxes:
            self.pushes += 1
        self.history.append(self.state)
        self.state = nxt
        self.moves += 1
        return True

    def undo(self):
        if self.history and self.playback is None:
            prev = self.history.pop()
            if prev.boxes != self.state.boxes:
                self.pushes -= 1
            self.state = prev
            self.moves -= 1

    def solve(self, algo):
        self.message = f"Solving with {algo}..."
        self.draw()
        pygame.display.flip()
        res = self.results.get(algo) or ALGORITHMS[algo](self.start)
        self.results[algo] = res
        self.reset()
        if res.solved:
            self.playback = list(res.solution)
            self.playback_algo = algo
            self.message = f"{algo}: replaying {res.cost} moves"
        else:
            self.message = f"{algo}: no solution found"

    def compare_all(self):
        for algo in ALGORITHMS:
            if algo not in self.results:
                self.message = f"Running {algo}..."
                self.draw()
                pygame.display.flip()
                self.results[algo] = ALGORITHMS[algo](self.start)
        self.message = "All algorithms done — see the table"

    # ------------------------------------------------------------------ ui
    def _build_buttons(self):
        x, w, h = self.board_w + 24, PANEL_W - 48, 34
        y = 138
        self.buttons = []
        for i, algo in enumerate(ALGORITHMS):
            self.buttons.append(Button((x, y, w, h), f"Solve with {algo}", lambda a=algo: self.solve(a), str(i + 1), BTN_BLUE))
            y += h + 7
        self.buttons.append(Button((x, y, w, h), "Compare all", self.compare_all, "C", BTN_MINT))
        y += h + 14
        half = (w - 6) // 2
        self.buttons.append(Button((x, y, half, h), "< Level", lambda: self.load_level(self.level_index - 1), "P", BTN_PEACH))
        self.buttons.append(Button((x + half + 6, y, half, h), "Level >", lambda: self.load_level(self.level_index + 1), "N", BTN_PEACH))
        y += h + 7
        self.buttons.append(Button((x, y, half, h), "Undo", self.undo, "U", BTN_PINK))
        self.buttons.append(Button((x + half + 6, y, half, h), "Reset", self.reset, "R", BTN_PINK))
        self.table_y = y + h + 16

    def handle_key(self, key):
        if key in KEY_ACTIONS and self.playback is None:
            self.apply(KEY_ACTIONS[key])
        elif key == pygame.K_u or key == pygame.K_z:
            self.undo()
        elif key == pygame.K_r:
            self.reset()
        elif key == pygame.K_n or key == pygame.K_PAGEDOWN:
            self.load_level(self.level_index + 1)
        elif key == pygame.K_p or key == pygame.K_PAGEUP:
            self.load_level(self.level_index - 1)
        elif key == pygame.K_c:
            self.compare_all()
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
            self.solve(list(ALGORITHMS)[key - pygame.K_1])
        elif key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
            self.speed = min(30, self.speed + 2)
        elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.speed = max(1, self.speed - 2)
        elif key == pygame.K_SPACE and self.playback is not None:
            self.playback_paused = not getattr(self, "playback_paused", False)

    def update(self, dt):
        if self.playback is None or getattr(self, "playback_paused", False):
            return
        self.playback_timer += dt
        step = 1.0 / self.speed
        while self.playback and self.playback_timer >= step:
            self.playback_timer -= step
            self.apply(self.playback.pop(0))
        if not self.playback:
            self.playback = None
            self.message = f"{self.playback_algo} solved it in {self.moves} moves"

    # ------------------------------------------------------------------ drawing
    def draw(self):
        self.screen.blit(self._background(), (0, 0))
        self._draw_board()
        self._draw_panel()

    def _background(self):
        """Pink polka-dot background, rendered once."""
        if self._bg is None or self._bg.get_size() != self.screen.get_size():
            self._bg = pygame.Surface(self.screen.get_size())
            self._bg.fill(BG)
            w, h = self._bg.get_size()
            for row, y in enumerate(range(10, h, 34)):
                for x in range(10 + (17 if row % 2 else 0), self.board_w, 34):
                    pygame.draw.circle(self._bg, BG_DOT, (x, y), 5)
        return self._bg

    def _board_origin(self):
        lv = self.state.level
        ox = (self.board_w - lv.width * TILE) // 2
        oy = (self.screen.get_height() - lv.height * TILE) // 2
        return ox, oy

    def _draw_board(self):
        lv = self.state.level
        ox, oy = self._board_origin()
        inside = self._inside_cells()
        cell = lambda r, c: pygame.Rect(ox + c * TILE, oy + r * TILE, TILE, TILE)
        # floor first, then walls on top so their rounded corners sit on the floor
        for (r, c) in inside:
            pygame.draw.rect(self.screen, FLOOR if (r + c) % 2 else FLOOR_ALT, cell(r, c))
        for (r, c) in lv.walls:
            draw_wall(self.screen, cell(r, c))
        for (r, c) in lv.targets:
            draw_target(self.screen, cell(r, c))
        for (r, c) in self.state.boxes:
            draw_box(self.screen, cell(r, c), (r, c) in lv.targets)
        draw_player(self.screen, cell(*self.state.player))
        if self.state.isGoal():
            msg = self.big.render("Yay! Solved!", True, (255, 255, 255))
            pill = msg.get_rect(center=(self.board_w // 2, max(34, oy - 30))).inflate(40, 12)
            pygame.draw.rect(self.screen, SHADOW, pill.move(0, 4), border_radius=24)
            pygame.draw.rect(self.screen, BTN_PINK[1], pill, border_radius=24)
            self.screen.blit(msg, msg.get_rect(center=pill.center))
            for dx in (-pill.w // 2 - 18, pill.w // 2 + 18):
                draw_heart(self.screen, HEART, (pill.centerx + dx, pill.centery), 22)

    def _inside_cells(self):
        """Floor cells inside the walls (so outside spaces are not painted)."""
        if getattr(self, "_inside_for", None) is self.start.level:
            return self._inside
        lv = self.start.level
        seen, stack = {self.start.player}, [self.start.player]
        while stack:
            r, c = stack.pop()
            for n in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if n not in lv.walls and n not in seen:
                    seen.add(n)
                    stack.append(n)
        self._inside_for, self._inside = lv, seen
        return seen

    def _draw_panel(self):
        h = self.screen.get_height()
        card = pygame.Rect(self.board_w + 8, 8, PANEL_W - 16, h - 16)
        pygame.draw.rect(self.screen, SHADOW, card.move(0, 4), border_radius=24)
        pygame.draw.rect(self.screen, PANEL, card, border_radius=24)
        pygame.draw.rect(self.screen, PANEL_EDGE, card, 2, border_radius=24)
        x = card.x + 16

        title = self.big.render(LEVEL_NAMES[self.level_index], True, TEXT)
        self.screen.blit(title, (x, 16))
        draw_heart(self.screen, HEART, (x + title.get_width() + 20, 16 + title.get_height() // 2), 20)

        # stat chips
        chips = [
            (f"Moves {self.moves}", BTN_BLUE[0]),
            (f"Pushes {self.pushes}", BTN_PEACH[0]),
            (f"Boxes {len(self.state.boxes) - self.state.boxes_left()}/{len(self.state.boxes)}", BTN_MINT[0]),
        ]
        cx = x
        for text, colour in chips:
            t = self.small.render(text, True, TEXT)
            r = pygame.Rect(cx, 64, t.get_width() + 18, 26)
            pygame.draw.rect(self.screen, colour, r, border_radius=13)
            self.screen.blit(t, t.get_rect(center=r.center))
            cx = r.right + 8
        speed = self.small.render(f"Replay speed: {self.speed} moves/s   (+ / -)", True, MUTED)
        self.screen.blit(speed, (x, 100))

        mouse = pygame.mouse.get_pos()
        hovering = False
        for b in self.buttons:
            hovering |= b.draw(self.screen, self.font, self.small, mouse, self.mouse_down)
        self._set_hand_cursor(hovering)

        # results table card: cost = moves of the solution, steps = nodes expanded
        y = self.table_y
        table = pygame.Rect(x - 4, y, card.w - 24, 30 + 22 + 22 * len(ALGORITHMS) + 24)
        pygame.draw.rect(self.screen, (255, 244, 250), table, border_radius=16)
        self.screen.blit(self.font.render("Results for this level", True, TEXT), (x + 6, y + 5))
        y += 32
        cols = [("Algo", 0), ("Cost", 78), ("Steps", 130), ("Gen.", 190), ("ms", 246)]
        for label, dx in cols:
            self.screen.blit(self.small.render(label, True, HEART_EDGE), (x + 6 + dx, y))
        y += 22
        for algo in ALGORITHMS:
            r = self.results.get(algo)
            vals = [algo, "-", "-", "-", "-"]
            if r:
                vals = [algo, str(r.cost) if r.solved else "none", str(r.expanded), str(r.generated), f"{r.seconds * 1000:.0f}"]
            if algo == self.playback_algo:
                pygame.draw.rect(self.screen, ROW_PLAY, (x, y - 2, table.w - 8, 21), border_radius=8)
            for (label, dx), v in zip(cols, vals):
                self.screen.blit(self.small.render(v, True, TEXT), (x + 6 + dx, y))
            y += 22
        self.screen.blit(self.small.render("Cost = moves    Steps = nodes expanded", True, MUTED), (x + 6, y + 2))

        if self.message:  # placed under the table so it never overlaps it (TRAP-002)
            m = self.small.render(self.message, True, (255, 255, 255))
            pill = pygame.Rect(x - 4, table.bottom + 10, m.get_width() + 24, 28)
            pygame.draw.rect(self.screen, BTN_BLUE[1], pill, border_radius=14)
            self.screen.blit(m, m.get_rect(center=pill.center))

        y = h - 82
        help_lines = [
            "Arrows / WASD move    U undo    R reset",
            "1-4 solve    C compare    N / P level",
            "Space pause replay    Esc quit",
        ]
        for i, line in enumerate(help_lines):
            self.screen.blit(self.small.render(line, True, MUTED), (x, y + i * 19))

    def _set_hand_cursor(self, on):
        if on != self._hand_cursor:
            self._hand_cursor = on
            try:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if on else pygame.SYSTEM_CURSOR_ARROW)
            except pygame.error:
                pass  # headless / no cursor support

    # ------------------------------------------------------------------ loop
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    else:
                        self.handle_key(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.mouse_down = True
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.mouse_down = False
                    for b in self.buttons:  # click fires on release, like real buttons
                        if b.rect.collidepoint(event.pos):
                            b.callback()
                            break
            self.update(dt)
            self.draw()
            pygame.display.flip()
        pygame.quit()


# ---------------------------------------------------------------------- tile art
def draw_heart(surf, colour, center, size, edge=None):
    cx, cy = center
    r = size / 4
    pygame.draw.circle(surf, colour, (cx - r, cy - r * 0.5), r)
    pygame.draw.circle(surf, colour, (cx + r, cy - r * 0.5), r)
    pygame.draw.polygon(surf, colour, [(cx - 2 * r + 0.5, cy - r * 0.2), (cx + 2 * r - 0.5, cy - r * 0.2), (cx, cy + 1.7 * r)])
    if edge:
        pygame.draw.circle(surf, edge, (cx - r, cy - r * 0.5), r, 2, draw_top_left=True, draw_top_right=True)
        pygame.draw.circle(surf, edge, (cx + r, cy - r * 0.5), r, 2, draw_top_left=True, draw_top_right=True)


def draw_wall(surf, rect):
    """Lilac jelly block."""
    block = rect.inflate(-2, -2)
    pygame.draw.rect(surf, WALL_DARK, block, border_radius=12)
    pygame.draw.rect(surf, WALL, block.inflate(0, -4).move(0, -2), border_radius=12)
    pygame.draw.rect(surf, WALL_LIGHT, (block.x + 9, block.y + 6, block.w - 22, 6), border_radius=3)
    pygame.draw.circle(surf, WALL_LIGHT, (block.right - 10, block.y + 9), 3)


def draw_target(surf, rect):
    """Soft pink heart spot with a dotted ring."""
    c = rect.center
    for i in range(12):
        v = pygame.math.Vector2(0, 19).rotate(i * 30)
        pygame.draw.circle(surf, HEART, (c[0] + v.x, c[1] + v.y), 2)
    draw_heart(surf, HEART, (c[0], c[1] + 1), 22)


def draw_box(surf, rect, on_target):
    """Caramel box with a little face; turns pink and happy on a target."""
    body, edge = (BOX_DONE, BOX_DONE_EDGE) if on_target else (BOX, BOX_EDGE)
    b = rect.inflate(-8, -8)
    pygame.draw.rect(surf, edge, b.move(0, 3), border_radius=12)
    pygame.draw.rect(surf, body, b, border_radius=12)
    pygame.draw.rect(surf, edge, b, 2, border_radius=12)
    pygame.draw.rect(surf, lerp(body, (255, 255, 255), 0.45), (b.x + 7, b.y + 5, b.w - 20, 5), border_radius=3)
    cx, cy = b.centerx, b.centery + 3
    if on_target:  # happy closed eyes ^ ^
        for ex in (cx - 8, cx + 8):
            pygame.draw.arc(surf, FACE, (ex - 5, cy - 8, 10, 10), 0.3, 2.85, 2)
    else:
        for ex in (cx - 8, cx + 8):
            pygame.draw.circle(surf, FACE, (ex, cy - 3), 3)
            pygame.draw.circle(surf, (255, 255, 255), (ex + 1, cy - 4), 1)
    pygame.draw.arc(surf, FACE, (cx - 5, cy - 1, 10, 8), 3.5, 5.9, 2)  # smile
    pygame.draw.ellipse(surf, BLUSH, (cx - 17, cy + 1, 7, 4))
    pygame.draw.ellipse(surf, BLUSH, (cx + 10, cy + 1, 7, 4))


def draw_player(surf, rect):
    """Round kitty."""
    s = rect.w / 56
    cx, cy = rect.centerx, rect.centery + 3 * s
    fur, fur_dark = (255, 236, 170), (230, 190, 110)
    # ears
    for side in (-1, 1):
        ear = [(cx + side * 17 * s, cy - 8 * s), (cx + side * 15 * s, cy - 24 * s), (cx + side * 4 * s, cy - 15 * s)]
        pygame.draw.polygon(surf, fur_dark, ear)
        inner = [(cx + side * 14 * s, cy - 10 * s), (cx + side * 14 * s, cy - 19 * s), (cx + side * 8 * s, cy - 14 * s)]
        pygame.draw.polygon(surf, BLUSH, inner)
    # feet + body
    pygame.draw.ellipse(surf, fur_dark, (cx - 14 * s, cy + 13 * s, 11 * s, 7 * s))
    pygame.draw.ellipse(surf, fur_dark, (cx + 3 * s, cy + 13 * s, 11 * s, 7 * s))
    body = pygame.Rect(0, 0, 38 * s, 34 * s)
    body.center = (cx, cy)
    pygame.draw.ellipse(surf, fur_dark, body.move(0, 2))
    pygame.draw.ellipse(surf, fur, body)
    # eyes with sparkle
    for ex in (cx - 7 * s, cx + 7 * s):
        pygame.draw.circle(surf, FACE, (ex, cy - 2 * s), 4 * s)
        pygame.draw.circle(surf, (255, 255, 255), (ex + 1.5 * s, cy - 3.5 * s), 1.5 * s)
    # cheeks + "w" mouth
    pygame.draw.ellipse(surf, BLUSH, (cx - 16 * s, cy + 3 * s, 7 * s, 4 * s))
    pygame.draw.ellipse(surf, BLUSH, (cx + 9 * s, cy + 3 * s, 7 * s, 4 * s))
    pygame.draw.arc(surf, FACE, (cx - 5 * s, cy + 1 * s, 5 * s, 5 * s), 3.3, 6.1, 2)
    pygame.draw.arc(surf, FACE, (cx, cy + 1 * s, 5 * s, 5 * s), 3.3, 6.1, 2)
