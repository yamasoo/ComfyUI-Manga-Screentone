# ComfyUI-Manga-Screentone

[繁體中文](README.md) | English | [日本語](README.ja.md)

<p align="center">
  <img src="docs/images/compare_sweep.webp" width="560" alt="Before / after (left: original, right: screentone)">
</p>
<p align="center"><b>Example <code>recipe_bw_manga_full_regions</code>: left = original, right = result</b><br>
Drag the divider yourself on the <a href="https://yamasoo.github.io/ComfyUI-Manga-Screentone/">interactive comparison page</a> (GitHub READMEs can't run scripts, so this is an animation).</p>

<table><tr>
  <td><img src="docs/images/before.jpg" alt="Original"></td>
  <td><img src="docs/images/after.png" alt="Screentone"></td>
</tr><tr><td align="center">Original</td><td align="center">Result (open it to see actual pixels)</td></tr></table>

Turn images into black-and-white manga screentone (dots / hatching / cross-hatching / Bayer / flat gray) or a limited color palette.
Tones can be applied **per region**: person vs. background, near vs. far background, and skin / hair / clothes inside the person.
Each region can reuse the main settings, use its own style/cell/angle, keep only line art, or be solid ink (e.g. black hair).

Same engine and parameters as the post-processing in [Manga Studio](https://github.com/yamasoo/manga-studio),
which can export its settings as a ComfyUI workflow.

## Quick start: B&W manga with every region (main example)

1. Install the pack plus `onnxruntime` and `opencv-python-headless` (see Install), restart ComfyUI.
2. **Workflow → Browse Templates** → `ComfyUI-Manga-Screentone` → open **`recipe_bw_manga_full_regions`**.
3. Pick your image in **Load Image** (resize to the final output size first) and queue.
   The first run downloads three models into this pack's `models/` folder (see Models).

Result: fine 45° dot screentone; very light tone on people, line art only on the near background, a light flat gray far background, solid black hair, untoned skin, lighter tone on clothes.

| Where | Parameter | Value | Meaning |
|---|---|---|---|
| Manga Screentone | `mode` | screentone | B&W tone |
| | `tone_style` / `tone_cell` / `tone_angle` | dots / 3 / 45 | 3 px, 45° dots |
| | `black_cut` / `white_cut` | 0.22 / 0.78 | darker → solid black, brighter → paper |
| | `regions` / `use_depth` / `use_parts` | all true | split person/background, near/far, skin/hair/clothes |
| | `depth_split` | 0.35 | background below this depth is "far" |
| Region tone: person | `tone` / `lighten` | same / 0.9 | main tone, lightened almost to white |
| Region tone: background | `tone` | lines | line art and solid blacks only |
| Region tone: far | `tone` / style / cell / angle / `lighten` | custom / flat / 3.5 / 75 / 0.55 | light flat gray |
| Region tone: skin | `tone` | lines | no tone |
| Region tone: hair | `tone` | solid | solid ink, highlights kept |
| Region tone: clothes | `tone` / `lighten` | same / 0.5 | lighter main tone |

Tips: change `tone_cell` for coarser/finer dots; lower `black_cut` and `white_cut` if it's too dark; lower the person `lighten` to 0.3–0.5 if people look too white; set hair `tone` to `same` for non-black hair; turn off `use_depth` / `use_parts` to skip those models.

### Second recipe: Ligne Claire 8-color palette

Open **`recipe_ligne_claire_palette`**: flat, clean 8-color European comic look. **No models needed.**
`mode` = palette, `colors` = `#1C1C1C, #2A6F97, #D64933, #E9B44C, #5E8C61, #D9A077, #C8D5B9, #F7F4EA`, `dither` = 0.02, `blend` = 1.

## Nodes

| Node | In → Out | Notes |
|---|---|---|
| **Manga Screentone** | IMAGE (+ optional masks and region tones) → IMAGE | `mode`: screentone / palette / off. Turn on `regions` and connect `person_mask` to tone regions separately; `use_depth` needs `depth_mask`; `use_parts` needs `skin_mask` / `hair_mask` / `clothes_mask` |
| **Manga Region Tone** | → MANGA_REGION_TONE | One region's tone: `same`, `custom`, `lines` (line art and solid blacks only), `solid` (ink, highlights kept), plus `lighten`. Connect to `person_tone`, `background_tone`, `far_tone`, `skin_tone`, `hair_tone`, `clothes_tone` |
| **Manga Style Filter** | IMAGE → IMAGE | Non-AI style filter, used **before** Manga Screentone: `lineart` (with `keep_shading` 0.3–0.5 plus tone = classic line art + tone), `cel` flat cel shading, `pencil` sketch, `retro_print` misregistered print. No models |
| **Manga Paper Texture** | IMAGE (+ line_source) → IMAGE | Used **after** Manga Screentone: paper texture (newsprint, washi, watercolor, aged) and optional ink outlines (connect the pre-tone image to `line_source`). No models |
| **Manga Person Mask** | IMAGE → MASK | SkyTNT anime-segmentation (ISNet). White = person |
| **Manga Depth Mask** | IMAGE → MASK | Depth Anything V2 Small. White = near (normalized per image). Background below `depth_split` counts as far; people never do |
| **Manga Body Parts** | IMAGE + person MASK → 3 MASKs + preview | Color clustering inside the person (heuristic, not semantic segmentation). Much better with the optional face detector |

Any MASK source (SAM, BiRefNet, hand-painted) works with Manga Screentone.

**Important:** screentone cells are measured in pixels. Apply it at the **final output size** (resize first, then tone); resizing afterwards causes moiré.

## Install

1. Search **Manga Screentone** in ComfyUI-Manager, or `git clone https://github.com/yamasoo/ComfyUI-Manga-Screentone` into `ComfyUI/custom_nodes`.
2. The main nodes only need what ComfyUI already ships. The mask nodes need (not auto-installed, so your GPU builds aren't replaced):
   `python -m pip install onnxruntime` (or `onnxruntime-gpu`) and, for Body Parts, `python -m pip install opencv-python-headless`.
3. Restart ComfyUI.

## Models: where to download, where to put them

ComfyUI's official `ComfyUI/models/` has no folder for these ONNX models, so they live in this pack's own `models/` folder.
With `auto_download` on (default) nodes download them there on first use. Otherwise download manually:

| Node | File (under `custom_nodes/ComfyUI-Manga-Screentone/models/`) | Download | Size | License |
|---|---|---|---|---|
| Manga Person Mask | `anime_seg/isnetis.onnx` | [isnetis.onnx](https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx) from [skytnt/anime-seg](https://huggingface.co/skytnt/anime-seg) | ~176 MB | Apache-2.0 |
| Manga Depth Mask | `depth_anything_v2_small/model.onnx` | [onnx/model.onnx](https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx) from [onnx-community/depth-anything-v2-small](https://huggingface.co/onnx-community/depth-anything-v2-small) | ~99 MB | Apache-2.0 |
| Manga Body Parts (optional) | `anime_face/face_detect_v1.4_s.onnx` | [face_detect_v1.4_s/model.onnx](https://huggingface.co/deepghs/anime_face_detection/resolve/main/face_detect_v1.4_s/model.onnx) from [deepghs/anime_face_detection](https://huggingface.co/deepghs/anime_face_detection) (rename to `face_detect_v1.4_s.onnx`) | small | MIT |

Use **only the Small** Depth Anything V2 model; Base/Large are CC-BY-NC-4.0.
To store them elsewhere, add `manga_screentone: <path>` to `ComfyUI/extra_model_paths.yaml` (same sub-folders).

## Example workflows

In `example_workflows/`; ComfyUI shows them under **Workflow → Browse Templates**, category `ComfyUI-Manga-Screentone`.
Also: `recipe_lineart_tone` (line art + light tone) and `recipe_cel_washi` (cel shading + washi paper), both without models.
Each one includes Note nodes: a plain-language summary of the settings with tuning tips, and model download links and locations. Hover any parameter in ComfyUI for an explanation.
The two `recipe_*` workflows are tested, ready-to-use settings: Ligne Claire 8-color palette, and B&W manga with every region (light person tone, line-only near background, light flat far background, solid black hair, untoned skin, lighter clothes).

## License

Code: MIT (see [LICENSE](LICENSE)). Downloaded models keep their own licenses (table above).
