# ComfyUI-Manga-Screentone 漫畫網點

繁體中文 | [English](README.en.md) | [日本語](README.ja.md)

<p align="center">
  <img src="docs/images/compare_sweep.webp" width="560" alt="處理前後對照（左：原圖，右：網點）">
</p>
<p align="center"><b>範例 <code>recipe_bw_manga_full_regions</code>：左＝原圖、右＝處理後</b><br>
想自己拖動中間的線比較：<a href="https://yamasoo.github.io/ComfyUI-Manga-Screentone/">互動對照頁</a>（GitHub 的 README 不能執行程式，所以這裡放的是自動來回的動畫）</p>

<table><tr>
  <td><img src="docs/images/before.jpg" alt="原圖"></td>
  <td><img src="docs/images/after.png" alt="網點"></td>
</tr><tr><td align="center">原圖</td><td align="center">處理後（實際像素請點開看）</td></tr></table>

把圖轉成黑白漫畫網點（圓點／排線／交叉排線／Bayer／連續灰階／**網點紙**），或壓成限定色碼表。
0.1.2 新增 `tone_style = sheet`（網點紙四階）：明暗分成紙白／淺網／深網／實黑四塊平塗區，像手貼的網點紙；只有原圖平滑漸層的地方才用漸層網；讀明暗時先把線條遮掉（線旁不會多一圈點）；實黑裡的主要摺痕挖成細白線。可選的 `pen_lines` 輸入可以接外部線稿（例如 Manga Lineart）。
可以**分區上網點**：人物和背景用不同的網點、背景再分遠近、人物再分皮膚／頭髮／衣服，每一區可以沿用主設定、自己設定、只留線稿，或整區塗墨（例如黑髮）。

和 [Manga Studio](https://github.com/yamasoo/manga-studio) 的「組版後處理」是同一套程式，參數完全一樣；
在 Manga Studio 的「組版測試／單圖處理」調好後，可以按「匯出 ComfyUI workflow」直接拿到這邊用。

## 快速開始：日式黑白頁漫＋全部分區（主要範例）

1. 照下面「安裝」裝好節點與 `onnxruntime`、`opencv-python-headless`，重新啟動 ComfyUI。
2. **Workflow → Browse Templates** → `ComfyUI-Manga-Screentone` → 開 **`recipe_bw_manga_full_regions`**。
3. 在 **Load Image** 換成你的圖（建議先縮放到最終輸出尺寸），按 Queue。
   第一次執行會自動下載三個模型到節點資料夾的 `models/`（見下面「模型」）。

這組設定做的事：細密 45° 圓點的黑白頁漫，人物只上很淡的網點、近背景只留線稿、遠景鋪淡淡的連續灰、黑髮整片塗黑、皮膚不上網點、衣服用淡一點的網點。

| 哪裡 | 參數 | 值 | 意思 |
|---|---|---|---|
| Manga Screentone | `mode` | screentone | 黑白網點 |
| | `tone_style`／`tone_cell`／`tone_angle` | dots／3／45 | 3 px、45° 圓點（日漫最常見） |
| | `black_cut`／`white_cut` | 0.22／0.78 | 比 0.22 暗的塗實黑、比 0.78 亮的留白 |
| | `regions`／`use_depth`／`use_parts` | 全部 true | 人物／背景、背景遠近、皮膚頭髮衣服都分開 |
| | `depth_split` | 0.35 | 深度低於 0.35 的背景算遠景 |
| 分區網點：人物 | `tone`／`lighten` | same／0.9 | 沿用主網點，淡化到幾乎留白 |
| 分區網點：背景（近） | `tone` | lines | 不上網點，只留線稿與實黑 |
| 分區網點：遠景 | `tone`／`tone_style`／`tone_cell`／`tone_angle`／`lighten` | custom／flat／3.5／75／0.55 | 淡淡的連續灰 |
| 分區網點：皮膚 | `tone` | lines | 皮膚不上網點 |
| 分區網點：頭髮 | `tone` | solid | 整片塗黑，只留高光 |
| 分區網點：衣服 | `tone`／`lighten` | same／0.5 | 主網點淡一半 |

**常見的調法**
- 網點太粗／太細：改 `tone_cell`（常用 3–5，以最終尺寸為準）。
- 整體太黑：`black_cut`、`white_cut` 都調低（留白變多）；太灰就反過來。
- 人物太白：人物的 `lighten` 從 0.9 降到 0.3–0.5。
- 不是黑髮：頭髮的 `tone` 改 `same`（或 `custom` 換別的網點）。
- 不想下載深度模型：把 `use_depth` 關掉、刪掉 Manga Depth Mask 節點；不想分皮膚頭髮衣服：關掉 `use_parts`。
- 範例裡的「這組設定怎麼調」Note 節點有同樣的說明；滑鼠移到任何參數上也會顯示說明。

### 另一個配方：歐漫清線派 8 色（彩色）

開 **`recipe_ligne_claire_palette`**：把彩圖壓成乾淨俐落的 8 色平塗（丁丁歷險記那種歐漫風格），**不需要任何模型**。

| 參數 | 值 |
|---|---|
| `mode` | palette |
| `colors` | `#1C1C1C, #2A6F97, #D64933, #E9B44C, #5E8C61, #D9A077, #C8D5B9, #F7F4EA` |
| `dither`／`blend` | 0.02／1 |

換配色就改 `colors`；色塊交界太硬把 `dither` 調到 0.04–0.08；想留一點原圖色彩把 `blend` 調到 0.7–0.9。palette 模式下網點與分區參數都不作用。

### 第三個配方：網點紙＋水彩（全部分區，0.1.2）

開 **`recipe_sheet_watercolor_regions`**：作者實際在用的組合。先用水彩濾鏡把顏色簡化、暈開，再上網點紙（四階），最後疊水彩紙紋理。
跟主要範例一樣要三個模型（人物、深度、臉框）。

| 哪裡 | 參數 | 值 | 意思 |
|---|---|---|---|
| Manga Style Filter | `filter`／`filter_strength`／`edge` | watercolor／0.5／0.75 | 水彩濾鏡只混一半：顏色變簡單、邊緣變柔，網點紙的四階會分得更乾淨 |
| Manga Screentone | `tone_style`／`tone_cell`／`tone_angle` | sheet／5／35 | 網點紙（四階），5 px、35° |
| | `black_cut`／`white_cut` | 0.25／0.7 | 實黑和留白都比主要範例多，對比強 |
| | `sheet_light`／`sheet_dark` | 0.1／0.5 | 淺網很淡、深網很濃，兩階差很多，一眼看得出是兩種網點紙 |
| | `gradation`／`white_lines` | 1／0.4 | 平滑陰影用漸層網；實黑裡挖出主要摺痕 |
| | `line_strength`／`sharpen` | 2.5／1 | 墨線加粗、先輕微銳化 |
| | `ink_color`／`paper_color` | #000000／#FAFAFA | 純黑墨、微灰白紙 |
| 分區網點 | 人物／背景／遠景／皮膚／頭髮／衣服 | same 0.9／lines／flat 0.55／lines／solid／same 0.5 | 和主要範例相同 |
| Manga Paper Texture | `paper`／`paper_strength`／`outline` | watercolor／0.5／false | 水彩紙紋理，不另外描線 |

### 網點紙（`tone_style = sheet`）的參數與建議

| 參數 | 範圍（預設） | 作用 | 建議 |
|---|---|---|---|
| `black_cut` | 0–0.7（0.18） | 比這更暗的區塊塗實黑 | 暗圖 0.15–0.2；想要大片實黑 0.25–0.3 |
| `white_cut` | 0.3–1（0.86） | 比這更亮的留白 | 想乾淨、留白多 0.7–0.8 |
| `sheet_light` | 0.02–0.9（0.18） | 淺網那一階的網點覆蓋率 | 0.08–0.2；越小越淡 |
| `sheet_dark` | 0.02–0.95（0.42） | 深網那一階的網點覆蓋率 | 0.4–0.55；和淺網差 0.3 以上比較看得出兩階 |
| `gradation` | 0–1（1） | 原圖大範圍平滑漸層的地方改用漸層網 | 天空、陰影多就留 1；想要完全平塗的網點紙設 0 |
| `white_lines` | 0–1（0.4） | 實黑裡的摺痕、接縫挖成細白線 | 深色衣服多 0.4–0.6；出現太多雜線就降到 0.2 或 0 |
| `pen_threshold` | 0.05–0.95（0.3） | 有接 `pen_lines` 時，比這強的線才畫 | 線太多調高到 0.4–0.5；想多抓細線調到 0.2 |
| `tone_cell`／`tone_angle` | 2–16／0–90 | 網點大小（像素）與角度 | 以最終尺寸計：1000–1500 px 寬用 3–5 |
| `line_strength` | 0–3（1） | 墨線偵測與加粗 | 線稿淡的圖 1.5–2.5 |
| `sharpen`／`contrast` | 0–3／0.5–2.5 | 上網點前先銳化、拉對比 | 彩圖轉黑白 sharpen 1、contrast 1.1–1.3 |

- 網點紙模式的墨線一律是硬邊，`line_crisp` 不作用；`colors`／`dither` 只有 palette 模式用。
- 分區的 `lighten` 在網點紙模式是「把那一區往白推」：0.9 幾乎只剩線稿與實黑，0.5 大約少一階。`solid` 區不看 `lighten`。
- 網點紙比圓點慢（1000 px 寬約 1 秒）；先接 Manga Style Filter 的 `watercolor`（強度 0.3–0.5）或 `cel` 簡化顏色，四階會分得更乾淨。
- 原圖很暗時大部分會變實黑：先把 `black_cut` 降到 0.15，或在前面接 Manga Style Filter 拉亮。

## 節點

| 節點 | 輸入 → 輸出 | 說明 |
|---|---|---|
| **Manga Screentone (漫畫網點)** | IMAGE（＋選用的遮罩與分區設定）→ IMAGE | 主節點。`mode`：screentone／palette／off。打開 `regions` 並接上 `person_mask` 才會分區；`use_depth` 要接 `depth_mask`；`use_parts` 要接 `skin_mask`／`hair_mask`／`clothes_mask` |
| **Manga Region Tone (分區網點)** | → MANGA_REGION_TONE | 一區的網點：`same` 沿用主設定、`custom` 自己的樣式／網格／角度、`lines` 只留線稿與實黑、`solid` 整區塗墨只留高光；`lighten` 淡化。接到主節點的 `person_tone`、`background_tone`、`far_tone`、`skin_tone`、`hair_tone`、`clothes_tone` |
| **Manga Style Filter (畫風濾鏡)** | IMAGE → IMAGE | 不用 AI 的畫風濾鏡，接在 Manga Screentone **之前**：`lineart` 純線稿（`keep_shading` 0.3–0.5 再上網點＝線稿＋淡網點）、`cel` 賽璐璐平塗、`pencil` 鉛筆素描、`retro_print` 復古印刷（套色錯位），以及 `watercolor` 水彩、`ink_wash` 水墨、`woodcut` 木刻版畫、`riso` 孔版雙色印刷、`pixel` 像素風、`dither` 1-bit 點陣、`stipple` 點描、`crosshatch` 排線、`pop_art` 普普風大圓點。不需要模型 |
| **Manga Paper Texture (紙材／描線)** | IMAGE（＋line_source）→ IMAGE | 接在 Manga Screentone **之後**：紙材（新聞紙、和紙、水彩紙、泛黃舊紙、畫布、牛皮紙）與最後描墨線（`line_source` 接網點之前的圖，線條最乾淨）。不需要模型 |
| **Manga Person Mask (人物遮罩)** | IMAGE → MASK | SkyTNT anime-segmentation（ISNet）。白＝人物 |
| **Manga Depth Mask (深度)** | IMAGE → MASK | Depth Anything V2 Small。白＝近、黑＝遠（每張各自正規化）。`depth_split` 以下的背景算遠景，人物永遠不算 |
| **Manga Body Parts (皮膚／頭髮／衣服)** | IMAGE＋人物 MASK → 三張 MASK＋預覽 | 在人物範圍內依顏色分群（啟發式，不是語意分割）；有臉框模型時準很多 |

遮罩不一定要用這裡的節點：SAM、BiRefNet、手畫的 MASK 都可以接到 Manga Screentone。

**重要**：網點的大小是以像素計算的。請在**最終輸出尺寸**套用（先縮放、再上網點）；上完網點再縮放會產生摩爾紋。

## 安裝

1. 用 ComfyUI-Manager 搜尋 **Manga Screentone** 安裝；或手動：
   ```
   cd ComfyUI/custom_nodes
   git clone https://github.com/yamasoo/ComfyUI-Manga-Screentone
   ```
2. 主節點只用 ComfyUI 本來就有的套件。遮罩節點需要另外安裝（刻意不自動安裝，避免蓋掉你已經裝好的 GPU 版）：
   ```
   # 人物遮罩、深度、臉框（有 NVIDIA 顯卡可改裝 onnxruntime-gpu）
   python -m pip install onnxruntime
   # 皮膚／頭髮／衣服（已經有 opencv-python 就不用）
   python -m pip install opencv-python-headless
   ```
   Windows 免安裝版請用 `python_embeded\python.exe -m pip install ...`。
3. 重新啟動 ComfyUI。

## 模型：哪裡下載、放哪裡

ComfyUI 官方的 `ComfyUI/models/` 沒有這幾類模型的資料夾（人物去背 ONNX、深度 ONNX、動漫臉框），
所以本節點包把它們放在**節點資料夾自己的 `models/`**。節點的 `auto_download` 預設打開，第一次執行時會自動下載到這裡；
不想自動下載就關掉 `auto_download`，手動下載後照下表放好。

```
ComfyUI/custom_nodes/ComfyUI-Manga-Screentone/models/
├── anime_seg/isnetis.onnx
├── depth_anything_v2_small/model.onnx
└── anime_face/face_detect_v1.4_s.onnx
```

| 節點 | 檔案（放在上面的 models/ 底下） | 下載 | 大小 | 授權 |
|---|---|---|---|---|
| Manga Person Mask | `anime_seg/isnetis.onnx` | [skytnt/anime-seg](https://huggingface.co/skytnt/anime-seg) 的 [isnetis.onnx](https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx) | 約 176 MB | Apache-2.0 |
| Manga Depth Mask | `depth_anything_v2_small/model.onnx` | [onnx-community/depth-anything-v2-small](https://huggingface.co/onnx-community/depth-anything-v2-small) 的 [onnx/model.onnx](https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx) | 約 99 MB | Apache-2.0 |
| Manga Body Parts（選用） | `anime_face/face_detect_v1.4_s.onnx` | [deepghs/anime_face_detection](https://huggingface.co/deepghs/anime_face_detection) 的 [face_detect_v1.4_s/model.onnx](https://huggingface.co/deepghs/anime_face_detection/resolve/main/face_detect_v1.4_s/model.onnx)（手動下載請改名成 `face_detect_v1.4_s.onnx`） | 小 | MIT |

- Depth Anything V2 **只能用 Small**：Base／Large 是 CC-BY-NC-4.0（不可商用）。
- 想放到別處（例如多個 ComfyUI 共用）：在 `ComfyUI/extra_model_paths.yaml` 加一行
  `manga_screentone: D:/my_models/manga_screentone`，裡面的子資料夾結構和上面一樣。
- 同一個子資料夾裡放別的 `.onnx`，也會出現在節點的下拉選單（例如 `anime_face/` 底下別的臉框版本）。

## 範例 workflow

範例放在 `example_workflows/`，照 ComfyUI 官方的做法，在 ComfyUI 的 **Workflow → Browse Templates**（範本）裡、
名為 `ComfyUI-Manga-Screentone` 的分類就看得到：

| 範例 | 內容 |
|---|---|
| **`recipe_bw_manga_full_regions`** | **主要範例**：日式黑白頁漫＋全部分區（見上面「快速開始」） |
| **`recipe_ligne_claire_palette`** | 歐漫清線派 8 色平塗（不需要模型） |
| `recipe_lineart_tone` | 純線稿＋淡網點（傳統手繪漫畫感，不需要模型） |
| `recipe_cel_washi` | 賽璐璐平塗＋和紙紋理（不需要模型） |
| **`recipe_sheet_watercolor_regions`** | 網點紙＋水彩濾鏡＋水彩紙＋全部分區（作者實際在用的組合，0.1.2） |
| `recipe_sheet_tone` | 網點紙（四階）＋漸層網＋實黑白線（0.1.2 新增，不需要模型） |
| `manga_screentone_basic` | 整張同一組網點（最簡單的起點，不需要模型） |
| `manga_screentone_person_background` | 只分人物／背景（背景換角度、淡化） |
| `manga_screentone_all_regions` | 全部分區的另一組設定（遠景只留線稿、黑髮塗墨、皮膚淡化） |
| `manga_palette` | 四階灰的限定色碼表 |

每個範例都附兩個 Note 節點：「這組設定怎麼調」用白話列出每個參數的值和常見的調法；「說明」寫模型的下載網址與放置位置。
在 ComfyUI 裡把滑鼠移到任何參數上，也會顯示這個參數的說明。也可以直接把 json 拖進 ComfyUI。

## 授權

本節點包的程式：MIT（見 [LICENSE](LICENSE)）。下載的模型各自有授權（見上表），不包含在本授權內。
