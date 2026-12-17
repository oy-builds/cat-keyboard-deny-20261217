#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Pure-stdlib 1024x1024 PNG renderer. One frame: an orange cat sitting on a
keyboard, one paw still planted on ENTER, the other raised in denial,
wide innocent eyes, and the gibberish it typed glowing on the monitor.
"""
import math, os, struct, zlib

W = H = 1024
buf = bytearray(W * H * 3)

# palette
INK    = (38, 32, 54)
BG_T   = (24, 28, 66)
BG_B   = (58, 44, 96)
GLOW   = (150, 235, 240)
SCREEN = (205, 250, 248)
SCREEN2= (160, 228, 235)
MON    = (44, 48, 78)
DESK   = (92, 58, 74)
KEY    = (240, 238, 250)
KEY_SH = (178, 174, 205)
CAT    = (250, 158, 62)
CAT_D  = (222, 110, 38)
CAT_L  = (255, 205, 140)
CREAM  = (255, 244, 224)
PINK   = (248, 130, 150)
RED    = (232, 62, 78)
GREEN  = (70, 200, 130)
YELLOW = (255, 214, 80)
WHITE  = (255, 255, 255)

def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i+3] = bytes(c)

def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            buf[i+k] = int(buf[i+k] * (1 - a) + c[k] * a)

def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    y0, y1 = max(0, int(y0)), min(H, int(y1))
    row = bytes(c) * max(0, x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        buf[i:i+len(row)] = row

def rrect(x0, y0, x1, y1, r, c, outline=None, ow=6):
    # span-fill rows (fast); outline drawn as a slightly larger rrect behind
    if outline:
        _rrect_span(x0, y0, x1, y1, r, outline)
        _rrect_span(x0+ow, y0+ow, x1-ow, y1-ow, max(2, r-ow), c)
    else:
        _rrect_span(x0, y0, x1, y1, r, c)

def _rrect_span(x0, y0, x1, y1, r, c):
    for y in range(int(y0), int(y1)):
        dy = max(y0 + r - y, 0, y - (y1 - r - 1))
        inset = r - math.sqrt(max(0, r*r - dy*dy)) if dy else 0
        rect(x0 + inset, y, x1 - inset, y + 1, c)

def ellipse(cx, cy, rx, ry, c, outline=None, ow=7):
    if outline:
        _ellipse_span(cx, cy, rx, ry, outline)
        _ellipse_span(cx, cy, max(1, rx-ow), max(1, ry-ow), c)
    else:
        _ellipse_span(cx, cy, rx, ry, c)

def _ellipse_span(cx, cy, rx, ry, c):
    for y in range(int(cy-ry), int(cy+ry+1)):
        t = 1 - ((y-cy)/ry)**2
        if t >= 0:
            dx = rx * math.sqrt(t)
            rect(cx-dx, y, cx+dx+1, y+1, c)

def circle(cx, cy, r, c, outline=None, ow=6):
    ellipse(cx, cy, r, r, c, outline, ow)

def poly(pts, c, outline=None, ow=6):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys))+1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            rect(nodes[i], y, nodes[i+1]+1, y+1, c)
    if outline:
        for i in range(len(pts)):
            line(pts[i][0], pts[i][1], pts[(i+1) % len(pts)][0],
                 pts[(i+1) % len(pts)][1], ow, outline)

def line(x0, y0, x1, y1, w, c):
    steps = max(2, int(math.hypot(x1-x0, y1-y0) * 2))
    r = w / 2
    for s in range(steps+1):
        t = s / steps
        cx, cy = x0 + (x1-x0)*t, y0 + (y1-y0)*t
        for y in range(int(cy-r), int(cy+r+1)):
            for x in range(int(cx-r), int(cx+r+1)):
                if (x-cx)**2 + (y-cy)**2 <= r*r:
                    px(x, y, c)

def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = 220
    prev = None
    for s in range(steps+1):
        a = math.radians(a0 + (a1-a0)*s/steps)
        p = (cx + rx*math.cos(a), cy + ry*math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p

# 5x7 bitmap font, rows top->bottom, '#' = ink
FONT = {
'A':".###./#...#/#...#/#####/#...#/#...#/#...#",
'B':"####./#...#/#...#/####./#...#/#...#/####.",
'C':".####/#..../#..../#..../#..../#..../.####",
'D':"####./#...#/#...#/#...#/#...#/#...#/####.",
'E':"#####/#..../#..../####./#..../#..../#####",
'F':"#####/#..../#..../####./#..../#..../#....",
'G':".####/#..../#..../#.###/#...#/#...#/.###.",
'H':"#...#/#...#/#...#/#####/#...#/#...#/#...#",
'I':".###./..#../..#../..#../..#../..#../.###.",
'J':"..###/...#./...#./...#./...#./#..#./.##..",
'K':"#...#/#..#./#.#../##.../#.#../#..#./#...#",
'L':"#..../#..../#..../#..../#..../#..../#####",
'M':"#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
'N':"#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
'O':".###./#...#/#...#/#...#/#...#/#...#/.###.",
'P':"####./#...#/#...#/####./#..../#..../#....",
'Q':".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
'R':"####./#...#/#...#/####./#.#../#..#./#...#",
'S':".####/#..../#..../.###./....#/....#/####.",
'T':"#####/..#../..#../..#../..#../..#../..#..",
'U':"#...#/#...#/#...#/#...#/#...#/#...#/.###.",
'V':"#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
'W':"#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
'X':"#...#/.#.#./..#../..#../..#../.#.#./#...#",
'Y':"#...#/#...#/.#.#./..#../..#../..#../..#..",
'Z':"#####/....#/...#./..#../.#.../#..../#####",
'0':".###./#..##/#.#.#/##..#/#...#/#...#/.###.",
'1':"..#../.##../..#../..#../..#../..#../.###.",
'2':".###./#...#/....#/...#./..#../.#.../#####",
'3':"#####/...#./..#../...#./....#/#...#/.###.",
'4':"...#./..##./.#.#./#..#/#####/...#./...#.",
'5':"#####/#..../####./....#/....#/#...#/.###.",
'6':".###./#..../#..../####./#...#/#...#/.###.",
'7':"#####/....#/...#./..#../..#../..#../..#..",
'8':".###./#...#/#...#/.###./#...#/#...#/.###.",
'9':".###./#...#/#...#/.####/....#/....#/.###.",
'!':"..#../..#../..#../..#../..#../...../..#..",
'?':".###./#...#/....#/...#./..#../...../..#..",
';':"...../..#../..#../...../..#../..#../.#...",
':':"...../..#../..#../...../..#../..#../.....",
',':"...../...../...../...../..#../..#../.#...",
'.':"...../...../...../...../...../...../..#..",
"'":"..#../..#../.#.../...../...../...../.....",
'-':"...../...../...../#####/...../...../.....",
'[':".###./.#.../.#.../.#.../.#.../.#.../.###.",
']':".###./...#./...#./...#./...#./...#./.###.",
'=':"...../...../#####/...../#####/...../.....",
'/':"....#/....#/...#./..#../.#.../#..../#....",
' ':"...../...../...../...../...../...../.....",
}

def text(s, x, y, scale, c, spacing=1):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split('/')
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == '#':
                    rect(cx+rx*scale, y+ry*scale, cx+(rx+1)*scale, y+(ry+1)*scale, c)
        cx += (5 + spacing) * scale
    return cx - x

def text_w(s, scale, spacing=1):
    return len(s) * (5 + spacing) * scale - spacing * scale

def text_c(s, cx, y, scale, c, spacing=1):
    text(s, cx - text_w(s, scale, spacing)//2, y, scale, c, spacing)

# ---------------- scene ----------------
def draw():
    # background gradient + glow behind monitor
    for y in range(H):
        t = y / H
        c = tuple(int(BG_T[i] + (BG_B[i]-BG_T[i])*t) for i in range(3))
        rect(0, y, W, y+1, c)
    ellipse(512, 300, 520, 330, (70, 90, 140))
    ellipse(512, 300, 430, 265, (92, 120, 165))

    # desk
    rect(0, 800, W, H, DESK)
    rect(0, 800, W, 822, (120, 80, 96))

    # monitor
    rrect(72, 46, 952, 512, 34, MON, INK, 8)
    rrect(104, 78, 920, 462, 18, SCREEN, INK, 5)
    rect(104, 78, 920, 140, SCREEN2)
    circle(150, 109, 15, RED, INK, 4)
    circle(200, 109, 15, YELLOW, INK, 4)
    circle(250, 109, 15, GREEN, INK, 4)
    text("EMAIL TO: BOSS", 292, 88, 6, INK)
    # gibberish the cat typed, big and legible
    text("ASDFGHJKL;;;;", 140, 162, 8, (30, 90, 120))
    text("QQQQWWWWEEEEE", 140, 238, 8, (30, 90, 120))
    text("ZXCVBNM,,,,,,", 140, 314, 8, (30, 90, 120))
    # twist: the gibberish already went to the boss
    rrect(132, 378, 392, 434, 14, RED, INK, 5)
    text_c("SENT!", 262, 388, 7, WHITE)
    # pink paw-print stamp on the screen glass, top right
    ellipse(848, 208, 34, 27, PINK)
    for tx, ty in [(806, 168), (838, 156), (872, 160), (896, 182)]:
        circle(tx, ty, 14, PINK)
    # monitor stand (mostly hidden behind cat)
    poly([(462, 512), (562, 512), (600, 586), (424, 586)], MON, INK, 6)

    # keyboard: perspective slab across the bottom
    poly([(28, 1006), (996, 1006), (920, 640), (104, 640)], (52, 50, 84), INK, 8)
    # key rows in perspective
    rows = [(664, 706, 150, 874), (722, 772, 128, 896), (788, 848, 104, 920),
            (864, 934, 78, 946)]
    letters = ["QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,./", ""]
    for ri, (y0, y1, x0, x1) in enumerate(rows):
        n = 10 if ri < 3 else 7
        kw = (x1 - x0) / n
        for i in range(n):
            kx0 = x0 + i*kw + 5; kx1 = x0 + (i+1)*kw - 5
            pressed = (ri == 2 and i in (3, 4, 5))  # under the cat
            rrect(kx0, y0 + (4 if pressed else 0), kx1, y1, 9,
                  KEY_SH if pressed else KEY, INK, 4)
            if ri < 3:
                text_c(letters[ri][i], int((kx0+kx1)/2), y0 + 8, 4, INK)
    # giant red ENTER key, bottom right, paw planted on its left half
    rrect(716, 852, 964, 948, 12, RED, INK, 6)
    text_c("ENTER", 898, 864, 4, WHITE)
    # spacebar
    rrect(300, 948, 724, 994, 12, KEY, INK, 5)

    # tail curling round the left, tip on the spacebar
    arc(300, 880, 215, 95, 130, 330, 52, INK)
    arc(300, 880, 215, 95, 130, 330, 40, CAT)
    for tx, ty, dx, dy in [(104, 856, 30, 22), (122, 912, 34, 10)]:
        line(tx, ty, tx+dx, ty+dy, 11, CAT_D)

    # cat body sitting ON the keyboard, centre
    ellipse(500, 800, 215, 185, CAT, INK, 9)
    ellipse(500, 845, 130, 120, CREAM)          # belly
    # haunches / feet on keys
    ellipse(338, 938, 82, 46, CAT, INK, 8)
    ellipse(664, 938, 82, 46, CAT, INK, 8)
    for fx in (312, 352, 640, 680):
        line(fx, 916, fx, 952, 7, INK)
    # body stripes
    for sx, sy in [(360, 720), (350, 780), (645, 720), (655, 780)]:
        line(sx, sy, sx + (46 if sx < 500 else -46), sy + 14, 13, CAT_D)

    # raised denying paw (viewer left): arm up, pads out, clear of the bubble
    line(352, 812, 284, 690, 82, INK)
    line(352, 812, 284, 690, 68, CAT)
    circle(272, 668, 60, CAT, INK, 8)
    ellipse(272, 678, 29, 23, PINK)             # main pad
    for tx, ty in [(230, 626), (262, 614), (296, 618), (320, 640)]:
        circle(tx, ty, 15, PINK, INK, 4)        # toe beans

    # guilty paw planted on ENTER (viewer right)
    line(652, 822, 752, 890, 84, INK)
    line(652, 822, 752, 890, 70, CAT)
    ellipse(764, 904, 58, 42, CAT, INK, 8)
    for fx in (732, 764, 796):
        line(fx, 872, fx, 914, 7, INK)
    # impact starburst where paw hits ENTER
    for ang in (200, 250, 300, 340, 20, 70, 120, 160):
        a = math.radians(ang)
        line(764 + 66*math.cos(a), 904 + 50*math.sin(a),
             764 + 94*math.cos(a), 904 + 70*math.sin(a), 9, YELLOW)

    # head: big, close-up
    # ears
    poly([(372, 520), (352, 356), (486, 442)], CAT, INK, 9)
    poly([(628, 520), (652, 356), (518, 442)], CAT, INK, 9)
    poly([(392, 486), (382, 402), (452, 448)], PINK)
    poly([(612, 486), (624, 402), (554, 448)], PINK)
    ellipse(502, 560, 205, 178, CAT, INK, 10)
    # forehead stripes
    for sx in (452, 502, 552):
        line(sx, 402, sx, 452, 14, CAT_D)
    # muzzle
    ellipse(502, 648, 118, 72, CREAM)
    # huge innocent eyes, pupils slid sideways toward viewer-left
    for ex in (424, 582):
        ellipse(ex, 548, 52, 62, WHITE, INK, 7)
        circle(ex - 20, 540, 27, INK)
        circle(ex - 29, 528, 10, WHITE)
        circle(ex - 8, 556, 6, WHITE)
    # raised worried brows
    arc(424, 478, 56, 30, 200, 335, 11, INK)
    arc(582, 478, 56, 30, 205, 340, 11, INK)
    # nose + tiny denying 'o' mouth
    poly([(478, 618), (526, 618), (502, 644)], PINK, INK, 5)
    ellipse(502, 676, 20, 26, (120, 50, 60), INK, 6)
    # blush
    ellipse(372, 630, 34, 18, (250, 170, 150))
    ellipse(634, 630, 34, 18, (250, 170, 150))
    # whiskers
    for wy, tilt in [(612, -14), (642, 2), (672, 18)]:
        line(412, wy, 316, wy + tilt, 6, WHITE)
        line(594, wy, 712, wy + tilt, 6, WHITE)

    # tilted halo: innocence, allegedly
    arc(502, 336, 118, 30, 0, 360, 20, INK)
    arc(502, 336, 118, 30, 0, 360, 12, YELLOW)

    # speech bubble: the denial, clear of head and raised paw
    rrect(26, 436, 292, 552, 38, WHITE, INK, 7)
    poly([(268, 520), (356, 566), (252, 548)], WHITE)
    line(268, 520, 356, 566, 7, INK)
    line(252, 548, 356, 566, 7, INK)
    text_c("WASN'T", 159, 456, 6, INK)
    text_c("ME!", 159, 500, 6, RED)

    # sweat drop + startle marks, clear of the head
    poly([(812, 452), (778, 522), (846, 522)], GLOW, INK, 6)
    circle(812, 522, 34, GLOW, INK, 6)
    for x0, y0, x1, y1 in [(756, 392, 792, 340), (820, 420, 876, 386),
                           (716, 372, 724, 310)]:
        line(x0, y0, x1, y1, 12, YELLOW)

def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y*W*3:(y+1)*W*3]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

if __name__ == "__main__":
    draw()
    out = "/output/entry.png" if os.path.isdir("/output") else "output/entry.png"
    n = write_png(out)
    print(f"wrote {out} {W}x{H} {n} bytes")
