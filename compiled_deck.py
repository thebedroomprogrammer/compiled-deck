#!/usr/bin/env python3
"""Compiled '26 on a Stream Deck XL.

A 13-second animated intro plays across all 32 keys (your year as a calendar,
the commit count, your coding clock, the 4:58 AM sunrise), then the deck settles
on a resting panel with a pulsing OPEN key. Press OPEN and your GitHub
year-in-review opens in Chrome.

Keys while it runs:
  any key during the intro   skip to the resting panel
  OPEN (bottom right)        ripple, then open the story in Chrome
  your avatar                replay the intro
  anything else              a little pop

  ./run.sh                     drive the deck (pauses the Elgato app while it runs)
  ./run.sh --fullscreen        also put Chrome into full screen after it opens
  ./run.sh --preview out.gif   render the whole thing to a GIF, no deck needed
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import queue
import random
import subprocess
import sys
import threading
import time
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "compiled_data.json").read_text())

# Stream Deck XL: 8 x 4 keys of 96 px. GAP is a virtual bezel: big type and
# pictures are drawn on one canvas with these gaps, so they line up across keys.
COLS, ROWS, KEY, GAP = 8, 4, 96, 30
W = COLS * KEY + (COLS - 1) * GAP
H = ROWS * KEY + (ROWS - 1) * GAP
FPS = 24
INTRO = 13.1
OPEN_KEY = 3 * COLS + 7
AVATAR_KEYS = {1 * COLS + 0, 1 * COLS + 1, 2 * COLS + 0, 2 * COLS + 1}

TOM, TOM_INK = (255, 82, 51), (28, 9, 4)
COB, WHITE = (43, 68, 255), (255, 255, 255)
BUT, BUT_INK = (255, 217, 59), (27, 21, 0)
MOSS, MINT = (12, 74, 48), (234, 255, 217)
CELLS = [(24, 92, 62), (47, 138, 92), (85, 184, 118), (147, 224, 140), (216, 255, 176)]
PINK, PINK_INK = (255, 166, 208), (42, 5, 24)
NIGHT, NPINK = (20, 18, 22), (255, 143, 196)
DAWN, DAWN_INK = (255, 159, 90), (42, 16, 0)
TS_BLUE = (49, 120, 198)
SUN = [(255, 243, 176), (255, 225, 77), (255, 197, 61), (255, 154, 60), (255, 122, 51), (240, 68, 35), (217, 58, 30)]

FONT_BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


@lru_cache(maxsize=None)
def font(size: int, black: bool = True) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_BLACK if black else FONT_BOLD, size)
    except OSError:
        return ImageFont.load_default(size)


@lru_cache(maxsize=None)
def fit(s: str, maxw: float, maxh: float, black: bool = True) -> int:
    lo, hi = 6, 420
    while lo < hi:
        mid = (lo + hi + 1) // 2
        l, t, r, b = font(mid, black).getbbox(s)
        if r - l <= maxw and b - t <= maxh:
            lo = mid
        else:
            hi = mid - 1
    return lo


# ---------- geometry and easing ----------
def kx(c): return c * (KEY + GAP)
def ky(r): return r * (KEY + GAP)
def kbox(r, c): return (kx(c), ky(r), kx(c) + KEY, ky(r) + KEY)
def span(r0, c0, r1, c1): return (kx(c0), ky(r0), kx(c1) + KEY, ky(r1) + KEY)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, start, dur): return clamp((t - start) / dur)
def out_cubic(p): return 1 - (1 - p) ** 3
def out_back(p, s=1.8):
    if p <= 0: return 0.0
    q = p - 1
    return 1 + (s + 1) * q ** 3 + s * q ** 2
def mix(a, b, p): return tuple(int(a[i] + (b[i] - a[i]) * clamp(p)) for i in range(3))


def text(d, box, s, size, fill, black=True, dy=0):
    """Draw s centred in box."""
    f = font(size, black)
    l, t, r, b = d.textbbox((0, 0), s, font=f)
    x = (box[0] + box[2] - (r - l)) / 2 - l
    y = (box[1] + box[3] - (b - t)) / 2 - t + dy
    d.text((x, y), s, font=f, fill=fill)


def key_text(d, r, c, big, small, ink, p=1.0, bg=None):
    """A key with a big line and a small label under it; p fades the ink in."""
    x0, y0, x1, y1 = kbox(r, c)
    col = mix(bg, ink, p) if bg else ink
    bs = fit(big, KEY * .8, KEY * .36)
    if small:
        text(d, (x0, y0 + 8, x1, y0 + 62), big, bs, col)
        text(d, (x0, y0 + 64, x1, y1 - 10), small, min(15, fit(small, KEY * .86, 16, False)), col, black=False)
    else:
        text(d, (x0, y0, x1, y1), big, bs, col)


def big_key(d, r, c, ch, ink, a=1.0, bg=None, dy=0, ref="8"):
    """One huge character filling a key."""
    text(d, kbox(r, c), ch, fit(ref, KEY * .74, KEY * .74), mix(bg, ink, a) if bg else ink, dy=dy)


def wipe(d, lt, color, delay, dur=.32):
    """Fill each key with color, top to bottom, each key starting at delay(r, c)."""
    for r in range(ROWS):
        for c in range(COLS):
            p = out_cubic(prog(lt, delay(r, c), dur))
            if p <= 0:
                continue
            x0, y0, x1, y1 = kbox(r, c)
            d.rectangle((x0, y0, x1, y0 + KEY * p if p < 1 else y1), fill=color)


# ---------- data ----------
DAILY = DATA["daily"]
RND = random.Random(7)
JIT = [RND.random() for _ in range(ROWS * COLS)]


def chunk_levels(n):
    L = len(DAILY)
    sums = [sum(DAILY[i * L // n:(i + 1) * L // n]) for i in range(n)]
    q = sorted(sums)
    cuts = [q[n // 4], q[n // 2], q[3 * n // 4]]
    return [0 if s == 0 else 1 + sum(s > k for k in cuts) for s in sums]


LEVELS = chunk_levels(ROWS * COLS)
H24 = DATA["hours"]
BUCKETS = [sum(H24[h % 24] for h in range(s, s + 3)) for s in range(6, 30, 3)]  # 6 AM to 6 AM
BUCKET_LABELS = ["6A", "9A", "12P", "3P", "6P", "9P", "12A", "3A"]


def day_level(v):
    return 0 if v == 0 else 1 if v < 5 else 2 if v < 10 else 3 if v < 20 else 4


def build_strip():
    """The year as a 7-row contribution strip, for the scrolling ticker."""
    off = 3  # 1 January 2026 is a Thursday (Monday = 0)
    weeks = (len(DAILY) + off) // 7 + 1
    pitch = 12
    img = Image.new("RGB", (weeks * pitch, 7 * pitch), MOSS)
    d = ImageDraw.Draw(img)
    for i, v in enumerate(DAILY):
        w, wd = divmod(i + off, 7)
        x, y = w * pitch, wd * pitch
        d.rounded_rectangle((x + 1, y + 1, x + pitch - 2, y + pitch - 2), radius=2, fill=CELLS[day_level(v)])
    return img


STRIP = build_strip()
MASS_G = 8  # tiny squares per key side on the commits card


def build_mass_months():
    """Month of each tiny square, walking through the year's commits in order."""
    months = []
    d0 = datetime.date(DATA["year"], 1, 1)
    for i, v in enumerate(DAILY):
        months += [(d0 + datetime.timedelta(days=i)).month] * v
    total = 2 * COLS * MASS_G * MASS_G
    return [months[min(len(months) - 1, j * len(months) // total)] for j in range(total)]


MASS_MONTH = build_mass_months()
AVATAR_SIZE = 2 * KEY + GAP
try:
    AVATAR = Image.open(HERE / "avatar.jpg").convert("RGB").resize((AVATAR_SIZE, AVATAR_SIZE), Image.LANCZOS)
except OSError:
    AVATAR = Image.new("RGB", (AVATAR_SIZE, AVATAR_SIZE), PINK)


# ---------- intro scenes (lt = seconds since the scene started) ----------
def s_calendar(d, img, lt):
    d.rectangle((0, 0, W, H), fill=MOSS)
    cx, cy = (COLS - 1) / 2, (ROWS - 1) / 2
    sweep = (lt - 1.45) / .9 * (COLS + 3) - 1.5
    for r in range(ROWS):
        for c in range(COLS):
            i = r * COLS + c
            p = out_back(prog(lt, math.hypot(c - cx, (r - cy) * 1.5) * .12 + JIT[i] * .12, .5))
            if p <= 0:
                continue
            col = mix(CELLS[LEVELS[i]], MINT, .75 * clamp(1 - abs(c - sweep) / 1.3))
            s = KEY * .84 * p
            x, y = kx(c) + KEY / 2, ky(r) + KEY / 2
            d.rounded_rectangle((x - s / 2, y - s / 2, x + s / 2, y + s / 2), radius=max(1, int(s * .16)), fill=col)


def s_commits(d, img, lt):
    wipe(d, lt, BUT, lambda r, c: c * .05 + r * .02)
    n = DATA["commits"]
    p = out_cubic(prog(lt, .75, 2.1))
    # the count rolls like an odometer, one digit per key, then each digit lands with a hop
    if lt > .7:
        a = out_cubic(prog(lt, .7, .35))
        for i, ch in enumerate(f"{round(n * p):04d}"[-4:]):
            hop = prog(lt, 2.85 + i * .07, .3)
            big_key(d, 1, 2 + i, ch, BUT_INK, a, BUT, dy=(1 - a) * 60 - 12 * math.sin(math.pi * hop))
        x0, y0, x1, y1 = kbox(1, 2)
        d.rounded_rectangle((x1 - 13, y1 - 26, x1 - 4, y1 - 9), radius=3, fill=mix(BUT, BUT_INK, a))
        key_text(d, 1, 6, "COMMITS", None, BUT_INK, a, BUT)
    # rows 2 and 3: one tiny square per ~3 commits, filling column by column through the year
    if lt > .5:
        g, per = KEY // MASS_G, MASS_G * MASS_G
        lit = int(len(MASS_MONTH) * p) if lt > .75 else 0
        for j, m in enumerate(MASS_MONTH):
            col, jj = divmod(j, 2 * per)
            r = 3 if jj < per else 2
            ri, ci = divmod(jj % per, MASS_G)
            x, y = kx(col) + ci * g + 1, ky(r) + (MASS_G - 1 - ri) * g + 1
            fill = (BUT_INK if m % 2 else (156, 116, 0)) if j < lit else mix(BUT, BUT_INK, .08)
            d.rounded_rectangle((x, y, x + g - 3, y + g - 3), radius=2, fill=fill)
    a = prog(lt, 1.2, .4)
    if a > 0:
        key_text(d, 0, 0, "YOU", None, BUT_INK, a, BUT)
        key_text(d, 0, 1, "PUSHED", None, BUT_INK, a, BUT)
    a = prog(lt, 2.6, .4)
    if a > 0:
        up = round((n / DATA["commits_prev"] - 1) * 100)
        key_text(d, 0, 6, f"+{up}%", None, BUT_INK, a, BUT)
        key_text(d, 0, 7, "VS", f"{DATA['year'] - 1}", BUT_INK, a, BUT)


def s_clock(d, img, lt):
    wipe(d, lt, NIGHT, lambda r, c: r * .07 + c * .02)
    a = prog(lt, .55, .4)
    if a > 0:
        for i, ch in enumerate(f"{DATA['after8']}%"):
            big_key(d, 0, i, ch, NPINK, a, NIGHT, ref="%" if ch == "%" else "8")
        key_text(d, 0, 3, "AFTER", "8 PM", WHITE, a, NIGHT)
    top, bottom = ky(1) + 6, ky(3) + KEY - 26
    mx = max(BUCKETS)
    for c, v in enumerate(BUCKETS):
        g = out_cubic(prog(lt, .7 + c * .08, .8))
        if g <= 0:
            continue
        col = NPINK if c >= 5 else mix(NIGHT, NPINK, .55) if c == 4 else mix(NIGHT, WHITE, .5)
        h = (bottom - top) * v / mx * g
        x = kx(c) + KEY / 2
        d.rounded_rectangle((x - KEY * .3, bottom - max(h, 6), x + KEY * .3, bottom), radius=6, fill=col)
        text(d, (kx(c), bottom + 2, kx(c) + KEY, ky(3) + KEY - 2), BUCKET_LABELS[c], 15, mix(NIGHT, WHITE, .75 * g), black=False)


def s_sunrise(d, img, lt):
    wipe(d, lt, DAWN, lambda r, c: (r + c) * .035)
    # pixel sun rising behind the bottom two rows
    area = span(2, 0, 3, 7)
    u, rad = 26, 9.4
    rise = (1 - out_cubic(prog(lt, .5, 2.2))) * (area[3] - area[1] + 40)
    cxu = (area[2] - area[0]) / u / 2
    for yy in range(int(rad) + 1):
        for xx in range(int(cxu * 2) + 1):
            if (xx + .5 - cxu) ** 2 + (yy + .5 - rad) ** 2 <= rad ** 2:
                x = area[0] + xx * u
                y = area[3] - (rad - yy) * u + rise
                if y > area[3] or y + u < area[1]:
                    continue
                d.rounded_rectangle((x + 2, y + 2, x + u - 3, y + u - 3), radius=4, fill=SUN[min(6, int(yy / rad * 7))])
    a = out_cubic(prog(lt, .5, .5))
    if a > 0:
        key_text(d, 0, 0, "LATEST", None, DAWN_INK, a, DAWN)
        key_text(d, 0, 1, "NIGHT", None, DAWN_INK, a, DAWN)
        key_text(d, 0, 7, DATA.get("late_day", ""), DATA.get("late_month", ""), DAWN_INK, a, DAWN)
        for i, ch in enumerate(DATA["late"]):
            if ch == ":" and lt > 1.2 and int(lt * 2.2) % 2:
                continue  # blinking colon
            big_key(d, 1, 1 + i, ch, DAWN_INK, a, DAWN, dy=(1 - a) * 50)
        key_text(d, 1, 1 + len(DATA["late"]), "AM", None, DAWN_INK, a, DAWN)


def s_out(d, img, lt):
    wipe(d, lt, TOM, lambda r, c: math.hypot(r - 3, c - 7) * .07, .3)


SCENES = [(0.0, s_calendar), (2.6, s_commits), (6.0, s_clock), (9.2, s_sunrise), (12.2, s_out)]


def intro(d, img, t):
    i = max(k for k, (s, _) in enumerate(SCENES) if t >= s)
    start, fn = SCENES[i]
    if i > 0 and t - start < 1.0:
        pstart, pfn = SCENES[i - 1]
        pfn(d, img, start - pstart)
    fn(d, img, t - start)


# ---------- the resting panel (tt = seconds since the intro ended) ----------
STATS = [
    (f"{DATA['commits']:,}", "COMMITS", BUT, BUT_INK),
    (str(DATA["prs"]), "PULL REQS", COB, WHITE),
    (str(DATA["reviews"]), "REVIEWS", PINK, PINK_INK),
    (str(DATA["active_days"]), "DAYS", MOSS, MINT),
    (str(DATA["streak"]), "DAY STREAK", NIGHT, WHITE),
    (DATA["peak"], "PEAK HOUR", DAWN, DAWN_INK),
]


def key_bg(d, r, c, color, p):
    x0, y0, x1, y1 = kbox(r, c)
    if p > 0:
        d.rectangle((x0, y0, x1, y0 + KEY * p if p < 1 else y1), fill=color)


def moon(d, r, c, col):
    x0, y0, _, _ = kbox(r, c)
    u = 8
    for yy in range(9):
        for xx in range(9):
            inside = (xx - 4) ** 2 + (yy - 4) ** 2 <= 4.3 ** 2
            bite = (xx - 5.9) ** 2 + (yy - 2.6) ** 2 <= 3.5 ** 2
            if inside and not bite:
                x, y = x0 + 12 + xx * u, y0 + 12 + yy * u
                d.rounded_rectangle((x, y, x + u - 2, y + u - 2), radius=2, fill=col)
    for sx, sy in ((74, 16), (82, 40), (66, 78)):
        d.rectangle((x0 + sx, y0 + sy, x0 + sx + 4, y0 + sy + 4), fill=mix(NIGHT, col, .55))


def idle(d, img, tt, opening):
    d.rectangle((0, 0, W, H), fill=TOM)
    # row 0: COMPILED, one letter per key, with a wave every 7 seconds
    for c, ch in enumerate("COMPILED"[:COLS]):
        p = out_back(prog(tt, c * .05, .55))
        if p <= 0:
            continue
        ph = (tt % 7.0) - 2.5 - c * .08
        wave = -11 * math.sin(math.pi * ph / .45) if 0 < ph < .45 else 0
        text(d, kbox(0, c), ch, fit("M", KEY * .78, KEY * .72), TOM_INK, dy=(1 - p) * -KEY + wave)
    # avatar across a 2 x 2 block
    p = out_cubic(prog(tt, .25, .45))
    if p > 0:
        h = int(AVATAR_SIZE * p)
        img.paste(AVATAR.crop((0, 0, AVATAR_SIZE, max(1, h))), (kx(0), ky(1)))
    # row 1: stats
    for i, (big, small, bg, ink) in enumerate(STATS):
        c = 2 + i
        p = out_cubic(prog(tt, .3 + i * .06, .35))
        key_bg(d, 1, c, bg, p)
        if p >= 1:
            key_text(d, 1, c, big, small, ink, prog(tt, .55 + i * .06, .3), bg)
    # row 2: language, latest night, persona, year, arrow
    row2 = [(TS_BLUE, WHITE, DATA["top_lang"][0], DATA["top_lang"][1]),
            (DAWN, DAWN_INK, DATA["late"], "AM"),
            (NIGHT, NPINK, None, None),
            (PINK, PINK_INK, "MIDNIGHT", "SHIPPER"),
            (BUT, BUT_INK, f"'{str(DATA['year'])[2:]}", None),
            (TOM, TOM_INK, None, None)]
    for i, (bg, ink, big, small) in enumerate(row2):
        c = 2 + i
        p = out_cubic(prog(tt, .5 + i * .06, .35))
        key_bg(d, 2, c, bg, p)
        if p < 1:
            continue
        a = prog(tt, .75 + i * .06, .3)
        if i == 2:
            moon(d, 2, c, mix(NIGHT, NPINK, a))
        elif i == 3:
            x0, y0, x1, y1 = kbox(2, c)
            text(d, (x0, y0 + 18, x1, y0 + 48), "MIDNIGHT", fit("MIDNIGHT", KEY * .84, 20), mix(bg, ink, a))
            text(d, (x0, y0 + 48, x1, y0 + 78), "SHIPPER", fit("MIDNIGHT", KEY * .84, 20), mix(bg, ink, a))
        elif i == 5:
            x0, y0, x1, y1 = kbox(2, c)
            bob = 7 * math.sin(tt * 4.2)
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + bob
            col = mix(bg, ink, a)
            d.rounded_rectangle((cx - 9, cy - 30, cx + 9, cy + 6), radius=3, fill=col)
            d.polygon([(cx - 28, cy), (cx + 28, cy), (cx, cy + 30)], fill=col)
        else:
            key_text(d, 2, c, big, small, ink, a, bg)
    # row 3: the year scrolling past as a contribution strip
    x0, y0, x1, y1 = span(3, 0, 3, COLS - 2)
    p = out_cubic(prog(tt, .7, .5))
    if p > 0:
        d.rectangle((x0, y0, x1, y0 + KEY * p), fill=MOSS)
        if p >= 1:
            sw = STRIP.width
            off = (tt * 38) % sw
            yy = y0 + (KEY - STRIP.height) // 2
            for k in range(-1, (x1 - x0) // sw + 2):
                x = int(x0 - off + k * sw)
                left, right = max(x, x0), min(x + sw, x1)
                if right > left:
                    img.paste(STRIP.crop((left - x, 0, right - x, STRIP.height)), (left, yy))
    # OPEN key, breathing
    p = out_back(prog(tt, .95, .5))
    if p > 0:
        glow = .5 + .5 * math.sin(tt * 3.4)
        bg = mix(BUT, WHITE, .35 * glow)
        x0, y0, x1, y1 = kbox(3, COLS - 1)
        s = KEY * min(1.0, p)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        d.rectangle((cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2), fill=bg)
        if p >= 1:
            if opening:
                key_text(d, 3, COLS - 1, "GO!", "OPENING", BUT_INK)
            else:
                key_text(d, 3, COLS - 1, "OPEN", "MY YEAR", BUT_INK)


# ---------- the show ----------
RIPPLE = [BUT, PINK, COB, WHITE, MINT, TOM]


class Show:
    def __init__(self, url, launch=True, fullscreen=False):
        self.url, self.launch, self.fullscreen = url, launch, fullscreen
        self.t0 = 0.0
        self.ripple = None
        self.pops = {}

    def start(self, now):
        self.t0 = now

    def press(self, k, now):
        if now - self.t0 < INTRO:
            self.t0 = now - INTRO - 1.5  # skip straight to the resting panel
            return
        if k in AVATAR_KEYS:
            self.t0, self.ripple, self.pops = now, None, {}
            return
        if k == OPEN_KEY:
            self.ripple = (k, now)
            if self.launch:
                open_story(self.url, self.fullscreen)
            return
        self.pops[k] = now

    def frame(self, now):
        img = Image.new("RGB", (W, H), NIGHT)
        d = ImageDraw.Draw(img)
        t = now - self.t0
        if t < INTRO:
            intro(d, img, t)
        else:
            opening = self.ripple is not None and now - self.ripple[1] < 1.8
            idle(d, img, t - INTRO, opening)
        if self.ripple:
            k, t1 = self.ripple
            kr, kc = divmod(k, COLS)
            for r in range(ROWS):
                for c in range(COLS):
                    dist = math.hypot(r - kr, c - kc)
                    p = prog(now - t1, dist * .075, .38)
                    if 0 < p < 1:
                        box = kbox(r, c)
                        tile = img.crop(box)
                        flash = Image.new("RGB", tile.size, RIPPLE[int(dist) % len(RIPPLE)])
                        img.paste(Image.blend(tile, flash, .9 * math.sin(math.pi * p)), box[:2])
            if now - t1 > 1.4:
                self.ripple = None if now - t1 > 1.8 else self.ripple
        for k, t1 in list(self.pops.items()):
            p = prog(now, t1, .28)
            if p >= 1:
                del self.pops[k]
                continue
            r, c = divmod(k, COLS)
            box = kbox(r, c)
            tile = img.crop(box)
            img.paste(Image.blend(tile, Image.new("RGB", tile.size, WHITE), .7 * (1 - p)), box[:2])
        return img


def open_story(url, fullscreen):
    subprocess.Popen(["open", "-na", "Google Chrome", "--args", "--new-window", url])
    if fullscreen:
        threading.Timer(1.8, lambda: subprocess.run([
            "osascript", "-e", 'tell application "Google Chrome" to activate',
            "-e", 'tell application "System Events" to keystroke "f" using {command down, control down}'])).start()


def tiles(img):
    for r in range(ROWS):
        for c in range(COLS):
            yield r * COLS + c, img.crop(kbox(r, c))


# ---------- run on the deck ----------
def run_deck(args):
    from StreamDeck.DeviceManager import DeviceManager
    from StreamDeck.ImageHelpers import PILHelper

    try:
        decks = DeviceManager().enumerate()
    except Exception as exc:
        sys.exit(f"Couldn't reach the USB HID backend. Run `brew install hidapi` and use ./run.sh. ({exc})")
    deck = next((dk for dk in decks if dk.key_count() == ROWS * COLS), None)
    if deck is None:
        sys.exit("No Stream Deck XL found. Plug it in, and make sure the Elgato app is closed.")
    deck.open()
    deck.reset()
    deck.set_brightness(args.brightness)
    size = deck.key_image_format()["size"]
    if tuple(size) != (KEY, KEY):
        print(f"Note: keys are {size[0]}x{size[1]}, images will be scaled.")
    native = getattr(PILHelper, "to_native_key_format", None) or PILHelper.to_native_format
    presses = queue.SimpleQueue()
    deck.set_key_callback(lambda dk, k, down: down and presses.put(k))

    show = Show(args.url, launch=True, fullscreen=args.fullscreen)
    show.start(time.monotonic())
    last = [None] * (ROWS * COLS)
    print(f"Compiled is running on {deck.deck_type()}. Press OPEN to launch the story, Ctrl+C to stop.")
    try:
        while True:
            start = time.monotonic()
            while not presses.empty():
                show.press(presses.get(), start)
            img = show.frame(start)
            for i, tile in tiles(img):
                raw = tile.tobytes()
                if raw != last[i]:
                    if tuple(size) != (KEY, KEY):
                        tile = tile.resize(tuple(size), Image.LANCZOS)
                    with deck:
                        deck.set_key_image(i, native(deck, tile))
                    last[i] = raw
            time.sleep(max(0.0, 1 / FPS - (time.monotonic() - start)))
    except KeyboardInterrupt:
        pass
    finally:
        with deck:
            deck.reset()
            deck.close()
        print("\nStopped. The deck is cleared.")


# ---------- preview without a deck ----------
def mock(img, scale):
    pad, rad = 26, 14
    body = Image.new("RGB", (W + 2 * pad, H + 2 * pad), (12, 12, 14))
    mask = Image.new("L", (KEY, KEY), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, KEY - 1, KEY - 1), radius=rad, fill=255)
    for i, tile in tiles(img):
        r, c = divmod(i, COLS)
        body.paste(tile, (pad + kx(c), pad + ky(r)), mask)
    return body.resize((int(body.width * scale), int(body.height * scale)), Image.LANCZOS)


def run_preview(args):
    fps, scale = 12, .6
    show = Show(args.url, launch=False)
    press_at, end = INTRO + 3.2, INTRO + 7.0
    frames, sheet, t, pressed = [], [], 0.0, False
    while t < end:
        if not pressed and t >= press_at:
            show.press(OPEN_KEY, t)
            pressed = True
        img = show.frame(t)
        frames.append(mock(img, scale))
        t += 1 / fps
    out = Path(args.preview)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(1000 / fps), loop=0)
    picks = [1.9, 4.4, 5.9, 8.8, 11.6, 12.6, INTRO + 2.0, INTRO + 3.45]
    small = [frames[min(len(frames) - 1, int(p * fps))] for p in picks]
    fw, fh = small[0].size
    contact = Image.new("RGB", (fw * 2 + 30, (fh + 15) * 4 + 15), (40, 40, 44))
    for i, f in enumerate(small):
        contact.paste(f, (10 + (i % 2) * (fw + 10), 15 + (i // 2) * (fh + 15)))
    contact.save(out.with_suffix(".png"))
    print(f"Wrote {out} ({len(frames)} frames) and {out.with_suffix('.png')}")


def main():
    ap = argparse.ArgumentParser(description="Compiled '26 on a Stream Deck XL")
    ap.add_argument("--url", default=DATA["url"], help="page the OPEN key opens in Chrome")
    ap.add_argument("--brightness", type=int, default=85)
    ap.add_argument("--fullscreen", action="store_true", help="put Chrome in full screen after opening (needs Accessibility access)")
    ap.add_argument("--preview", metavar="OUT.gif", help="render to a GIF instead of driving the deck")
    args = ap.parse_args()
    run_preview(args) if args.preview else run_deck(args)


if __name__ == "__main__":
    main()
