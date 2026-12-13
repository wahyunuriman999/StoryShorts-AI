"""Original painted twilight backdrops for the lantern stage."""

import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def paint(name, output):
    rng = random.Random(75)
    r = rng.randint
    ocean = name in ("dermaga", "kapal", "laut")
    inside = name == "bengkel"
    colors = ["#111838", "#302753", "#ae6167", "#ffb073", "#352846", "#151833"]
    if inside:
        colors = ["#211528", "#502435", "#994536", "#fb9950", "#593042", "#191733"]
    stops = [0, 840, 1190, 1440, 1860, 2800]
    palette = np.array([list(bytes.fromhex(c[1:])) for c in colors])
    gradient = np.array(
        [np.interp(range(2800), stops, x) for x in palette.T], dtype="uint8"
    ).T
    im = Image.fromarray(np.repeat(gradient[:, None, :], 2400, axis=1))
    d = ImageDraw.Draw(im)

    def box(x, y, w, h, c):
        d.rectangle((x, y, x + w, y + h), "#" + c)

    def dot(x, y, a, c):
        d.ellipse((x - a, y - a, x + a, y + a), "#" + c)

    def line(x, y, u, v, w, c):
        d.line((x, y, u, v), "#" + c, w)

    def bulb(x, y, a):
        dot(x, y, a + 8, "a24b3e")
        dot(x, y, a, "fd9e40")
        dot(x, y + 2, a * 0.72, "ffe289")
        box(x - a * 0.41, y - a - 8, a * 0.82, 10, "572335")

    for _ in range(550):
        dot(r(0, 2400), r(0, 1190), r(1, 3), "ffeaac")
    dot(1455, 842, 108, "ffe4ac")
    for _ in range(18):
        x = r(0, 2400)
        y = r(790, 1330)
        box(x, y, r(35, 255), r(2, 6), "ed9e83")
    for x in range(0, 2400, 74):
        ht = r(38, 250)
        box(x, 1470 - ht, 77, ht, "513758")
        for j in range(10):
            box(x + r(3, 59), 1473 - r(6, ht), 6, 5, "ee9672")
    if ocean:
        box(0, 1470, 2400, 1330, "33436a")
        for _ in range(1050):
            x = r(0, 2400)
            y = r(1470, 1850)
            box(
                x,
                y,
                r(4, 70),
                r(1, 4),
                rng.choice(
                    [
                        "606288",
                        "252f54",
                        "465984",
                        "faad6b" if abs(x - 1440) < 90 else "455281",
                    ]
                ),
            )
        if name == "laut":
            for i in range(12):
                box(
                    0,
                    1472 + i * 120,
                    2400,
                    120,
                    "%02x%02x%02x" % (52 - 3 * i, 66 - 3 * i, 111 - 4 * i),
                )
            for _ in range(4200):
                x = r(0, 2400)
                y = r(1480, 2800)
                col = rng.choice(
                    [
                        "41406b",
                        "605788",
                        "192848",
                        "f99856"
                        if abs(x - 1440) < 48 + 0.088 * (y - 1480)
                        else "42577d",
                    ]
                )
                box(x, y, r(4, 51), r(1, 6), col)
            output.write_bytes(im.filter(ImageFilter.GaussianBlur(2.6)).tobytes())
            return
        for x in range(0, 2400, 360):
            box(x, 1665, 32, 208, "201d39")
            box(x, 1659, 32, 10, "b66a53")
        for y in [1704, 1761]:
            box(0, y, 2400, 12, "2d2439")
        if name == "kapal":
            for x in [20, 600, 1640, 2270]:
                box(x, 0, 116, 1860, "102039")
                box(x, 0, 12, 1860, "bd754f")
            box(0, 0, 2400, 634, "16213e")
            box(0, 622, 2400, 43, "834646")
            box(0, 1660, 2400, 155, "17223b")
            for x in range(0, 2400, 125):
                dot(x, 1690, 6, "ffe7ac")
    else:
        for side in (-1, 1):
            for j in range(6):
                x = 1200 + side * (105 + j * 182) - (183 if side < 0 else 0)
                y = 1260 - j * 125 + r(-40, 10)
                box(x, y, 184, 1850 - y, "482336" if j % 2 else "302439")
                box(x - 12, y - 8, 209, 39, "1c1932")
                for k in range(3):
                    box(x + 22 + 51 * k, y + 80, 38, 230, "dd6842")
                    box(x + 22 + 51 * k, y + 86, 38, 150, "ffb453")
                    box(x + 22 + 51 * k, y + 126, 38, 7, "793047")
                if name == "pasar":
                    for k in range(6):
                        c = "bf3d37" if k % 2 else "ffba72"
                        box(x + 31 * k, y + 320, 31, 87, c)
                        dot(x + 31 * k + 15, y + 405, 15, c)
                    for k in range(48):
                        dot(
                            x + r(2, 176),
                            r(1660, 1780),
                            r(9, 18),
                            rng.choice(["cc4535", "efa33a", "637f50"]),
                        )
                bulb(x + 11, y + 56, 23)
        if inside:
            box(0, 0, 2400, 1840, "51283b")
            for x in range(0, 2400, 82):
                box(x, 0, 3, 1840, "2e1c33")
            for y in (640, 1000, 1370, 1740):
                for x in range(0, 2400, 103):
                    ht = r(76, 205)
                    box(x, y - ht, 79, ht, "a04937")
                    box(x - 4, y - ht, 88, 12, "ffae5d")
                    box(x + 15, y - ht + 38, 50, 30, "ffc170")
                box(0, y, 2400, 26, "381a29")
                box(0, y, 2400, 7, "c3603b")
            box(947, 763, 506, 755, "201e3f")
            for x in range(968, 1448, 120):
                for y in range(784, 1490, 180):
                    box(x, y, 105, 159, "60517c" if y < 1050 else "e27d57")
            for x in [756, 1560, 1770]:
                line(x, 0, x, 932, 8, "25172a")
                bulb(x, 942, 79)
    for j in range(13):
        y = 1830 + j * 81
        box(
            0,
            y,
            2400,
            79,
            ("463049" if j % 2 else "483045")
            if not ocean
            else ("252341" if j % 2 else "2d2945"),
        )
        box(0, y, 2400, 3, "9d574a" if not ocean else "5d4660")
        for k in range(61):
            box(
                r(0, 2400),
                y + r(4, 78),
                r(6, 102),
                2,
                "593750" if not ocean else "393150",
            )
    if name != "kapal":
        for i in range(32):
            x = i * 80
            y = int(740 - 0.00047 * (x - 1200) ** 2)
            line(x, y, x + 80, int(740 - 0.00047 * (x + 80 - 1200) ** 2), 5, "271934")
            if i % 2 == 0:
                bulb(x, y + 18, 14)
    im = im.filter(ImageFilter.GaussianBlur(3.6))
    output.write_bytes(im.tobytes())
