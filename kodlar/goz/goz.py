import math
from collections import namedtuple

import numpy as np
import pygame

DURATION = 14.5
APPEAR_FROM = 0.2
APPEAR_TO = 1.3
OPEN_FROM = 0.3
OPEN_TO = 1.7
BLINK_FROM = 2.0
BLINK_LENGTH = 0.3
ZOOM_KEYS = [
    (0, 0), (2.7, 0), (4.7, 0.38), (6.7, 0.69), (8.2, 1.1),
    (9.2, 1.59), (9.9, 1.93), (10.7, 2.4), (11.7, 2.7), (14.5, 2.95),
]
SPACE_FROM = 5.8
SPACE_TO = 8.2
HEART_FROM = 7.8
HEART_TO = 9.4
HEART_FULL = 13
BEAT_PERIOD = 0.8
BEAT_FROM = 9.4
EYE_FADE_FROM = 11.8
EYE_FADE_TO = 13.6

CHARSET = ".:'`-;|/\\(){}[]!lirjftxuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@"
GLYPHS = CHARSET + "+ "
BLANK = len(GLYPHS) - 1
FONT_NAMES = ["consolas", "dejavusansmono", "liberationmono", "menlo", "couriernew"]
FONT_SIZE = 22
WINDOW_SIZE = (1600, 900)
BACKGROUND = (2, 2, 4)

IRIS_PIXELS = 0.15
PUPIL_RADIUS = 0.34
EYE_HALF_WIDTH = 3.2
EYE_LINE = 0.04
UPPER_LID = 0.97
LOWER_LID = 1.04

Palette = namedtuple("Palette", "dark mid light")


def rgb(*values):
    return np.array(values, dtype=np.float32)


SKIN = Palette(rgb(114, 76, 54), rgb(186, 138, 104), rgb(230, 190, 154))
IRIS = Palette(rgb(8, 22, 74), rgb(52, 134, 252), rgb(150, 214, 255))
HEART = Palette(rgb(64, 4, 14), rgb(230, 52, 40), rgb(255, 190, 170))
SCLERA_DARK = rgb(120, 104, 98)
SCLERA_LIGHT = rgb(244, 236, 226)
SCLERA_CORNER = rgb(212, 126, 120)
IRIS_RIM = rgb(190, 232, 255)
HIGHLIGHT = rgb(255, 246, 232)

MASK32 = 0xFFFFFFFF


def clamp(value, low=0.0, high=1.0):
    return np.clip(value, low, high)


def lerp(a, b, t):
    return a + (b - a) * t


def ease_in_out(t):
    return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2


def mix(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


def ramp(palette, brightness, split=0.5):
    low = mix(palette.dark, palette.mid, brightness / split)
    high = mix(palette.mid, palette.light, (brightness - split) / (1 - split))
    return np.where((brightness < split)[..., None], low, high)


def bump(x, center, spread):
    return np.exp(-(((x - center) / spread) ** 2))


def hash2(x, y):
    h = (x.astype(np.int64) * 374761393 + y.astype(np.int64) * 668265263) & MASK32
    h = ((h ^ (h >> 13)) * 1274126177) & MASK32
    return ((h ^ (h >> 16)) & MASK32) / 4294967296.0


def value_noise(x, y):
    x0 = np.floor(x)
    y0 = np.floor(y)
    u = (x - x0) ** 2 * (3 - 2 * (x - x0))
    v = (y - y0) ** 2 * (3 - 2 * (y - y0))
    top = lerp(hash2(x0, y0), hash2(x0 + 1, y0), u)
    bottom = lerp(hash2(x0, y0 + 1), hash2(x0 + 1, y0 + 1), u)
    return lerp(top, bottom, v)


def sample_keys(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            t0, v0 = keys[i - 1]
            t1, v1 = keys[i]
            before = keys[max(0, i - 2)][1]
            after = keys[min(len(keys) - 1, i + 1)][1]
            x = (t - t0) / (t1 - t0)
            m0 = (v1 - before) / 2
            m1 = (after - v0) / 2
            return (
                (2 * x ** 3 - 3 * x ** 2 + 1) * v0
                + (x ** 3 - 2 * x ** 2 + x) * m0
                + (-2 * x ** 3 + 3 * x ** 2) * v1
                + (x ** 3 - x ** 2) * m1
            )
    return keys[-1][1]


def blink(t):
    x = (t - BLINK_FROM) / BLINK_LENGTH
    if x <= 0 or x >= 1:
        return 0.0
    shaped = x / 0.4 * 0.5 if x < 0.4 else 0.5 + (x - 0.4) / 0.6 * 0.5
    return 0.5 - 0.5 * math.cos(shaped * math.pi * 2)


def heartbeat(t):
    phase = (t / BEAT_PERIOD) % 1
    lub = math.exp(-(((phase - 0.06) / 0.05) ** 2))
    dub = 0.85 * math.exp(-(((phase - 0.3) / 0.06) ** 2))
    return (lub + dub) * clamp((t - BEAT_FROM) / 1.2)


def lid_edges(ex, opening):
    u = ex / EYE_HALF_WIDTH
    shape = np.maximum(0, 1 - np.abs(u) ** 2.6) ** 0.7
    top = EYE_LINE - UPPER_LID * opening * shape
    bottom = EYE_LINE + LOWER_LID * opening * shape
    return u, shape, top, bottom


def shade_skin(ex, ey, shape, top, bottom):
    above = top - ey
    below = ey - bottom
    brightness = 0.5 + (value_noise(ex * 2.1 + 5, ey * 2.1) - 0.5) * 0.26
    brightness += np.sin(ey * 11 + value_noise(ex * 0.8, ey * 0.8) * 5) * 0.012
    over = above > 0
    brightness -= over * (0.22 * np.exp(-above * 6) + 0.34 * bump(above, 0.62, 0.09))
    brightness += over * (0.1 * bump(above, 0.36, 0.2) + 0.08 * bump(above, 1.5, 0.5))
    brightness -= over * 0.3 * bump(above, 2.4, 0.38)
    under = below > 0
    brightness -= under * (0.16 * np.exp(-below * 5) + 0.18 * bump(below, 0.6, 0.1))
    edge = clamp(np.hypot(ex, ey) / 9)
    brightness -= 0.4 * shape * bump(ey, EYE_LINE, 0.07)
    brightness = clamp(brightness * (1 - 0.38 * edge))
    return brightness, ramp(SKIN, brightness, 0.45)


def shade_sclera(ex, ey, u, top, bottom, r):
    brightness = 0.9 - 0.3 * np.abs(u) ** 2.2
    brightness -= 0.3 * np.exp(-(ey - top) * 4)
    brightness -= 0.2 * np.exp(-(bottom - ey) * 5)
    brightness -= 0.16 * clamp(1 - (r - 1) / 0.45)
    brightness += (value_noise(ex * 5, ey * 5) - 0.5) * 0.1
    brightness = clamp(brightness)
    color = mix(SCLERA_DARK, SCLERA_LIGHT, clamp(brightness * 1.3))
    corner = clamp((np.abs(u) - 0.72) / 0.22) * 0.6
    color = mix(color, SCLERA_CORNER, corner)
    veins = value_noise(ex * 9 + 20, ey * 3) > 0.78
    color = np.where(veins[..., None], mix(color, SCLERA_CORNER, 0.45), color)
    return brightness, color


def shade_iris(ex, ey, top, r, t):
    angle = np.arctan2(ey, ex)
    swirl = value_noise(ex * 4 + 7, ey * 4 + 3)
    broad = 0.5 + 0.5 * np.sin(angle * 13 + swirl * 5 + t * 0.04)
    fine = 0.5 + 0.5 * np.sin(angle * 47 + swirl * 9)
    streaks = broad * 0.6 + fine * 0.4
    collar = clamp((0.56 - r) / 0.18)
    limbal = clamp((r - 0.78) / 0.22)
    inner = clamp(1 - limbal * 0.7)
    brightness = 0.46 + 0.36 * streaks * inner + 0.14 * collar - 0.55 * limbal ** 2
    brightness -= 0.3 * np.exp(-(ey - top) * 3.2)
    brightness += (value_noise(ex * 12, ey * 12) - 0.5) * 0.1
    brightness = clamp(brightness)
    return brightness, mix(ramp(IRIS, brightness, 0.55), IRIS_RIM, collar * 0.45)


def shade_heart(level, rows, t):
    bands = np.sin(rows * 2.2 + t * 0.6) * 0.025
    brightness = clamp(0.3 + 0.68 * (np.maximum(level - 1, 0) / 14) ** 0.8 + bands)
    return brightness, ramp(HEART, brightness, 0.5)


def find_font():
    for name in FONT_NAMES:
        path = pygame.font.match_font(name)
        if path:
            return pygame.font.Font(path, FONT_SIZE)
    return pygame.font.Font(None, FONT_SIZE)


def build_atlas(font, cell_w, cell_h):
    atlas = np.zeros((len(GLYPHS), cell_h, cell_w), dtype=np.uint16)
    for i, glyph in enumerate(GLYPHS):
        tile = pygame.Surface((cell_w, cell_h))
        tile.blit(font.render(glyph, True, (255, 255, 255)), (0, 0))
        atlas[i] = pygame.surfarray.array3d(tile)[:, :, 0].T
    return atlas


def build_stars(seed=11):
    random = np.random.default_rng(seed)
    dots, sparkles = 900, 110
    bright = random.random(dots) < 0.3
    dim_glyph = np.where(random.random(dots) < 0.5, GLYPHS.index("."), GLYPHS.index("'"))
    stars = {
        "x": random.random(dots + sparkles),
        "y": random.random(dots + sparkles),
        "glyph": np.concatenate([np.where(bright, GLYPHS.index("+"), dim_glyph), np.full(sparkles, GLYPHS.index("+"))]),
        "arm": np.concatenate([np.zeros(dots, int), 2 + random.integers(0, 5, sparkles)]),
        "base": np.concatenate([0.5 + random.random(dots) * 0.5, 0.6 + random.random(sparkles) * 0.4]),
        "speed": np.concatenate([0.6 + random.random(dots) * 2.2, 0.5 + random.random(sparkles) * 1.4]),
        "phase": random.random(dots + sparkles) * 6.28,
    }
    dot_tint = np.where(bright[:, None], rgb(220, 230, 252), rgb(176, 190, 224))
    sparkle_tint = np.where(random.random(sparkles)[:, None] < 0.2, rgb(130, 176, 255), rgb(206, 216, 238))
    stars["tint"] = np.concatenate([dot_tint, sparkle_tint])
    return stars


class Layout:
    def __init__(self, size, font):
        cell_w, cell_h = font.size("M")[0], font.get_linesize()
        self.cols = max(1, size[0] // cell_w)
        self.rows = max(1, size[1] // cell_h)
        self.cell_w, self.cell_h = cell_w, cell_h
        self.width = self.cols * cell_w
        self.height = self.rows * cell_h
        self.offset = ((size[0] - self.width) // 2, (size[1] - self.height) // 2)
        self.atlas = build_atlas(font, cell_w, cell_h)
        self.atlas_inverse = 256 - self.atlas
        col, row = np.meshgrid(np.arange(self.cols), np.arange(self.rows))
        self.col, self.row = col, row
        self.x = (col + 0.5) * cell_w
        self.y = (row + 0.5) * cell_h
        self.wobble = hash2(col, row) * 0.05
        self.eye_noise = hash2(row, col + 11)
        self.heart_noise = hash2(row, col + 5)


class Frame:
    def __init__(self, layout):
        shape = (layout.rows, layout.cols)
        self.glyph = np.full(shape, BLANK)
        self.color = np.zeros(shape + (3,), dtype=np.float32)
        self.backing = np.zeros(shape + (3,), dtype=np.float32)
        self.occupied = np.zeros(shape, dtype=bool)


def pick_glyph(brightness, wobble):
    index = (clamp(brightness + wobble - 0.025) * len(CHARSET)).astype(int)
    return np.minimum(index, len(CHARSET) - 1)


def sample_heart(layout, heart):
    covered = np.zeros_like(layout.x)
    total = np.zeros_like(layout.x)
    rows, cols = HEART_LEVELS.shape
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            u = (layout.x + dx * layout.cell_w / 3 - heart["x"]) / heart["width"] + 0.5
            v = (layout.y + dy * layout.cell_h / 3 - heart["y"]) / heart["height"] + 0.5
            inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
            level = HEART_LEVELS[(v.clip(0, 0.999) * rows).astype(int), (u.clip(0, 0.999) * cols).astype(int)]
            level = np.where(inside, level, 0)
            covered += level > 0
            total += level
    return np.where(covered >= 5, total / np.maximum(covered, 1), 0)


def paint_eye(layout, frame, t):
    appear_fade = ease_in_out(clamp((t - APPEAR_FROM) / (APPEAR_TO - APPEAR_FROM)))
    if appear_fade <= 0:
        return 0.0
    opening = ease_in_out(clamp((t - OPEN_FROM) / (OPEN_TO - OPEN_FROM))) * (1 - 0.97 * blink(t))
    eye_fade = 1 - ease_in_out(clamp((t - EYE_FADE_FROM) / (EYE_FADE_TO - EYE_FADE_FROM)))
    space = ease_in_out(clamp((t - SPACE_FROM) / (SPACE_TO - SPACE_FROM)))
    heart_amount = ease_in_out(clamp((t - HEART_FROM) / (HEART_TO - HEART_FROM)))

    log_zoom = max(0, sample_keys(ZOOM_KEYS, t))
    camera_x = layout.width * 0.5
    camera_y = layout.height * 0.5
    unit = math.exp(log_zoom) * IRIS_PIXELS * layout.width
    pupil_radius = PUPIL_RADIUS * (1 + 0.03 * math.sin(t * 0.8))

    ex = (layout.x - camera_x) / unit
    ey = (layout.y - camera_y) / unit
    r = np.hypot(ex, ey)
    u, shape, top, bottom = lid_edges(ex, opening)
    inside_eye = (ey > top) & (ey < bottom) & (shape > 0.02)
    in_iris = inside_eye & (r < 1)
    glint = np.exp(-((ex + 0.4) ** 2 + (ey + 0.36) ** 2) / 0.02)
    in_pupil = inside_eye & (r < pupil_radius)
    lid_clearance = np.minimum(ey - top, bottom - ey)
    open_pupil = in_pupil & (glint < 0.4) & (lid_clearance > 0.12)
    pupil_open = clamp((opening - 0.5) / 0.3)
    eye_cells = ~open_pupil if pupil_open >= 1 else np.ones_like(open_pupil)

    skin_b, skin_c = shade_skin(ex, ey, shape, top, bottom)
    sclera_b, sclera_c = shade_sclera(ex, ey, u, top, bottom, r)
    iris_b, iris_c = shade_iris(ex, ey, top, r, t)
    brightness = np.where(in_iris, iris_b, np.where(inside_eye, sclera_b, skin_b))
    color = np.where(in_iris[..., None], iris_c, np.where(inside_eye[..., None], sclera_c, skin_c))
    alpha = clamp(appear_fade * 1.7 - layout.eye_noise * 0.7) * eye_fade
    alpha = np.where(open_pupil, alpha * (1 - pupil_open), alpha)

    shine = in_iris & (glint > 0.4)
    brightness = np.where(shine, 0.92, brightness)
    color = np.where(shine[..., None], HIGHLIGHT, color)
    alpha = np.where(shine & in_pupil, alpha * (1 - space * 0.8), alpha)

    brightness = np.maximum(brightness, 0.1)
    visible = eye_cells & (alpha > 0.02)
    frame.glyph = np.where(visible, pick_glyph(brightness, layout.wobble), BLANK)
    frame.color = np.where(visible[..., None], color * alpha[..., None], 0).clip(0, 255)
    backing = np.where(inside_eye, np.where(in_iris, 0.2, 0.0), 0.34)
    frame.backing = np.where(visible[..., None], color * (alpha * backing)[..., None], 0)
    frame.occupied = eye_cells.copy()

    if heart_amount > 0:
        grow = ease_in_out(clamp((t - HEART_FROM) / (HEART_FULL - HEART_FROM)))
        height = lerp(0.3, 0.84, grow) * layout.height * (1 + 0.07 * heartbeat(t))
        heart = {"x": layout.width * 0.5, "y": layout.height * 0.5, "height": height}
        heart["width"] = height * HEART_LEVELS.shape[1] / HEART_LEVELS.shape[0]
        level = np.where(open_pupil, sample_heart(layout, heart), 0)
        heart_cells = level > 0
        heart_b, heart_c = shade_heart(level, layout.row, t)
        heart_alpha = heart_amount * clamp(appear_fade * 1.7 - layout.heart_noise * 0.7)
        frame.glyph = np.where(heart_cells, pick_glyph(heart_b, layout.wobble), frame.glyph)
        frame.color = np.where(heart_cells[..., None], heart_c * heart_alpha[..., None], frame.color)
        frame.occupied |= heart_cells
    return space


def stamp(layout, frame, cols, rows, glyph, tint, alpha):
    valid = (cols >= 0) & (cols < layout.cols) & (rows >= 0) & (rows < layout.rows) & (alpha >= 0.04)
    cols, rows, glyph, tint, alpha = cols[valid], rows[valid], glyph[valid], tint[valid], alpha[valid]
    free = ~frame.occupied[rows, cols]
    cols, rows, glyph, tint, alpha = cols[free], rows[free], glyph[free], tint[free], alpha[free]
    frame.glyph[rows, cols] = glyph
    frame.color[rows, cols] = tint * alpha[:, None]


def paint_stars(layout, frame, stars, t, amount):
    if amount <= 0:
        return
    cols = (stars["x"] * layout.cols).astype(int)
    rows = (stars["y"] * layout.rows).astype(int)
    alpha = amount * stars["base"] * (0.55 + 0.45 * np.sin(t * stars["speed"] + stars["phase"]))
    shown = alpha >= 0.05
    stamp(layout, frame, cols[shown], rows[shown], stars["glyph"][shown], stars["tint"][shown], alpha[shown])
    bar, dash = GLYPHS.index("|"), GLYPHS.index("-")
    sparkle = shown & (stars["arm"] > 0) & (alpha >= 0.35)
    for k in range(1, 8):
        for side in (-1, 1):
            tall = sparkle & (stars["arm"] >= k)
            fade = alpha * (1 - k / (stars["arm"] + 1))
            stamp(layout, frame, cols[tall], rows[tall] + side * k, np.full(tall.sum(), bar), stars["tint"][tall], fade[tall])
            wide = sparkle & (stars["arm"] + 1 >= k)
            fade = alpha * 0.8 * (1 - k / (stars["arm"] + 3))
            stamp(layout, frame, cols[wide] + side * k, rows[wide], np.full(wide.sum(), dash), stars["tint"][wide], fade[wide])


def compose(layout, frame, surface):
    ink = layout.atlas[frame.glyph]
    paper = layout.atlas_inverse[frame.glyph]
    color = frame.color.astype(np.uint16)
    backing = frame.backing.astype(np.uint16)
    pixels = np.empty((layout.rows, layout.cell_h, layout.cols, layout.cell_w, 3), dtype=np.uint8)
    for channel in range(3):
        tiles = ink * color[:, :, channel, None, None] + paper * backing[:, :, channel, None, None]
        pixels[..., channel] = (tiles >> 8).transpose(0, 2, 1, 3)
    size = (layout.cols * layout.cell_w, layout.rows * layout.cell_h)
    surface.blit(pygame.image.frombuffer(pixels, size, "RGB"), (0, 0))


def add_glow(surface, strength):
    size = surface.get_size()
    small = pygame.transform.smoothscale(surface, (max(1, size[0] // 4), max(1, size[1] // 4)))
    tiny = pygame.transform.smoothscale(small, (max(1, size[0] // 16), max(1, size[1] // 16)))
    wide = pygame.transform.smoothscale(tiny, small.get_size())
    for layer, amount in ((small, strength), (wide, strength * 1.4)):
        level = int(min(1, amount) * 255)
        layer.fill((level, level, level), special_flags=pygame.BLEND_RGB_MULT)
    small.blit(wide, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    surface.blit(pygame.transform.smoothscale(small, size), (0, 0), special_flags=pygame.BLEND_RGB_ADD)


class Scene:
    def __init__(self, size):
        self.font = find_font()
        self.layout = Layout(size, self.font)
        self.stars = build_stars()
        self.size = size
        self.surface = pygame.Surface((self.layout.width, self.layout.height))

    def draw(self, t):
        frame = Frame(self.layout)
        space = paint_eye(self.layout, frame, t)
        paint_stars(self.layout, frame, self.stars, t, space)
        compose(self.layout, frame, self.surface)
        add_glow(self.surface, 0.3 + 0.3 * min(1, heartbeat(t)))
        return self.surface


def open_window(fullscreen):
    if fullscreen:
        return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    return pygame.display.set_mode(WINDOW_SIZE, pygame.RESIZABLE)


def main():
    pygame.init()
    pygame.display.set_caption("goz")
    fullscreen = False
    screen = open_window(fullscreen)
    scene = Scene(screen.get_size())
    clock = pygame.time.Clock()
    started = pygame.time.get_ticks()
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_SPACE:
                    started = pygame.time.get_ticks()
                elif event.key == pygame.K_f:
                    fullscreen = not fullscreen
                    screen = open_window(fullscreen)
        if screen.get_size() != scene.size:
            scene = Scene(screen.get_size())
        t = ((pygame.time.get_ticks() - started) / 1000) % DURATION
        screen.fill(BACKGROUND)
        screen.blit(scene.draw(t), scene.layout.offset)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()


HEART_MAP = [
    "                              4              333443                     ",
    "                          4333243            321234433                  ",
    "                        333324532           33332222233                 ",
    "                        333454332           23665444332                 ",
    "                        2223344333          23457886423                 ",
    "                        2455566442          2445556542                  ",
    "                        2457755742          24679a9862        23333     ",
    "                         2334775443         24789aa852        233443    ",
    "                         2457777542         2378898752       14433333   ",
    "                         23456885442       33456675332       34566443   ",
    "                          2456776443       13578888632      23775853    ",
    "                          24456668643     3224677875322223 135586432    ",
    "                          33456798532    22343467766532342124576643     ",
    "                           3456675444  2223445555786335444433697643     ",
    "                           2444666665112345345668875566476544485343     ",
    "                           2455676673134455666778899998688547754332     ",
    "                           133446864124565889aabbbbbba888a65876544532   ",
    "                           1334565423358778aaa9abbba9888786878777885632 ",
    "                           1345544445568aa79ba8aa9877767776969baa9578522",
    "                           2344445457699bb97ba99856566477666589997696331",
    "                           24335766787bbbaa79998744445467555465774864521",
    "                           11346789988aa9aa85987633335335544344444645212",
    "                          31468999ab989999974975423323222222323334525113",
    "                          23479abaaba8989995477432322111222222123341411 ",
    "                          2358aabbbbb9777875546432212           2231222 ",
    "                          33688abbbbba8657554342312               2122  ",
    "                         23446889bbbbb87555434321                       ",
    "                         2234668abbbb99864433222                        ",
    "                 21111133335668878ab99678633322                         ",
    "            222344333311123457ab96798875554311                          ",
    "         213456776444331233335899888886543322                           ",
    "        1467789998763341333457888888888753332  3343333                  ",
    "      325789aabbaa96433132235666788866676432422434555642                ",
    "     33469bcddddbba4453122334679866786545531234579999887532             ",
    "     237acdeffffdb73643222344567788555444332358abbbabba987522           ",
    "    247bcdefffffda5354333456656887556443341358abcccbbcccb98642          ",
    "   357bceefffffeb94332112223234565443433332469bccddcadddcba9743         ",
    "   47adeffffffeda8642113467655323454434332568abcddedbefeeccb9633        ",
    "  369ceffffffeca86312334688765444335533325648abddefeddfffedca8633       ",
    "  48acdffcdeecb96222244568888876444334225556aacceffffddfffddba8643      ",
    " 367abaffacaca874132445668988888753422144458aacdfffffddfffedcaa8753     ",
    " 3679baee9a9865422323578befedc988753421344369aceffffedeefffdcbaa8643    ",
    " 3678a9cb8885443133169abcdeedbbb97753423434479bdefffdeffeffeecca97652   ",
    "3457888a8865443214238bbcccccccbba97764323364699bcefecefffdffedcba8753   ",
    "345787897744333314249bcdeeeeeedcbb9854323546587bcdeddfffffdefdcba97652  ",
    "33478777654333141425abdeeeeeeeeeddca85331456777abccccfffffcdfebba98642  ",
    "23477777534332242426bdccdefffffeeddba84421446679bccbcdefffdceecbaa8642  ",
    "14477765433321533527cddddefffeeffeecba74131325689bcbbccedeecdecbba9732  ",
    "24477745343215624428cddeedfffffeeeedcba6241233679abbbccccdfecdbbaa9733  ",
    "24677634333147615328cddeeeeffffeeeedcba444113346999abbcbbceebbbbab9733  ",
    "24767553321478414227bccddddddefffeeedb825321133579a999bbbacc9bbaac9734  ",
    " 45464341157774133279acccddeffdefffed93363332133589aaaa9a9bb9bbaad9733  ",
    " 335443215767852332799bddffffffddffd8324634331123579aaa999999aaaab8533  ",
    " 235334136679862432799cefffdffffdea557463365411133589aaaaaa9999aaa8441  ",
    "  24342246689853423799beeefdffffc88bba46355552111245689aaaa99999996331  ",
    "  232413667886734246999bcefddffd9accb66446665313122356799aa99999974333  ",
    "   313146689868342457999acfedfbbdfec846389976523142135668998898874342   ",
    "   2123356898683325358999befdddffedc7273accaa843155212444567777763442   ",
    "   3112356788672234455899befedefedc94354bcedca6325733113333567764333    ",
    "    11335668766214256899acdefedded947444bcfedb8425853331134445643232    ",
    "     1345668673233136999bccdeedcc9579443bdffec9334873442221233223332    ",
    "     2346678673352333578bccccdcc857ba353befffe943388465333311233332     ",
    "     13566776724734363359ccdddc8688ca363beefff83427967553333321112      ",
    "     13366767625954277524bcddda8b8aba3549ffffe725269795634343311        ",
    "     234445577159632697417cddcabcbcba3468ffffb3154498a5543533323        ",
    "      24244567258523486624accc9bcbdc93376fffb7252527aa766363332         ",
    "      1333556653732436684368abaddcca83376efc99194524aa987364332         ",
    "      1244456784522335796276799cccb972274ec9c73b836259999565342         ",
    "      3225455796433344798269789abba832163c9b836cb26414899766332         ",
    "       2244556874333426996599899999522163a96757dc33611379966432         ",
    "       223455687542532489978999999633526375ac5adc4153412796443          ",
    "        22434678841552379998899996334835359dc6bcb4144752386242          ",
    "        2244356894258524899989984114794538bb85bb92134783275342          ",
    "         233356675258951699988841227995539ba46a96213258436333           ",
    "         223335546348983489998624248996438a958993243236536332           ",
    "          13344446648995389998354269a95437a96998225336453632            ",
    "           2234456766897589996374279983434899996246348554522            ",
    "           222334556789978999459438997333368999327734886542             ",
    "            12244565789988998379438995232437997148733776542             ",
    "             123556668899999859953899423254598335962446542              ",
    "              22346667889999879964996343246497356952534432              ",
    "              1222555688999999995497354323648566784353242               ",
    "               123355678899999995696473333446786884553233               ",
    "                2234566888999998669568334324799687466322                ",
    "                 22446657789999778957933652467868764522                 ",
    "                  2324245689999689958724773564467754423                 ",
    "                   23344567888899996752598468654664422                  ",
    "                    233556667779999864279954676665422                   ",
    "                     2245455677789985448785657666622                    ",
    "                      223235567778874457586856645323                    ",
    "                       2223355667774657747675534322                     ",
    "                        22234556664575774654433322                      ",
    "                         322243455455465454433322                       ",
    "                           122225555544444433432                        ",
    "                            2222332234444323422                         ",
    "                              2222333444212313                          ",
    "                               2222344443213                            ",
    "                                  2211112                               ",
]

HEART_LEVELS = np.array(
    [[0 if ch == " " else int(ch, 16) for ch in line] for line in HEART_MAP]
)


if __name__ == "__main__":
    main()
