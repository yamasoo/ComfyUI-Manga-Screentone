# 和 Manga Studio 的同步

`screentone/` 裡這些檔案和 Manga Studio（MS）是同一份程式，**以 MS 為準**，改了要同步：

| 本節點包 | Manga Studio |
|---|---|
| `screentone/finish.py` | `modules/t2c/finish.py` |
| `screentone/stylize.py` | `modules/t2c/stylize.py` |
| `screentone/data/comic_palettes.json` | `modules/t2c/data/comic_palettes.json` |
| `screentone/depth.py` | `modules/t2c_extra/depth.py`（只拿掉 MS 設定頁的提示字） |
| `screentone/parts.py` | `modules/t2c_extra/parts.py` |
| `screentone/face_detect.py` | `modules/t2c_extra/face_detect.py` |
| `screentone/segment.py` | `modules/t2c_extra/segment.py`（拿掉 MS 的模型路徑函式） |

反過來，**以本節點包為準**、複製到 MS 的 `vendor/manga_screentone/`：

| 本節點包 | Manga Studio |
|---|---|
| `screentone/spec.py` | `vendor/manga_screentone/spec.py` |
| `screentone/workflow.py` | `vendor/manga_screentone/workflow.py` |

MS 的 `tests/test_comfy_pack_sync.py` 會在節點包資料夾存在時比對這些檔案，不一致就失敗。
