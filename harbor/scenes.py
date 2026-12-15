"""ASCII animation scenes for the onboarding screen. Each scene draws one frame from the frame number `t` on a small canvas.

The animator starts with a random scene every time and switches to another random one every FRAMES_PER_SCENE frames
(about 5 seconds at 10 frames per second)."""
from __future__ import annotations

import math
import random

FRAMES_PER_SCENE = 50
HEIGHT = 9

WORDMARK = [
    r" _   _    _    ____  ____   ___  ____     ____ _     ___ ",
    r"| | | |  / \  |  _ \| __ ) / _ \|  _ \   / ___| |   |_ _|",
    r"| |_| | / _ \ | |_) |  _ \| | | | |_) | | |   | |    | | ",
    r"|  _  |/ ___ \|  _ <| |_) | |_| |  _ <  | |___| |___ | | ",
    r"|_| |_/_/   \_\_| \_\____/ \___/|_| \_\  \____|_____|___|",
]

# style name -> SGR code (orange theme with teal water)
PALETTE = {"sea": "38;5;73", "deep": "38;5;30", "ship": "38;5;173", "sail": "38;5;255", "sun": "38;5;220", "bird": "38;5;250",
           "moon": "38;5;253", "star": "38;5;229", "light": "38;5;226", "whale": "38;5;110", "bubble": "38;5;117",
           "stone": "38;5;245", "smoke": "38;5;240", "wood": "38;5;137", "metal": "38;5;250"}


class Canvas:
    def __init__(self, w: int, h: int = HEIGHT):
        self.w, self.h = w, h
        self.cells = [[(" ", None)] * w for _ in range(h)]

    def put(self, x: int, y: int, text: str, style=None) -> None:
        if not 0 <= y < self.h:
            return
        for i, ch in enumerate(text):
            xx = x + i
            if ch != " " and 0 <= xx < self.w:
                self.cells[y][xx] = (ch, style)

    def sprite(self, x: int, y: int, rows, style=None) -> None:
        for j, row in enumerate(rows):
            self.put(x, y + j, row, style)

    def plain(self) -> list:
        return ["".join(c for c, _ in row) for row in self.cells]

    def lines(self, paint) -> list:
        out = []
        for row in self.cells:
            parts, cur, buf = [], object(), ""
            for ch, st in row:
                if st != cur and buf:
                    parts.append(paint(buf, cur))
                    buf = ""
                cur = st
                buf += ch
            parts.append(paint(buf, cur))
            out.append("".join(parts))
        return out


def waves(c: Canvas, t: int, rows: int = 3) -> None:
    for r in range(rows):
        y = c.h - rows + r
        for x in range(c.w):
            v = math.sin(x * 0.33 + t * 0.35 * (1 + 0.25 * r) + r * 1.9)
            ch = "~" if v > 0.3 else "-" if v > -0.35 else "_"
            c.cells[y][x] = (ch, "sea" if r == 0 else "deep")


def sun(c: Canvas, t: int, x: int, y: int = 0) -> None:
    ray = ("\\ | /", "- \\|/ -") if (t // 5) % 2 else ("- | -", "\\ | /")
    c.put(x + 1, y, ray[0], "sun")
    c.put(x, y + 1, "-- O --", "sun")
    c.put(x + 1, y + 2, "/ | \\" if (t // 5) % 2 else "- | -", "sun")


def cloud(c: Canvas, t: int, speed: int, y: int, phase: int) -> None:
    x = c.w - ((t // speed + phase) % (c.w + 12))
    c.put(x, y, " .--. ", "bird")
    c.put(x, y + 1, "(____)", "bird")


SHIP = [("      |\\    ", "sail"), ("      | \\   ", "sail"), ("     /|__\\  ", "sail"), ("    / |   \\ ", "sail"),
        ("  __/__|____\\_", "ship"), ("  \\__________/", "ship")]


def scene_ship(t: int, w: int) -> Canvas:
    c = Canvas(w)
    waves(c, t)
    sun(c, t, max(2, w - 16), 0)
    cloud(c, t, 3, 1, 4)
    x = (t * 3 // 4) % (w + 16) - 14
    bob = 1 if (t // 7) % 2 else 0
    for j, (row, st) in enumerate(SHIP):
        c.put(x, 1 + bob + j, row, st)
    for k in range(3):                                           # gulls
        gx = (w - 4 - (t // 2 + k * 9)) % (w + 6) - 3
        c.put(gx, 1 + (k % 2), "v" if (t // 2 + k) % 2 else "^", "bird")
    return c


def scene_lighthouse(t: int, w: int) -> Canvas:
    c = Canvas(w)
    waves(c, t)
    for i, (sx, sy) in enumerate(((w - 6, 0), (w - 20, 2), (w - 31, 1), (6, 0), (w // 2, 1))):
        if (t // 4 + i) % 3:
            c.put(sx, sy, "*" if (t // 8 + i) % 2 else "+", "star")
    tower = ["  _  ", " /_\\ ", " | | ", "/   \\", "|___|", "| | |", "| | |", "/_____\\"]
    c.sprite(2, 0, tower, "stone")
    c.put(4, 0, "o", "light" if (t // 3) % 2 else "sun")
    phase = (t // 8) % 4                                          # beam sweeps left / off / right / off
    if phase == 1:
        c.put(8, 1, "-" * (w - 14), "light")
        c.put(8, 0, "." * (w // 3), "light")
    elif phase == 3:
        c.put(8, 1, "=" * (w // 2), "light")
        c.put(8, 2, "'" * (w // 4), "light")
    bx = w // 2 + int(8 * math.sin(t / 14.0))
    bob = 1 if (t // 6) % 2 else 0
    c.sprite(bx, 4 + bob, ["   |>", "___|___", "\\_____/"], "ship")
    return c


def scene_whale(t: int, w: int) -> Canvas:
    c = Canvas(w)
    c.put(w - 12, 1, "_.-.", "moon")
    c.put(w - 12, 2, "(   ", "moon")
    c.put(w - 12, 3, " '-'", "moon")
    period = 46
    p = (t % period) / period                                      # 0..1 across the arc
    x = int(-12 + p * (w + 12))
    y = int(6 - 5.2 * math.sin(math.pi * p) ** 1.2)
    whale = ["   .---.___", " /  o     '-.____", "(__________(__>"]
    c.sprite(x, y, whale, "whale")
    if 0.25 < p < 0.75:
        for k in range(3):
            c.put(x + 3 + k % 2, y - 1 - k, ":" if k else "'", "bubble")
    if p > 0.8 or p < 0.1:
        for k in range(4):
            c.put(x + 12 + (t + k * 3) % 5, 6 - (t // 2 + k * 2) % 4, "o", "bubble")
    waves(c, t)
    return c


def scene_anchor(t: int, w: int) -> Canvas:
    c = Canvas(w)
    ax = w // 2 - 3
    cycle = 40
    q = t % cycle
    depth = (q / 20.0) if q < 20 else (2 - q / 20.0)               # down, then back up
    top = 0 + int(depth * 3)
    for y in range(0, top):
        c.put(ax + 3, y, "|" if y % 2 else "o", "metal")
    c.sprite(ax, top, ["   O   ", " --+-- ", "   |   ", " \\_|_/ "], "metal")
    for k in range(5):                                             # bubbles rise
        c.put(ax + 9 + (k * 5) % 11, c.h - 3 - (t // 2 + k * 2) % 6, "o" if k % 2 else ".", "bubble")
    c.put(2, 1, "~ harbor ~", "stone")
    waves(c, t)
    return c


def scene_harbor(t: int, w: int) -> Canvas:
    c = Canvas(w)
    heights = [2, 3, 3, 4, 2, 3, 4, 3, 2, 4, 3, 2]
    x = 1
    for i, hgt in enumerate(heights):
        bw = 4 + (i % 3)
        if x + bw >= w:
            break
        for j in range(hgt):
            c.put(x, 4 - j, "|" + ("#" if (i + j) % 2 and 0 < j < hgt - 1 else " ") * (bw - 2) + "|", "stone")
        c.put(x, 4 - hgt, "_" * bw, "stone")
        x += bw + 1
    waves(c, t, 2)
    smoke = (t // 3) % 3
    c.put(9, 1 - smoke if 1 - smoke >= 0 else 0, "~", "smoke")
    b1 = (t // 2) % (w + 10) - 8
    b2 = w - ((t // 3) % (w + 10))
    c.sprite(b1, 5, ["  _|_", "\\___/"], "ship")
    c.sprite(b2, 6, ["_|_  ", "\\___/"], "wood")
    return c


SCENES = [("ship", scene_ship), ("lighthouse", scene_lighthouse), ("whale", scene_whale), ("anchor", scene_anchor), ("harbor", scene_harbor)]


class Animator:
    """Picks a random scene, advances it frame by frame, and moves on to another random scene every `frames_per_scene` frames."""

    def __init__(self, rng: random.Random | None = None, frames_per_scene: int = FRAMES_PER_SCENE, scenes=None):
        self.rng = rng or random.Random()
        self.n = frames_per_scene
        self.scenes = list(scenes or SCENES)
        self.index = self.rng.randrange(len(self.scenes))
        self.t = 0
        self.total = 0

    @property
    def name(self) -> str:
        return self.scenes[self.index][0]

    def advance(self) -> None:
        self.t += 1
        self.total += 1
        if self.t >= self.n:
            others = [i for i in range(len(self.scenes)) if i != self.index]
            self.index, self.t = self.rng.choice(others), 0

    def frame(self, width: int, paint=None, height: int = HEIGHT) -> list:
        w = max(20, min(width, 64))
        c = self.scenes[self.index][1](self.t, w)
        if paint is None:
            return c.plain()
        return c.lines(paint)
