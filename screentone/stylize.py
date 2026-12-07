"""畫風濾鏡（固定濾鏡，不用 AI）：純線稿、賽璐璐平塗、鉛筆素描、復古印刷，加上描邊與紙材。

和網點一樣是「同一組參數、每一格結果一致」的處理，只用 Pillow（t2c 核心不依賴 numpy）。
順序（見 finish.apply_finish）：畫風濾鏡 → 網點／限定色碼 → 描邊 → 紙材。

  lineart      純線稿：差分高斯（DoG）抽出墨線，keep_shading 決定留多少原本的明暗（0＝純線稿；
               0.3–0.5 再接網點模式＝「線稿＋淡網點」的傳統漫畫）
  cel          賽璐璐平塗：先保邊平滑，再收成 colors 種顏色，最後描上墨線
  pencil       鉛筆素描：柔和的灰階線條＋排線陰影，石墨灰色
  retro_print  復古印刷：色版錯位（misregister）＋輕微減色，像老漫畫雜誌的套色不準
紙材 paper：newsprint（新聞紙）、washi（和紙纖維）、watercolor（水彩紙暈染）、aged（泛黃舊紙），
用「相乘」疊在最後，留白處最明顯。紙紋用固定亂數產生，每次都一樣。
"""
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageFilter, ImageOps

FILTERS = ("none", "lineart", "cel", "pencil", "retro_print")
PAPERS = ("none", "newsprint", "washi", "watercolor", "aged")


def default_style():
    return {
        "filter": "none",
        "strength": 1.0,        # 濾鏡結果和輸入的混合（0..1）
        "edge": 0.5,            # 線條靈敏度（0..1，越大抓到越多細線）
        "line_width": 1,        # 線寬（1..4）
        "keep_shading": 0.0,    # 純線稿：保留原本明暗的比例（0..1）
        "colors": 10,           # 賽璐璐：顏色數（3..24）
        "smooth": 2,            # 賽璐璐：平滑程度（0..6）
        "misregister": 3,       # 復古印刷：色版錯位（像素，0..10）
        "outline": False,       # 最後再描一次墨線（任何模式都能用，平塗／色表常用）
        "paper": "none",
        "paper_strength": 0.5,
    }


def _clamp(raw, lo, hi, default, label, integer=False):
    if raw is None or raw == "":
        return default
    try:
        v = float(raw)
    except (TypeError, ValueError):
        raise ValueError("finish.style.%s 要是數字（收到 %r）" % (label, raw))
    v = min(max(v, lo), hi)
    return int(round(v)) if integer else round(v, 3)


def normalize_style(raw):
    base = default_style()
    if not raw:
        return base
    if not isinstance(raw, dict):
        raise ValueError("finish.style 要是物件")
    filt = str(raw.get("filter") or "none").strip().lower()
    if filt not in FILTERS:
        raise ValueError("finish.style.filter 只能是 %s（收到 %r）" % ("、".join(FILTERS), raw.get("filter")))
    paper = str(raw.get("paper") or "none").strip().lower()
    if paper not in PAPERS:
        raise ValueError("finish.style.paper 只能是 %s（收到 %r）" % ("、".join(PAPERS), raw.get("paper")))
    return {
        "filter": filt,
        "strength": _clamp(raw.get("strength"), 0.0, 1.0, base["strength"], "strength"),
        "edge": _clamp(raw.get("edge"), 0.0, 1.0, base["edge"], "edge"),
        "line_width": _clamp(raw.get("line_width"), 1, 4, base["line_width"], "line_width", integer=True),
        "keep_shading": _clamp(raw.get("keep_shading"), 0.0, 1.0, base["keep_shading"], "keep_shading"),
        "colors": _clamp(raw.get("colors"), 3, 24, base["colors"], "colors", integer=True),
        "smooth": _clamp(raw.get("smooth"), 0, 6, base["smooth"], "smooth", integer=True),
        "misregister": _clamp(raw.get("misregister"), 0, 10, base["misregister"], "misregister", integer=True),
        "outline": bool(raw.get("outline", False)),
        "paper": paper,
        "paper_strength": _clamp(raw.get("paper_strength"), 0.0, 1.0, base["paper_strength"], "paper_strength"),
    }


def active(style):
    return style["filter"] != "none" or style["outline"] or style["paper"] != "none"


# ---------------------------------------------------------------------------------------- 線條

def _scale(size):
    """依圖的大小調整模糊半徑（以長邊 1000 px 為基準）。"""
    return max(0.6, max(size) / 1000.0)


def line_map(rgb, edge=0.5, width=1, soft=False):
    """DoG 線條：回傳 L 圖，255＝紙、0＝墨。soft=True 時保留濃淡（鉛筆用），否則二值化。"""
    gray = rgb.convert("L")
    s = _scale(gray.size)
    g1 = gray.filter(ImageFilter.GaussianBlur(0.8 * s))
    g2 = gray.filter(ImageFilter.GaussianBlur(1.6 * s))
    diff = ImageChops.subtract(g2, g1)                  # 細的暗線：周圍比線本身亮 → 正值
    gain = 3.0 + 22.0 * float(edge)                     # 靈敏度：越大越多細線
    if soft:
        lines = diff.point(lambda v: max(0, 255 - int(v * gain)))
    else:
        cut = max(1, int(round(14 - 12 * float(edge))))   # edge 0.5 → 約 8
        lines = diff.point(lambda v: 0 if v * (gain / 10.0) >= cut else 255)
    if width > 1:
        lines = lines.filter(ImageFilter.MinFilter(2 * (width - 1) + 1))
    return lines


def _solid_blacks(rgb, level=24):
    return rgb.convert("L").point(lambda v: 0 if v < level else 255)


# ---------------------------------------------------------------------------------------- 濾鏡

def _lineart(rgb, st):
    lines = line_map(rgb, st["edge"], st["line_width"])
    ink = ImageChops.darker(lines, _solid_blacks(rgb))
    k = float(st["keep_shading"])
    if k > 0:
        shade = rgb.convert("L").point(lambda v: int(255 - (255 - v) * k))
        ink = ImageChops.multiply(ink, shade)
    return ink.convert("RGB")


def _cel(rgb, st):
    """平滑與減色在半尺寸做（快很多），色塊放大回來後再描上全尺寸的墨線。"""
    w, h = rgb.size
    small = rgb.resize((max(1, w // 2), max(1, h // 2)), Image.BILINEAR)
    for _ in range(int(st["smooth"])):
        small = small.filter(ImageFilter.MedianFilter(3)).filter(ImageFilter.ModeFilter(3))
    flat = small.quantize(colors=int(st["colors"]), method=Image.Quantize.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE)
    flat = flat.convert("RGB").resize((w, h), Image.NEAREST).filter(ImageFilter.ModeFilter(3))
    lines = line_map(rgb, st["edge"], st["line_width"])
    return ImageChops.multiply(flat, lines.convert("RGB"))


def _pencil(rgb, st):
    gray = ImageOps.autocontrast(rgb.convert("L"), cutoff=1)
    lines = line_map(rgb, min(1.0, st["edge"] + 0.3), st["line_width"], soft=True)
    shade = gray.point(lambda v: int(95 + v * 160 / 255.0))       # 陰影壓淡，紙面不會太灰
    hatch = _hatch_layer(gray)
    out = ImageChops.multiply(ImageChops.multiply(lines, shade), hatch)
    graphite = ImageOps.colorize(out, black=(58, 58, 64), white=(250, 249, 245))
    return graphite


def _hatch_layer(gray):
    """暗的地方疊斜向排線（越暗越密：中暗一層、很暗再加反方向一層）。"""
    from PIL import ImageDraw
    w, h = gray.size
    step = max(3, int(round(5 * _scale(gray.size))))
    diag = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(diag)
    for k in range(-h, w, step):
        d.line((k, 0, k + h, h), fill=150)
    cross = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(cross)
    for k in range(0, w + h, step):
        d.line((k, 0, k - h, h), fill=150)
    white = Image.new("L", (w, h), 255)
    out = Image.composite(diag, white, gray.point(lambda v: 255 if v < 115 else 0))
    return Image.composite(ImageChops.multiply(out, cross), out, gray.point(lambda v: 255 if v < 60 else 0))


def _retro_print(rgb, st):
    r, g, b = ImageOps.posterize(rgb, 5).split()
    d = int(st["misregister"])
    if d:
        r = ImageChops.offset(r, d, 0)
        b = ImageChops.offset(b, -d // 2 or -1, d // 2)
    out = Image.merge("RGB", (r, g, b))
    out = ImageOps.autocontrast(out, cutoff=1)
    warm = Image.new("RGB", out.size, (246, 236, 214))
    return ImageChops.multiply(out, warm)


FILTER_FUNCS = {"lineart": _lineart, "cel": _cel, "pencil": _pencil, "retro_print": _retro_print}


def apply_filter(rgb, style):
    """畫風濾鏡（在網點／色表之前）。filter 是 none 就原樣回傳。"""
    if style["filter"] == "none":
        return rgb
    out = FILTER_FUNCS[style["filter"]](rgb, style)
    k = float(style["strength"])
    return out if k >= 1.0 else Image.blend(rgb, out, k)


def apply_outline(result, source, style):
    """在最後結果上描墨線（線條從濾鏡前的圖抓，才不會被網點干擾）。"""
    if not style["outline"]:
        return result
    lines = line_map(source, style["edge"], style["line_width"])
    return ImageChops.multiply(result, lines.convert(result.mode) if result.mode != "L" else lines)


# ---------------------------------------------------------------------------------------- 紙材

def _noise(size, seed, sigma=1.0):
    rnd = random.Random(seed)
    w, h = size
    return Image.frombytes("L", size, rnd.randbytes(w * h)).filter(ImageFilter.GaussianBlur(sigma))


@lru_cache(maxsize=16)
def _paper_tile(kind):
    """512×512 的紙紋（RGB，接近白）。固定 seed，所以每次一樣。"""
    n = 512
    if kind == "newsprint":
        base = Image.new("RGB", (n, n), (238, 232, 218))
        grain = _noise((n, n), 11, 0.6).point(lambda v: 225 + (v - 128) // 6)
        return ImageChops.multiply(base, Image.merge("RGB", (grain, grain, grain)).point(lambda v: min(255, v + 30)))
    if kind == "washi":
        base = Image.new("RGB", (n, n), (246, 241, 228))
        fib = Image.new("L", (n, n), 255)
        rnd = random.Random(23)
        from PIL import ImageDraw
        d = ImageDraw.Draw(fib)
        for _ in range(260):
            x, y = rnd.randrange(n), rnd.randrange(n)
            length = rnd.randrange(20, 90)
            dx, dy = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
            d.line((x, y, x + dx * length, y + dy * length), fill=rnd.randrange(205, 235), width=1)
        fib = fib.filter(ImageFilter.GaussianBlur(0.7))
        grain = _noise((n, n), 29, 1.2).point(lambda v: 240 + (v - 128) // 10)
        mix = ImageChops.multiply(fib, grain)
        return ImageChops.multiply(base, Image.merge("RGB", (mix, mix, mix)).point(lambda v: min(255, v + 12)))
    if kind == "watercolor":
        blot = _noise((n // 16, n // 16), 37, 0.0).resize((n, n), Image.BICUBIC).filter(ImageFilter.GaussianBlur(18))
        blot = ImageOps.autocontrast(blot).point(lambda v: 212 + v * 43 // 255)
        grain = _noise((n, n), 41, 0.9).point(lambda v: 238 + (v - 128) // 6)
        mix = ImageChops.multiply(blot, grain).point(lambda v: min(255, v + 8))
        return Image.merge("RGB", (mix, mix.point(lambda v: max(0, v - 2)), mix.point(lambda v: max(0, v - 6))))
    if kind == "aged":
        base = Image.new("RGB", (n, n), (240, 226, 196))
        spots = _noise((n // 8, n // 8), 53, 0.0).resize((n, n), Image.BICUBIC).filter(ImageFilter.GaussianBlur(10))
        spots = ImageOps.autocontrast(spots).point(lambda v: 228 + v * 27 // 255)
        return ImageChops.multiply(base, Image.merge("RGB", (spots, spots, spots)).point(lambda v: min(255, v + 10)))
    return Image.new("RGB", (n, n), (255, 255, 255))


def paper_texture(size, kind):
    tile = _paper_tile(kind)
    w, h = size
    out = Image.new("RGB", size)
    for y in range(0, h, tile.height):
        for x in range(0, w, tile.width):
            out.paste(tile, (x, y))
    if kind in ("aged", "watercolor"):
        out = _vignette(out, 0.12 if kind == "aged" else 0.06)
    return out


def _vignette(img, amount):
    w, h = img.size
    small = Image.radial_gradient("L").resize((w, h), Image.BILINEAR)     # 中心 0、外圍 255
    mask = small.point(lambda v: 255 - int(v * amount))
    return ImageChops.multiply(img, Image.merge("RGB", (mask, mask, mask)))


def apply_paper(result, style):
    if style["paper"] == "none" or style["paper_strength"] <= 0:
        return result
    mode = result.mode
    rgb = result.convert("RGB")
    tex = paper_texture(rgb.size, style["paper"])
    k = float(style["paper_strength"])
    if k < 1.0:
        tex = Image.blend(Image.new("RGB", rgb.size, (255, 255, 255)), tex, k)
    out = ImageChops.multiply(rgb, tex)
    return out if mode == "RGB" else out.convert(mode)
