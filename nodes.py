"""ComfyUI 節點：漫畫網點／限定色碼表，以及網點分區用的遮罩（人物、深度、皮膚／頭髮／衣服）。

IMAGE 是 [B, H, W, 3] 0..1 的 float tensor；MASK 是 [B, H, W] 0..1。遮罩批次只有 1 張時套用到每一張圖。
處理本身在 screentone/ 裡（和 Manga Studio 同一份程式），這裡只負責型別轉換與模型位置。
"""
import numpy as np
import torch
from PIL import Image

from .screentone import finish, models, spec, stylize

try:                                                      # ComfyUI 的進度條（不在 ComfyUI 裡就不用）
    from comfy.utils import ProgressBar
except ImportError:                                       # pragma: no cover
    ProgressBar = None


# ---------------------------------------------------------------------------------------- 轉換

def _pil_images(images):
    arr = (images.detach().cpu().clamp(0, 1).numpy() * 255.0 + 0.5).astype(np.uint8)
    return [Image.fromarray(a[..., :3], "RGB") for a in arr]


def _to_image(pils):
    return torch.from_numpy(np.stack([np.asarray(p.convert("RGB"), dtype=np.float32) / 255.0 for p in pils]))


def _pil_mask(mask, index, size):
    """MASK 的第 index 張（批次只有 1 張就用那張）→ PIL L，縮放到 size。"""
    if mask is None:
        return None
    m = mask
    if m.dim() == 2:
        m = m.unsqueeze(0)
    m = m[min(index, m.shape[0] - 1)]
    img = Image.fromarray((m.detach().cpu().clamp(0, 1).numpy() * 255.0 + 0.5).astype(np.uint8), "L")
    return img if img.size == size else img.resize(size, Image.BILINEAR)


def _to_mask(pils):
    return torch.from_numpy(np.stack([np.asarray(p.convert("L"), dtype=np.float32) / 255.0 for p in pils]))


def _widgets(defs):
    return {name: (kind, spec.with_tooltip(name, opts)) for name, kind, opts in defs}


def _progress(total):
    return ProgressBar(total) if ProgressBar else None


def _download_progress():
    bar = {"p": None}

    def cb(done, total):
        if not ProgressBar or not total:
            return
        if bar["p"] is None:
            bar["p"] = ProgressBar(total)
        bar["p"].update_absolute(done, total)
    return cb


def _model_combo(kind, extra=None):
    names = models.choices(kind)
    opts = {"default": names[0], "tooltip": spec.TOOLTIPS["model"] + "\n" + models.where(names[0])}
    if extra:
        opts.update(extra)
    return (names, opts)


# ---------------------------------------------------------------------------------------- 網點

class MangaRegionTone:
    """某一區（人物、背景、遠景、皮膚、頭髮、衣服）的網點：沿用主設定／自己設定／只留線稿／整區塗墨。"""

    DESCRIPTION = "Screentone settings for one region. Connect to the matching *_tone input of Manga Screentone."
    CATEGORY = spec.CATEGORY
    RETURN_TYPES = (spec.REGION_TONE_TYPE,)
    RETURN_NAMES = ("tone",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": _widgets(spec.REGION_WIDGETS)}

    def run(self, **kw):
        return ({k: kw[k] for k, _t, _o in spec.REGION_WIDGETS},)


class MangaScreentone:
    """程序化漫畫網點或限定色碼表；接上遮罩後可以分區上網點。請在最終輸出尺寸使用（先縮放再上網點）。"""

    DESCRIPTION = ("Manga screentone / limited palette post-process (same as Manga Studio). "
                   "Apply at final output size. Turn on 'regions' and connect masks to tone person/background "
                   "(and far / skin / hair / clothes) separately.")
    CATEGORY = spec.CATEGORY
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        optional = {name: ("MASK",) for name in spec.SCREENTONE_MASKS}
        optional.update({name: (spec.REGION_TONE_TYPE,) for name in spec.SCREENTONE_REGION_INPUTS})
        optional["pen_lines"] = ("IMAGE", {"tooltip": spec.TOOLTIPS["pen_lines"]})
        return {"required": dict({"image": ("IMAGE",)}, **_widgets(spec.SCREENTONE_WIDGETS)), "optional": optional}

    def run(self, image, person_mask=None, depth_mask=None, skin_mask=None, hair_mask=None, clothes_mask=None,
            pen_lines=None, **kw):
        tones = {name: kw.pop(name + "_tone", None) for name in spec.REGION_NAMES}
        try:
            cfg = finish.normalize_finish(spec.finish_from_widgets(kw, tones))
        except ValueError as err:
            raise ValueError("Manga Screentone 設定不對：%s" % err)
        pils = _pil_images(image)
        pens = _pil_images(pen_lines) if pen_lines is not None else []
        bar = _progress(len(pils))
        out = []
        for i, img in enumerate(pils):
            pen = pens[min(i, len(pens) - 1)].convert("L") if pens else None
            person = _pil_mask(person_mask, i, img.size)
            depth = _pil_mask(depth_mask, i, img.size)
            parts = _parts_labels(img.size, *(_pil_mask(m, i, img.size) for m in (skin_mask, hair_mask, clothes_mask)))
            out.append(finish.apply_finish(img, cfg, person=person, depth=depth, parts=parts, pen=pen))
            if bar:
                bar.update(1)
        return (_to_image(out),)


def _parts_labels(size, skin, hair, clothes):
    """三張遮罩 → 值 0..3 的標籤圖（後面的覆蓋前面的：衣服 → 頭髮 → 皮膚）。都沒有就回 None。"""
    if skin is None and hair is None and clothes is None:
        return None
    lab = Image.new("L", size, 0)
    for value, m in ((3, clothes), (2, hair), (1, skin)):
        if m is not None:
            lab.paste(value, mask=m.point(lambda v: 255 if v >= 128 else 0))
    return lab


class MangaStyleFilter:
    """畫風濾鏡（不用 AI）：純線稿、賽璐璐、鉛筆、復古印刷、水彩、水墨、木刻、孔版、像素、點陣、點描、排線、普普風。接在 Manga Screentone 之前。"""

    DESCRIPTION = ("Fixed style filter (no AI): line art, cel shading, pencil sketch, retro print, watercolor, ink wash, "
                   "woodcut, risograph, pixel art, dither, stipple, cross-hatching, pop art. "
                   "Use before Manga Screentone. Same filters as Manga Studio.")
    CATEGORY = spec.CATEGORY
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict({"image": ("IMAGE",)}, **_widgets(spec.STYLE_FILTER_WIDGETS))}

    def run(self, image, **kw):
        st = stylize.normalize_style(spec.style_from_widgets(kw))
        return (_to_image([stylize.apply_filter(img, st) for img in _pil_images(image)]),)


class MangaPaperTexture:
    """紙材（新聞紙、和紙、水彩紙、泛黃舊紙）與最後描線。接在 Manga Screentone 之後。"""

    DESCRIPTION = ("Paper texture (newsprint, washi, watercolor, aged) and optional ink outlines. "
                   "Use after Manga Screentone; connect the pre-tone image to line_source for clean outlines.")
    CATEGORY = spec.CATEGORY
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict({"image": ("IMAGE",)}, **_widgets(spec.PAPER_WIDGETS)),
                "optional": {"line_source": ("IMAGE", {"tooltip": "描線從這張圖抓（通常接網點之前的圖）；沒接就用輸入圖。"
                                                                  " / Outlines are taken from this image."})}}

    def run(self, image, line_source=None, **kw):
        st = stylize.normalize_style(dict(spec.style_from_widgets(kw), filter="none"))
        imgs = _pil_images(image)
        srcs = _pil_images(line_source) if line_source is not None else imgs
        out = []
        for i, img in enumerate(imgs):
            src = srcs[min(i, len(srcs) - 1)]
            if src.size != img.size:
                src = src.resize(img.size, Image.LANCZOS)
            out.append(stylize.apply_paper(stylize.apply_outline(img, src, st), st))
        return (_to_image(out),)


# ---------------------------------------------------------------------------------------- 遮罩

class MangaPersonMask:
    """動漫人物去背遮罩（SkyTNT anime-segmentation ISNet）。白＝人物。"""

    DESCRIPTION = "Anime person mask (SkyTNT anime-segmentation ISNet, Apache-2.0). Model goes to this pack's models/anime_seg/."
    CATEGORY = spec.CATEGORY
    RETURN_TYPES = ("MASK",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "model": _model_combo("person"),
                             "auto_download": ("BOOLEAN", spec.with_tooltip("auto_download", {"default": True}))}}

    def run(self, image, model, auto_download=True):
        from .screentone import segment
        if not segment.available():
            raise RuntimeError("Manga Person Mask 需要 onnxruntime：pip install onnxruntime（有 NVIDIA 顯卡可以用 onnxruntime-gpu）")
        seg = segment.get(models.ensure(model, auto_download, _download_progress()))
        return (_to_mask([seg.mask(img) for img in _pil_images(image)]),)


class MangaDepthMask:
    """相對深度（Depth Anything V2 Small）。白＝近、黑＝遠，每張各自正規化。"""

    DESCRIPTION = ("Relative depth (Depth Anything V2 Small ONNX, Apache-2.0). White = near. "
                   "Only the Small model is Apache-2.0; Base/Large are CC-BY-NC.")
    CATEGORY = spec.CATEGORY
    RETURN_TYPES = ("MASK",)
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "model": _model_combo("depth"),
                             "auto_download": ("BOOLEAN", spec.with_tooltip("auto_download", {"default": True}))}}

    def run(self, image, model, auto_download=True):
        from .screentone import depth
        if not depth.available():
            raise RuntimeError("Manga Depth Mask 需要 onnxruntime：pip install onnxruntime（或 onnxruntime-gpu）")
        est = depth.get(models.ensure(model, auto_download, _download_progress()))
        return (_to_mask([est.depth(img) for img in _pil_images(image)]),)


class MangaBodyParts:
    """在人物遮罩範圍內依顏色分出皮膚／頭髮／衣服（啟發式，不是語意分割）。有臉框模型會準很多。"""

    DESCRIPTION = ("Split the person into skin / hair / clothes by color clustering (heuristic). "
                   "Optional anime face detector (deepghs, MIT) makes it much more accurate. "
                   "Fix the masks by hand if needed — any MASK source works with Manga Screentone.")
    CATEGORY = spec.CATEGORY
    RETURN_TYPES = ("MASK", "MASK", "MASK", "IMAGE")
    RETURN_NAMES = ("skin_mask", "hair_mask", "clothes_mask", "preview")
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "person_mask": ("MASK",),
                             "use_face_detect": ("BOOLEAN", spec.with_tooltip("use_face_detect", {"default": True})),
                             "face_model": _model_combo("face"),
                             "auto_download": ("BOOLEAN", spec.with_tooltip("auto_download", {"default": True}))}}

    def run(self, image, person_mask, use_face_detect=True, face_model=None, auto_download=True):
        from .screentone import parts
        if not parts.available():
            raise RuntimeError("Manga Body Parts 需要 opencv：pip install opencv-python-headless")
        detector = None
        if use_face_detect:
            from .screentone import face_detect
            if face_detect.available():
                path = models.ensure(face_model or spec.models_of("face")[0], auto_download, _download_progress())
                detector = face_detect.FaceDetector(path, face_detect.DEFAULT_THRESHOLD, face_detect.DEFAULT_IOU)
            else:
                print("[Manga Screentone] 沒有 onnxruntime，皮膚／頭髮／衣服改用不含臉框的做法")
        skins, hairs, clothes, previews = [], [], [], []
        for i, img in enumerate(_pil_images(image)):
            person = _pil_mask(person_mask, i, img.size)
            faces = [f["box"] for f in detector.detect(img)] if detector else None
            lab = parts.split(img, person, faces)
            skins.append(lab.point(lambda v: 255 if v == parts.SKIN else 0))
            hairs.append(lab.point(lambda v: 255 if v == parts.HAIR else 0))
            clothes.append(lab.point(lambda v: 255 if v == parts.CLOTHES else 0))
            previews.append(_preview(img, lab))
        return (_to_mask(skins), _to_mask(hairs), _to_mask(clothes), _to_image(previews))


PART_COLORS = [(0, 0, 0), (255, 196, 160), (120, 70, 30), (60, 110, 220)]


def _preview(img, lab):
    pal = lab.convert("P")
    flat = [c for rgb in PART_COLORS for c in rgb] + [0, 0, 0] * (256 - len(PART_COLORS))
    pal.putpalette(flat)
    return Image.blend(img, pal.convert("RGB"), 0.6)


NODE_CLASS_MAPPINGS = {
    "MangaScreentone": MangaScreentone,
    "MangaRegionTone": MangaRegionTone,
    "MangaStyleFilter": MangaStyleFilter,
    "MangaPaperTexture": MangaPaperTexture,
    "MangaPersonMask": MangaPersonMask,
    "MangaDepthMask": MangaDepthMask,
    "MangaBodyParts": MangaBodyParts,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MangaScreentone": "Manga Screentone (漫畫網點)",
    "MangaRegionTone": "Manga Region Tone (分區網點)",
    "MangaStyleFilter": "Manga Style Filter (畫風濾鏡)",
    "MangaPaperTexture": "Manga Paper Texture (紙材／描線)",
    "MangaPersonMask": "Manga Person Mask (人物遮罩)",
    "MangaDepthMask": "Manga Depth Mask (深度)",
    "MangaBodyParts": "Manga Body Parts (皮膚／頭髮／衣服)",
}
