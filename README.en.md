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

Turn images into black-and-white manga screentone (dots / hatching / cross-hatching / Bayer / flat gray / **sheet**) or a limited color palette.
New in 0.1.2: `tone_style = sheet` cuts the image into four flat values (paper, light tone, dark tone, solid black) like hand-cut screentone sheets, uses gradation tone only where the original fades smoothly, reads values with the lines masked out (no dot halo around lines) and cuts the main folds inside solid black as thin white lines. Optional `pen_lines` input takes an external line map (e.g. Manga Lineart).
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

### Third recipe: screentone sheets + watercolor, every region (0.1.2)

Open **`recipe_sheet_watercolor_regions`**: the combination the author actually uses. A half-strength watercolor filter simplifies and softens the colors, then four-level screentone sheets, then watercolor paper.
Needs the same three models as the main example.

| Where | Parameter | Value | Meaning |
|---|---|---|---|
| Manga Style Filter | `filter` / `filter_strength` / `edge` | watercolor / 0.5 / 0.75 | Half-strength watercolor: simpler colors and softer edges, so the four levels separate cleanly |
| Manga Screentone | `tone_style` / `tone_cell` / `tone_angle` | sheet / 5 / 35 | Four-level screentone sheets, 5 px, 35° |
| | `black_cut` / `white_cut` | 0.25 / 0.7 | More solid black and more paper than the main example |
| | `sheet_light` / `sheet_dark` | 0.1 / 0.5 | Very light and quite dark tone: two clearly different sheets |
| | `gradation` / `white_lines` | 1 / 0.4 | Gradation tone on smooth shadows; main folds cut out of solid black |
| | `line_strength` / `sharpen` | 2.5 / 1 | Heavier ink lines, light pre-sharpen |
| | `ink_color` / `paper_color` | #000000 / #FAFAFA | Pure black ink, slightly grey paper |
| Region tones | person / background / far / skin / hair / clothes | same 0.9 / lines / flat 0.55 / lines / solid / same 0.5 | Same as the main example |
| Manga Paper Texture | `paper` / `paper_strength` / `outline` | watercolor / 0.5 / false | Watercolor paper, no extra outlines |

### Screentone sheets (`tone_style = sheet`): parameters and tips

| Parameter | Range (default) | What it does | Tips |
|---|---|---|---|
| `black_cut` | 0–0.7 (0.18) | Darker areas become solid black | Dark images 0.15–0.2; big black areas 0.25–0.3 |
| `white_cut` | 0.3–1 (0.86) | Brighter areas become paper | Cleaner, more white: 0.7–0.8 |
| `sheet_light` | 0.02–0.9 (0.18) | Dot coverage of the light tone | 0.08–0.2 |
| `sheet_dark` | 0.02–0.95 (0.42) | Dot coverage of the dark tone | 0.4–0.55; keep it 0.3+ above the light tone so the two read as different sheets |
| `gradation` | 0–1 (1) | Gradation tone where the original fades smoothly over a large area | Keep 1 for skies and soft shadows; 0 for purely flat sheets |
| `white_lines` | 0–1 (0.4) | Cut folds and seams inside solid black as thin white lines | 0.4–0.6 for dark clothes; lower to 0.2 or 0 if you get stray lines |
| `pen_threshold` | 0.05–0.95 (0.3) | With `pen_lines` connected, only stronger lines are drawn | 0.4–0.5 for fewer lines, 0.2 for more |
| `tone_cell` / `tone_angle` | 2–16 / 0–90 | Dot size (px) and angle | At final size: 3–5 for 1000–1500 px wide |
| `line_strength` | 0–3 (1) | Line detection and weight | 1.5–2.5 for faint line art |
| `sharpen` / `contrast` | 0–3 / 0.5–2.5 | Pre-sharpen and contrast before toning | Color to B&W: sharpen 1, contrast 1.1–1.3 |

- In sheet mode ink lines are always hard-edged, so `line_crisp` has no effect; `colors` / `dither` are only for palette mode.
- A region's `lighten` pushes that region toward white: 0.9 leaves only lines and black, 0.5 is roughly one level lighter. `solid` regions ignore `lighten`.
- Sheet mode is slower than dots (about 1 s at 1000 px wide). A `watercolor` (strength 0.3–0.5) or `cel` Style Filter before it makes the four levels cleaner.
- Very dark images turn mostly black: lower `black_cut` to 0.15 or brighten first.

## Nodes

| Node | In → Out | Notes |
|---|---|---|
| **Manga Screentone** | IMAGE (+ optional masks and region tones) → IMAGE | `mode`: screentone / palette / off. Turn on `regions` and connect `person_mask` to tone regions separately; `use_depth` needs `depth_mask`; `use_parts` needs `skin_mask` / `hair_mask` / `clothes_mask` |
| **Manga Region Tone** | → MANGA_REGION_TONE | One region's tone: `same`, `custom`, `lines` (line art and solid blacks only), `solid` (ink, highlights kept), plus `lighten`. Connect to `person_tone`, `background_tone`, `far_tone`, `skin_tone`, `hair_tone`, `clothes_tone` |
| **Manga Style Filter** | IMAGE → IMAGE | Non-AI style filter, used **before** Manga Screentone: `lineart` (with `keep_shading` 0.3–0.5 plus tone = classic line art + tone), `cel` flat cel shading, `pencil` sketch, `retro_print` misregistered print, plus `watercolor`, `ink_wash`, `woodcut`, `riso` (two-ink risograph), `pixel`, `dither` (1-bit), `stipple`, `crosshatch`, `pop_art` (Ben-Day dots). No models |
| **Manga Paper Texture** | IMAGE (+ line_source) → IMAGE | Used **after** Manga Screentone: paper texture (newsprint, washi, watercolor, aged, canvas, kraft) and optional ink outlines (connect the pre-tone image to `line_source`). No models |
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
Also: `recipe_sheet_watercolor_regions` (sheets + watercolor + every region, the author's own setup; needs the models), `recipe_sheet_tone` (four-level screentone sheets, new in 0.1.2), `recipe_lineart_tone` (line art + light tone) and `recipe_cel_washi` (cel shading + washi paper); these last three need no models.
Each one includes Note nodes: a plain-language summary of the settings with tuning tips, and model download links and locations. Hover any parameter in ComfyUI for an explanation.
The two `recipe_*` workflows are tested, ready-to-use settings: Ligne Claire 8-color palette, and B&W manga with every region (light person tone, line-only near background, light flat far background, solid black hair, untoned skin, lighter clothes).

## License

Code: MIT (see [LICENSE](LICENSE)). Downloaded models keep their own licenses (table above).
