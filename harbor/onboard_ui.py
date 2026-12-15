"""A small terminal UI toolkit for the guided setup, modelled on the `openclaw onboard` look: a vertical timeline
(┌ intro, ◇ finished step, ◆ active step, │ rail, └ end) with select / multi-select / confirm / text / password prompts, a spinner,
note boxes - and an animated ASCII banner above it that keeps moving while you decide (random scene, changes every 50 frames).

The engine redraws one region of the terminal in place, so the finished screen stays in your scrollback."""
from __future__ import annotations

import random
import shutil
import sys
import textwrap
import threading
import time

from . import VERSION
from . import ui as ui_mod
from .scenes import FRAMES_PER_SCENE, PALETTE, WORDMARK, Animator
from .ui import accent, cell_len, clip, gray, sgr, strip_ansi, teal

if ui_mod.ASCII:
    GL = dict(top="+", active="*", done="o", bar="|", end="+", on="(*)", off="( )", cb_on="[x]", cb_off="[ ]", spin="-\\|/",
              h="-", tr="+", br="+", tee="+", err="x", ok="v", dots="...", bullet="-")
else:
    GL = dict(top="┌", active="◆", done="◇", bar="│", end="└", on="●", off="○", cb_on="◼", cb_off="◻", spin="⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏",
              h="─", tr="╮", br="╯", tee="├", err="✗", ok="✓", dots="…", bullet="•")


class Cancel(Exception):
    """The user pressed Esc / Ctrl+C."""


def bold(t: str) -> str:
    return sgr(t, "1")


def red(t: str) -> str:
    return sgr(t, "38;5;167")


def green(t: str) -> str:
    return sgr(t, "38;5;114")


def paint_scene(text: str, style) -> str:
    return sgr(text, PALETTE[style]) if style else text


# ------------------------------------------------------------------------------------------------ engine
class Engine:
    def __init__(self, reader, out=None, size=None, tick: float = 0.1, rng: random.Random | None = None,
                 frames_per_scene: int = FRAMES_PER_SCENE, title: str = "Harbor CLI onboarding"):
        self.reader = reader
        self.out = out or sys.stdout
        self.size = size or (lambda: shutil.get_terminal_size((100, 30)))
        self.tick = tick
        self.anim = Animator(rng, frames_per_scene)
        self.title = title
        self.entries: list = []          # finished steps: each a list of formatted lines
        self.drawn = 0
        self.spin = 0
        self.cursor_hidden = False

    # ---- glyph helpers
    def rail(self) -> str:
        return gray(GL["bar"])

    def line(self, text: str = "") -> str:
        return self.rail() + ("  " + text if text else "")

    def done_mark(self) -> str:
        return teal(GL["done"])

    def active_mark(self) -> str:
        return accent(GL["active"])

    # ---- composing a frame
    def art_lines(self, cols: int, rows: int) -> list:
        if cols < 44 or rows < 24:
            return []
        frame = ["  " + l for l in self.anim.frame(cols - 6, paint_scene)]
        if rows >= 36:
            mark = ["  " + accent(l) for l in WORDMARK]
            return frame + mark + ["  " + gray("agentic coding assistant for any model  ·  v%s" % VERSION), ""]
        if rows >= 28:
            return frame + ["  " + accent(bold("HARBOR CLI")) + gray("  ·  v%s" % VERSION), ""]
        return frame[2:] + [""]

    def compose(self, active: list, final: list | None = None) -> list:
        size = self.size()
        cols, rows = size.columns, size.lines
        art = self.art_lines(cols, rows)
        head = [gray(GL["top"]) + "  " + bold(self.title)] if art else \
               [gray(GL["top"]) + "  " + bold(self.title) + gray("  ·  v%s" % VERSION)]
        head.append(self.rail())
        tail = list(final) if final is not None else [x for x in active] + [gray(GL["end"])]
        budget = max(6, rows - 2 - len(art) - len(head) - len(tail))
        kept, used, dropped = [], 0, 0
        for ent in reversed(self.entries):
            if used + len(ent) > budget and kept:
                dropped += 1
                continue
            kept.insert(0, ent)
            used += len(ent)
        if dropped:
            head.append(self.line(gray("%s %d earlier step%s" % (GL["dots"], dropped, "" if dropped == 1 else "s"))))
            head.append(self.rail())
        body = [l for ent in kept for l in ent]
        return art + head + body + tail

    def write(self, lines: list) -> None:
        cols = self.size().columns
        out = ""
        if not self.cursor_hidden:
            out += "\033[?25l"
            self.cursor_hidden = True
        if self.drawn > 1:
            out += "\033[%dA" % (self.drawn - 1)
        out += "\r\033[J" + "\r\n".join(clip(l, cols - 1) for l in lines)
        self.out.write(out)
        self.out.flush()
        self.drawn = len(lines)

    def draw(self, active: list) -> None:
        self.write(self.compose(active))

    # ---- lifecycle
    def close(self) -> None:
        if self.cursor_hidden:
            self.out.write("\033[?25h")
            self.cursor_hidden = False
        self.out.flush()

    def finish(self, final_lines: list) -> None:
        """Draw the closing frame (outro) and leave it in the scrollback."""
        self.write(self.compose([], final=final_lines))
        self.out.write("\r\n")
        self.close()

    # ---- steps
    def push(self, title: str, answer_lines: list) -> None:
        self.entries.append([self.done_mark() + "  " + bold(title)] + [self.line(a) for a in answer_lines] + [self.rail()])

    def note(self, title: str, lines: list) -> None:
        cols = self.size().columns
        width = max(30, min(cols - 8, 78))
        wrapped = []
        for l in lines:
            wrapped += textwrap.wrap(l, width - 4) or [""] if l.strip() else [""]
        inner = max([cell_len(l) for l in wrapped] + [cell_len(title) + 2]) + 2
        h = GL["h"]
        box = [self.done_mark() + "  " + bold(title) + " " + gray(h * max(1, inner - cell_len(title) - 1) + GL["tr"]),
               self.rail() + " " * (inner + 1) + gray(GL["bar"])]
        for l in wrapped:
            box.append(self.rail() + "  " + l + " " * max(0, inner - 2 - cell_len(l)) + " " + gray(GL["bar"]))
        box.append(self.rail() + " " * (inner + 1) + gray(GL["bar"]))
        box.append(gray(GL["tee"] + h * (inner + 1) + GL["br"]))
        box.append(self.rail())
        self.entries.append(box)

    def ask(self, w):
        """Show a widget, animate until it is answered, record the answer in the timeline and return its value."""
        if hasattr(w, "start"):
            w.start()
        while not w.done:
            self.draw(w.lines(self))
            ev = self.reader.read(poll=self.tick)
            if ev is None:
                self.anim.advance()
                self.spin += 1
                w.on_tick()
                continue
            if ev[0] == "key" and ev[1] in ("esc", "ctrl-c"):
                raise Cancel()
            w.key(ev)
        self.entries.append([self.done_mark() + "  " + bold(w.title)] + [self.line(a) for a in w.summary()] + [self.rail()])
        return w.value


# ------------------------------------------------------------------------------------------------ widgets
class Widget:
    done = False
    value = None

    def __init__(self, title: str):
        self.title = title

    def head(self, eng: Engine, hint: str = "") -> str:
        return eng.active_mark() + "  " + bold(self.title) + (("  " + gray(hint)) if hint else "")

    def on_tick(self) -> None:
        pass


class Select(Widget):
    def __init__(self, title: str, options: list, initial: int = 0, max_visible: int = 8):
        super().__init__(title)
        self.options, self.idx, self.max_visible = options, max(0, min(initial, len(options) - 1)), max_visible

    def lines(self, eng: Engine) -> list:
        n = len(self.options)
        top = 0 if n <= self.max_visible else max(0, min(self.idx - self.max_visible // 2, n - self.max_visible))
        shown = range(top, min(n, top + self.max_visible))
        out = [self.head(eng)]
        if top > 0:
            out.append(eng.line(gray(GL["dots"])))
        for i in shown:
            _v, label, hint = (list(self.options[i]) + [""])[:3]
            if i == self.idx:
                out.append(eng.line(accent(GL["on"]) + " " + bold(label) + ((" " + gray("(" + hint + ")")) if hint else "")))
            else:
                out.append(eng.line(gray(GL["off"] + " " + label) + ((" " + gray("(" + hint + ")")) if hint else "")))
        if top + self.max_visible < n:
            out.append(eng.line(gray(GL["dots"])))
        return out

    def key(self, ev) -> None:
        kind, val = ev
        n = len(self.options)
        if (kind, val) in (("key", "up"), ("key", "ctrl-p"), ("char", "k")):
            self.idx = (self.idx - 1) % n
        elif (kind, val) in (("key", "down"), ("key", "ctrl-n"), ("char", "j"), ("key", "tab")):
            self.idx = (self.idx + 1) % n
        elif (kind, val) == ("key", "home"):
            self.idx = 0
        elif (kind, val) == ("key", "end"):
            self.idx = n - 1
        elif kind == "char" and val.isdigit() and 1 <= int(val) <= min(9, n):
            self.idx = int(val) - 1
        elif (kind, val) == ("key", "enter"):
            self.done, self.value = True, self.options[self.idx][0]

    def summary(self) -> list:
        return [self.options[self.idx][1]]


class MultiSelect(Widget):
    def __init__(self, title: str, options: list, selected=(), max_visible: int = 9):
        super().__init__(title)
        self.options, self.idx, self.max_visible = options, 0, max_visible
        self.sel = {o[0] for o in options if o[0] in set(selected)}

    def lines(self, eng: Engine) -> list:
        n = len(self.options)
        top = 0 if n <= self.max_visible else max(0, min(self.idx - self.max_visible // 2, n - self.max_visible))
        out = [self.head(eng, "space = toggle, a = all, enter = confirm")]
        for i in range(top, min(n, top + self.max_visible)):
            v, label, hint = (list(self.options[i]) + [""])[:3]
            box = accent(GL["cb_on"]) if v in self.sel else gray(GL["cb_off"])
            text = bold(label) if i == self.idx else label
            out.append(eng.line(box + " " + text + ((" " + gray("(" + hint + ")")) if hint else "")))
        return out

    def key(self, ev) -> None:
        kind, val = ev
        n = len(self.options)
        if (kind, val) in (("key", "up"), ("char", "k")):
            self.idx = (self.idx - 1) % n
        elif (kind, val) in (("key", "down"), ("char", "j")):
            self.idx = (self.idx + 1) % n
        elif (kind, val) == ("char", " "):
            v = self.options[self.idx][0]
            self.sel.symmetric_difference_update({v})
        elif (kind, val) == ("char", "a"):
            allv = {o[0] for o in self.options}
            self.sel = set() if self.sel == allv else allv
        elif (kind, val) == ("key", "enter"):
            self.done, self.value = True, [o[0] for o in self.options if o[0] in self.sel]

    def summary(self) -> list:
        names = [o[1] for o in self.options if o[0] in self.sel]
        return [", ".join(names) if names else "none"]


class Confirm(Widget):
    def __init__(self, title: str, initial: bool = True, yes: str = "Yes", no: str = "No"):
        super().__init__(title)
        self.yes_label, self.no_label, self.val = yes, no, initial

    def lines(self, eng: Engine) -> list:
        on, off = accent(GL["on"]), gray(GL["off"])
        y = (on + " " + bold(self.yes_label)) if self.val else (off + " " + gray(self.yes_label))
        n = (on + " " + bold(self.no_label)) if not self.val else (off + " " + gray(self.no_label))
        return [self.head(eng, "←/→ to choose, enter to confirm"), eng.line(y + gray(" / ") + n)]

    def key(self, ev) -> None:
        kind, val = ev
        if (kind, val) in (("key", "left"), ("key", "right"), ("key", "tab"), ("char", "h"), ("char", "l")):
            self.val = not self.val
        elif (kind, val) == ("char", "y") or (kind, val) == ("char", "Y"):
            self.val = True
        elif (kind, val) == ("char", "n") or (kind, val) == ("char", "N"):
            self.val = False
        elif (kind, val) == ("key", "enter"):
            self.done, self.value = True, self.val

    def summary(self) -> list:
        return [self.yes_label if self.value else self.no_label]


class Text(Widget):
    mask = False

    def __init__(self, title: str, placeholder: str = "", initial: str = "", validate=None, hint: str = ""):
        super().__init__(title)
        self.placeholder, self.text, self.validate, self.hint, self.error = placeholder, initial, validate, hint, ""

    def lines(self, eng: Engine) -> list:
        shown = (GL["bullet"] * len(self.text)) if self.mask else self.text
        body = (shown + accent("█")) if shown else (accent("█") + gray(self.placeholder))
        out = [self.head(eng, self.hint), eng.line(body)]
        if self.error:
            out.append(eng.line(red(GL["err"] + " " + self.error)))
        return out

    def key(self, ev) -> None:
        kind, val = ev
        if kind == "char":
            self.text += val
            self.error = ""
        elif kind == "paste":
            self.text += val.replace("\n", "").replace("\r", "")
            self.error = ""
        elif (kind, val) == ("key", "backspace"):
            self.text = self.text[:-1]
        elif (kind, val) == ("key", "ctrl-u"):
            self.text = ""
        elif (kind, val) == ("key", "enter"):
            err = self.validate(self.text) if self.validate else None
            if err:
                self.error = err
            else:
                self.done, self.value = True, self.text

    def summary(self) -> list:
        return [("•" * min(len(self.value), 12) if self.mask else self.value) or gray("(empty)")]


class Password(Text):
    mask = True


class Spinner(Widget):
    """Runs func() in a thread while an animated spinner is shown. value = func's result (or the exception it raised)."""

    def __init__(self, title: str, func, render=None):
        super().__init__(title)
        self.func, self.render, self.thread, self.result = func, render, None, None
        self.frame = 0

    def start(self) -> None:
        def work():
            try:
                self.result = self.func()
            except Exception as e:  # noqa: BLE001
                self.result = e
        self.thread = threading.Thread(target=work, daemon=True)
        self.thread.start()

    def lines(self, eng: Engine) -> list:
        g = GL["spin"][eng.spin % len(GL["spin"])]
        return [accent(g) + "  " + bold(self.title) + gray(" " + GL["dots"])]

    def on_tick(self) -> None:
        if self.thread is not None and not self.thread.is_alive():
            self.done, self.value = True, self.result

    def key(self, ev) -> None:
        pass

    def summary(self) -> list:
        if self.render:
            return self.render(self.value)
        return [green(GL["ok"]) + " done"]
