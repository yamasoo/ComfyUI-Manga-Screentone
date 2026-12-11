# ComfyUI-Manga-Screentone 漫画トーン

[繁體中文](README.md) | [English](README.en.md) | 日本語

<p align="center">
  <img src="docs/images/compare_sweep.webp" width="560" alt="処理前後の比較（左：元画像、右：トーン）">
</p>
<p align="center"><b>例 <code>recipe_bw_manga_full_regions</code>：左＝元画像、右＝処理後</b><br>
中央の線を自分でドラッグして比較：<a href="https://yamasoo.github.io/ComfyUI-Manga-Screentone/">インタラクティブ比較ページ</a>（GitHub の README ではスクリプトが動かないため、ここはアニメーションです）</p>

<table><tr>
  <td><img src="docs/images/before.jpg" alt="元画像"></td>
  <td><img src="docs/images/after.png" alt="トーン"></td>
</tr><tr><td align="center">元画像</td><td align="center">処理後（実ピクセルは画像を開いて確認）</td></tr></table>

画像を白黒の漫画スクリーントーン（網点／斜線／クロスハッチ／Bayer／連続階調／**トーン貼り**）に変換、または限定パレットに減色します。
0.1.2 の新機能 `tone_style = sheet`：明暗を紙白／薄いトーン／濃いトーン／ベタの4段階の面に分け、手で貼ったスクリーントーンのように仕上げます。元画像がなめらかに変化する所だけグラデーショントーンを使い、主線を除いて明暗を読むので線のまわりに網点のにじみが出ません。ベタの中の主なシワや縫い目は細い白線で抜きます。任意の `pen_lines` 入力に外部の線画（Manga Lineart など）をつなげます。
**領域ごとにトーンを貼り分け**できます：人物と背景で別のトーン、背景をさらに遠近で分割、人物をさらに肌／髪／服に分割。
各領域はメイン設定をそのまま使う・独自設定・線画のみ・ベタ塗り（黒髪など）から選べます。

[Manga Studio](https://github.com/yamasoo/manga-studio) の「組版後処理」と同じエンジンで、パラメータも完全に同じです。
Manga Studio の「組版テスト／単一画像処理」で調整した設定は「ComfyUI ワークフローを書き出す」でそのまま持ってこられます。

## クイックスタート：和風白黒漫画＋全領域分割（メインの例）

1. 下の「インストール」に従ってノードと `onnxruntime`、`opencv-python-headless` を入れ、ComfyUI を再起動します。
2. **Workflow → Browse Templates** → `ComfyUI-Manga-Screentone` → **`recipe_bw_manga_full_regions`** を開きます。
3. **Load Image** で自分の画像を選び（先に最終出力サイズへ縮小しておくのがおすすめ）、Queue します。
   初回実行時に 3 つのモデルがノードフォルダの `models/` に自動ダウンロードされます（下の「モデル」参照）。

この設定の内容：細かい 45° 網点の白黒漫画。人物はごく薄いトーン、手前の背景は線画のみ、遠景は薄い連続階調のグレー、黒髪はベタ塗り、肌はトーンなし、服は少し薄めのトーン。

| どこ | パラメータ | 値 | 意味 |
|---|---|---|---|
| Manga Screentone | `mode` | screentone | 白黒トーン |
| | `tone_style`／`tone_cell`／`tone_angle` | dots／3／45 | 3 px・45° の網点（日本の漫画で最も一般的） |
| | `black_cut`／`white_cut` | 0.22／0.78 | 0.22 より暗い所はベタ、0.78 より明るい所は白 |
| | `regions`／`use_depth`／`use_parts` | すべて true | 人物／背景、背景の遠近、肌・髪・服をすべて分割 |
| | `depth_split` | 0.35 | 深度が 0.35 未満の背景を遠景とする |
| 領域トーン：人物 | `tone`／`lighten` | same／0.9 | メインのトーンをほぼ白になるまで淡く |
| 領域トーン：背景（手前） | `tone` | lines | トーンなし、線画とベタのみ |
| 領域トーン：遠景 | `tone`／`tone_style`／`tone_cell`／`tone_angle`／`lighten` | custom／flat／3.5／75／0.55 | 薄い連続階調のグレー |
| 領域トーン：肌 | `tone` | lines | 肌はトーンなし |
| 領域トーン：髪 | `tone` | solid | ベタ塗り、ハイライトのみ残す |
| 領域トーン：服 | `tone`／`lighten` | same／0.5 | メインのトーンを半分の濃さに |

**よくある調整**
- 網点が粗い／細かい：`tone_cell` を変更（3–5 が一般的。最終サイズで判断）。
- 全体が黒すぎる：`black_cut` と `white_cut` を両方下げる（白が増える）。グレーすぎるなら逆に。
- 人物が白すぎる：人物の `lighten` を 0.9 から 0.3–0.5 に下げる。
- 黒髪ではない：髪の `tone` を `same`（または `custom` で別のトーン）に。
- 深度モデルを使いたくない：`use_depth` をオフにして Manga Depth Mask ノードを削除。肌・髪・服を分けない：`use_parts` をオフ。
- 例に付いている「這組設定怎麼調」Note ノードにも同じ説明があります。ComfyUI で各パラメータにマウスを乗せると説明が出ます。

### もう一つのレシピ：ヨーロッパ漫画のリーニュ・クレール 8 色（カラー）

**`recipe_ligne_claire_palette`** を開きます。カラー画像をすっきりした 8 色のフラット塗り（タンタンの冒険のようなバンド・デシネ風）にします。**モデルは不要**です。

| パラメータ | 値 |
|---|---|
| `mode` | palette |
| `colors` | `#1C1C1C, #2A6F97, #D64933, #E9B44C, #5E8C61, #D9A077, #C8D5B9, #F7F4EA` |
| `dither`／`blend` | 0.02／1 |

配色を変えるなら `colors`、色の境目が硬すぎるなら `dither` を 0.04–0.08、元画像の色を少し残したいなら `blend` を 0.7–0.9 に。palette モードではトーンと領域分割のパラメータは効きません。

### 3つ目のレシピ：トーン貼り＋水彩（全領域、0.1.2）

**`recipe_sheet_watercolor_regions`** を開きます。作者が実際に使っている組み合わせです。水彩フィルターを半分だけかけて色を単純化・ぼかし、トーン貼り（4段階）をかけ、最後に水彩紙の質感を重ねます。
メインの例と同じく 3 つのモデル（人物・深度・顔）が必要です。

| 場所 | パラメータ | 値 | 意味 |
|---|---|---|---|
| Manga Style Filter | `filter`／`filter_strength`／`edge` | watercolor／0.5／0.75 | 水彩を半分だけ：色が単純になり縁が柔らかくなるので、4段階がきれいに分かれる |
| Manga Screentone | `tone_style`／`tone_cell`／`tone_angle` | sheet／5／35 | トーン貼り（4段階）、5 px、35° |
| | `black_cut`／`white_cut` | 0.25／0.7 | ベタも白もメインの例より多く、コントラストが強い |
| | `sheet_light`／`sheet_dark` | 0.1／0.5 | 薄いトーンはごく薄く、濃いトーンはかなり濃い：2種類のトーンがはっきり分かる |
| | `gradation`／`white_lines` | 1／0.4 | なめらかな影はグラデーショントーン、ベタの主なシワは白抜き |
| | `line_strength`／`sharpen` | 2.5／1 | 主線を太く、軽くシャープ |
| | `ink_color`／`paper_color` | #000000／#FAFAFA | 真っ黒のインク、少しグレーの紙 |
| 領域トーン | 人物／背景／遠景／肌／髪／服 | same 0.9／lines／flat 0.55／lines／solid／same 0.5 | メインの例と同じ |
| Manga Paper Texture | `paper`／`paper_strength`／`outline` | watercolor／0.5／false | 水彩紙、主線の追加なし |

### トーン貼り（`tone_style = sheet`）のパラメータとおすすめ

| パラメータ | 範囲（既定） | 働き | おすすめ |
|---|---|---|---|
| `black_cut` | 0–0.7（0.18） | これより暗い所をベタに | 暗い画像 0.15–0.2、ベタを多く 0.25–0.3 |
| `white_cut` | 0.3–1（0.86） | これより明るい所を白に | すっきり白を多く 0.7–0.8 |
| `sheet_light` | 0.02–0.9（0.18） | 薄いトーンの網点の割合 | 0.08–0.2 |
| `sheet_dark` | 0.02–0.95（0.42） | 濃いトーンの網点の割合 | 0.4–0.55。薄いトーンと 0.3 以上離すと 2 種類に見える |
| `gradation` | 0–1（1） | 広い範囲でなめらかに変化する所をグラデーショントーンに | 空や柔らかい影が多いなら 1、完全なベタトーンなら 0 |
| `white_lines` | 0–1（0.4） | ベタの中のシワ・縫い目を細い白線で抜く | 暗い服が多いなら 0.4–0.6、余計な線が出たら 0.2 か 0 |
| `pen_threshold` | 0.05–0.95（0.3） | `pen_lines` 接続時、これより強い線だけ描く | 線を減らすなら 0.4–0.5、増やすなら 0.2 |
| `tone_cell`／`tone_angle` | 2–16／0–90 | 網点の大きさ（px）と角度 | 最終サイズで 1000–1500 px 幅なら 3–5 |
| `line_strength` | 0–3（1） | 主線の検出と太さ | 線が薄い画像は 1.5–2.5 |
| `sharpen`／`contrast` | 0–3／0.5–2.5 | トーン前のシャープとコントラスト | カラーから白黒なら sharpen 1、contrast 1.1–1.3 |

- トーン貼りでは主線は常にくっきりなので `line_crisp` は効きません。`colors`／`dither` は palette モード専用です。
- 領域の `lighten` はその領域を白に寄せます：0.9 で線とベタだけ、0.5 でおよそ 1 段明るく。`solid` は `lighten` を見ません。
- 網点より遅いです（1000 px 幅で約 1 秒）。前に Manga Style Filter の `watercolor`（強さ 0.3–0.5）か `cel` で色を単純化すると、4段階がきれいに分かれます。
- 元画像がとても暗いとほとんどベタになります。`black_cut` を 0.15 に下げるか、先に明るくしてください。

## ノード

| ノード | 入力 → 出力 | 説明 |
|---|---|---|
| **Manga Screentone (漫畫網點)** | IMAGE（＋任意のマスクと領域トーン）→ IMAGE | メインノード。`mode`：screentone／palette／off。`regions` をオンにして `person_mask` を接続すると領域分割。`use_depth` には `depth_mask`、`use_parts` には `skin_mask`／`hair_mask`／`clothes_mask` が必要 |
| **Manga Region Tone (分區網點)** | → MANGA_REGION_TONE | 1 領域のトーン：`same` メイン設定のまま、`custom` 独自のスタイル／網目／角度、`lines` 線画とベタのみ、`solid` ベタ塗り（ハイライトは残す）。`lighten` で淡化。メインノードの `person_tone`、`background_tone`、`far_tone`、`skin_tone`、`hair_tone`、`clothes_tone` に接続 |
| **Manga Style Filter (畫風濾鏡)** | IMAGE → IMAGE | AI を使わない画風フィルター。Manga Screentone の**前**に接続：`lineart` 線画（`keep_shading` 0.3–0.5＋トーンで「線画＋淡いトーン」）、`cel` セル画風ベタ塗り、`pencil` 鉛筆スケッチ、`retro_print` レトロ印刷（版ずれ）、さらに `watercolor` 水彩、`ink_wash` 水墨、`woodcut` 木版画、`riso` 孔版2色印刷、`pixel` ピクセルアート、`dither` 1bit ドット、`stipple` 点描、`crosshatch` ハッチング、`pop_art` ポップアート（ベンデイドット）。モデル不要 |
| **Manga Paper Texture (紙材／描線)** | IMAGE（＋line_source）→ IMAGE | Manga Screentone の**後**に接続：紙の質感（新聞紙・和紙・水彩紙・古紙・キャンバス・クラフト紙）と最後の主線（`line_source` にトーン前の画像をつなぐと線がきれい）。モデル不要 |
| **Manga Person Mask (人物遮罩)** | IMAGE → MASK | SkyTNT anime-segmentation（ISNet）。白＝人物 |
| **Manga Depth Mask (深度)** | IMAGE → MASK | Depth Anything V2 Small。白＝近い、黒＝遠い（画像ごとに正規化）。`depth_split` 未満の背景が遠景。人物は遠景になりません |
| **Manga Body Parts (皮膚／頭髮／衣服)** | IMAGE＋人物 MASK → MASK 3 枚＋プレビュー | 人物の範囲内を色でクラスタリング（ヒューリスティックで、意味的セグメンテーションではありません）。顔検出モデルがあるとかなり正確になります |

マスクはこのパックのノードでなくても構いません。SAM、BiRefNet、手描きの MASK も Manga Screentone に接続できます。

**重要**：トーンの大きさはピクセル単位です。**最終出力サイズ**で適用してください（先に縮小してからトーン）。トーンを貼った後に縮小するとモアレが出ます。

## インストール

1. ComfyUI-Manager で **Manga Screentone** を検索してインストール。または手動で：
   ```
   cd ComfyUI/custom_nodes
   git clone https://github.com/yamasoo/ComfyUI-Manga-Screentone
   ```
2. メインノードは ComfyUI に最初から入っているパッケージだけで動きます。マスク系ノードには追加インストールが必要です（GPU 版を上書きしないよう、あえて自動インストールしていません）：
   ```
   # 人物マスク・深度・顔検出（NVIDIA GPU なら onnxruntime-gpu でも可）
   python -m pip install onnxruntime
   # 肌／髪／服（opencv-python が入っていれば不要）
   python -m pip install opencv-python-headless
   ```
   Windows のポータブル版は `python_embeded\python.exe -m pip install ...` を使ってください。
3. ComfyUI を再起動します。

## モデル：ダウンロード先と置き場所

ComfyUI 公式の `ComfyUI/models/` にはこれらのモデル（人物切り抜き ONNX、深度 ONNX、アニメ顔検出）用のフォルダがないため、
このパックでは**ノードフォルダ自身の `models/`** に置きます。`auto_download` は既定でオンで、初回実行時にここへ自動ダウンロードします。
自動ダウンロードしない場合は `auto_download` をオフにし、手動でダウンロードして下の表のとおりに置いてください。

```
ComfyUI/custom_nodes/ComfyUI-Manga-Screentone/models/
├── anime_seg/isnetis.onnx
├── depth_anything_v2_small/model.onnx
└── anime_face/face_detect_v1.4_s.onnx
```

| ノード | ファイル（上の models/ の下） | ダウンロード | サイズ | ライセンス |
|---|---|---|---|---|
| Manga Person Mask | `anime_seg/isnetis.onnx` | [skytnt/anime-seg](https://huggingface.co/skytnt/anime-seg) の [isnetis.onnx](https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx) | 約 176 MB | Apache-2.0 |
| Manga Depth Mask | `depth_anything_v2_small/model.onnx` | [onnx-community/depth-anything-v2-small](https://huggingface.co/onnx-community/depth-anything-v2-small) の [onnx/model.onnx](https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx) | 約 99 MB | Apache-2.0 |
| Manga Body Parts（任意） | `anime_face/face_detect_v1.4_s.onnx` | [deepghs/anime_face_detection](https://huggingface.co/deepghs/anime_face_detection) の [face_detect_v1.4_s/model.onnx](https://huggingface.co/deepghs/anime_face_detection/resolve/main/face_detect_v1.4_s/model.onnx)（手動の場合は `face_detect_v1.4_s.onnx` に名前を変更） | 小 | MIT |

- Depth Anything V2 は **Small のみ**使ってください。Base／Large は CC-BY-NC-4.0（商用不可）です。
- 別の場所に置きたい場合（複数の ComfyUI で共有するなど）：`ComfyUI/extra_model_paths.yaml` に
  `manga_screentone: D:/my_models/manga_screentone` を追加します。中のサブフォルダ構成は上と同じです。
- 同じサブフォルダに別の `.onnx` を置くと、ノードのドロップダウンにも表示されます（例：`anime_face/` に別バージョンの顔検出）。

## サンプルワークフロー

`example_workflows/` にあり、ComfyUI 公式の仕組みに従って **Workflow → Browse Templates** の
`ComfyUI-Manga-Screentone` カテゴリに表示されます。

| サンプル | 内容 |
|---|---|
| **`recipe_bw_manga_full_regions`** | **メインの例**：和風白黒漫画＋全領域分割（上の「クイックスタート」参照） |
| **`recipe_ligne_claire_palette`** | リーニュ・クレール 8 色フラット塗り（モデル不要） |
| `recipe_lineart_tone` | 線画＋淡いトーン（手描き漫画風、モデル不要） |
| `recipe_cel_washi` | セル画風ベタ塗り＋和紙の質感（モデル不要） |
| **`recipe_sheet_watercolor_regions`** | トーン貼り＋水彩フィルター＋水彩紙＋全領域（作者が実際に使う組み合わせ、0.1.2） |
| `recipe_sheet_tone` | トーン貼り（4段階）＋グラデーショントーン＋ベタの白抜き線（0.1.2 新機能、モデル不要） |
| `manga_screentone_basic` | 画像全体に同じトーン（いちばん簡単な出発点、モデル不要） |
| `manga_screentone_person_background` | 人物／背景だけを分割（背景は角度を変えて淡く） |
| `manga_screentone_all_regions` | 全領域分割の別設定（遠景は線画のみ、黒髪ベタ、肌は淡く） |
| `manga_palette` | 4 階調グレーの限定パレット |

各サンプルには Note ノードが 2 つ付いています：「這組設定怎麼調」は各パラメータの値とよくある調整方法、「說明」はモデルのダウンロード先と置き場所です（Note の本文は繁体字中国語です）。
ComfyUI で各パラメータにマウスを乗せると説明が表示されます（中国語と英語）。json を ComfyUI に直接ドラッグしても使えます。

## ライセンス

このパックのコード：MIT（[LICENSE](LICENSE) 参照）。ダウンロードされるモデルにはそれぞれ独自のライセンスがあり（上の表を参照）、本ライセンスには含まれません。
