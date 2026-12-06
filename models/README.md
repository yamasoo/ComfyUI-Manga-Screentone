# 模型放這裡 / Put the models here

ComfyUI 官方的 `ComfyUI/models/` 沒有「人物去背（ONNX）」「深度（ONNX）」「動漫臉框」這幾類資料夾，
所以本節點包的模型放在節點資料夾自己的 `models/`。節點的 `auto_download` 打開時，第一次用會自動下載到這裡。

ComfyUI's official `models/` folder has no category for these ONNX models, so they live in this pack's own `models/` folder.
With `auto_download` on, nodes download them here on first use.

```
ComfyUI/custom_nodes/ComfyUI-Manga-Screentone/models/
├── anime_seg/
│   └── isnetis.onnx                      ← Manga Person Mask
├── depth_anything_v2_small/
│   └── model.onnx                        ← Manga Depth Mask
└── anime_face/
    └── face_detect_v1.4_s.onnx           ← Manga Body Parts（選用 optional）
```

| 檔案 File | 下載 Download | 授權 License |
|---|---|---|
| `anime_seg/isnetis.onnx`（約 176 MB） | https://huggingface.co/skytnt/anime-seg/resolve/main/isnetis.onnx | Apache-2.0 |
| `depth_anything_v2_small/model.onnx`（約 99 MB） | https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx | Apache-2.0 |
| `anime_face/face_detect_v1.4_s.onnx` | https://huggingface.co/deepghs/anime_face_detection/resolve/main/face_detect_v1.4_s/model.onnx（下載後改名 rename to `face_detect_v1.4_s.onnx`） | MIT |

Depth Anything V2 只能用 **Small**：Base／Large 是 CC-BY-NC-4.0（不可商用）。
Only the **Small** Depth Anything V2 model is Apache-2.0; Base/Large are CC-BY-NC-4.0.

想放到別處：在 `ComfyUI/extra_model_paths.yaml` 加 `manga_screentone: D:/my_models/manga_screentone`（裡面的子資料夾結構同上）。
To keep them elsewhere, add `manga_screentone: <path>` to `extra_model_paths.yaml` (same sub-folders).
