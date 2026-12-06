"""模型位置與下載。

ComfyUI 官方的 models/ 底下沒有「人物去背」「深度（ONNX）」「動漫臉框」這幾類資料夾，
所以照本節點包的規則放在節點資料夾自己的 models/ 底下：

    ComfyUI/custom_nodes/ComfyUI-Manga-Screentone/models/
        anime_seg/isnetis.onnx
        depth_anything_v2_small/model.onnx
        anime_face/face_detect_v1.4_s.onnx

另外向 ComfyUI 登記資料夾名稱 manga_screentone，想放到別處可以在 extra_model_paths.yaml 加一行
``manga_screentone: <路徑>``（裡面的子資料夾結構一樣）。找不到檔案、而且節點的 auto_download 打開時，
從 Hugging Face 下載到節點資料夾的 models/（下載到 .part，完成並檢查大小後才改名）。
"""
import os
import threading
import urllib.request
from pathlib import Path

from . import spec

PACK_DIR = Path(__file__).resolve().parent.parent
LOCAL_DIR = PACK_DIR / "models"
_LOCK = threading.Lock()


class ModelError(Exception):
    pass


def register():
    """向 ComfyUI 登記 manga_screentone 資料夾（不在 ComfyUI 裡執行時什麼都不做）。"""
    try:
        import folder_paths
    except ImportError:
        return
    LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    if hasattr(folder_paths, "add_model_folder_path"):
        folder_paths.add_model_folder_path(spec.MODEL_FOLDER, str(LOCAL_DIR))
    else:                                                 # 很舊的 ComfyUI
        folder_paths.folder_names_and_paths[spec.MODEL_FOLDER] = ([str(LOCAL_DIR)], {".onnx"})


def search_dirs():
    dirs = []
    try:
        import folder_paths
        dirs = [Path(p) for p in folder_paths.get_folder_paths(spec.MODEL_FOLDER)]
    except Exception:                                     # noqa: BLE001  不在 ComfyUI 裡或還沒登記
        dirs = []
    if LOCAL_DIR not in dirs:
        dirs.append(LOCAL_DIR)
    return dirs


def choices(kind):
    """下拉選單：推薦的模型（不管下載了沒）＋資料夾裡同一個子資料夾的其他 .onnx。"""
    names = spec.models_of(kind)
    subdirs = {n.split("/", 1)[0] for n in names}
    for root in search_dirs():
        for sub in sorted(subdirs):
            folder = root / sub
            if folder.is_dir():
                for p in sorted(folder.rglob("*.onnx")):
                    rel = p.relative_to(root).as_posix()
                    if rel not in names:
                        names.append(rel)
    return names


def find(name):
    rel = str(name or "").replace("\\", "/").strip("/")
    if not rel or ".." in rel.split("/"):
        raise ModelError("模型名稱不對：%r" % name)
    for root in search_dirs():
        path = root / rel
        if path.is_file():
            return path
    return None


def where(name):
    """說明文字：這個模型要放哪裡、從哪裡下載。"""
    info = spec.MODELS.get(name, {})
    lines = ["放在：%s" % (LOCAL_DIR / name)]
    if info:
        lines.append("下載：%s（%s；授權 %s）" % (info["url"], info["page"], info["license"]))
    return "\n".join(lines)


def ensure(name, auto_download=True, progress=None):
    """回傳模型檔路徑；找不到時依 auto_download 下載或丟出說明放哪裡的錯誤。"""
    path = find(name)
    if path:
        return path
    info = spec.MODELS.get(str(name).replace("\\", "/"))
    if not info:
        raise ModelError("找不到模型 %s。\n%s" % (name, where(name)))
    if not auto_download:
        raise ModelError("找不到模型 %s（auto_download 已關閉）。請手動下載：\n%s" % (name, where(name)))
    with _LOCK:
        path = find(name)
        if path:
            return path
        return download(name, info, progress=progress)


def download(name, info, progress=None, opener=None):
    dest = LOCAL_DIR / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    print("[Manga Screentone] 下載 %s → %s" % (info["url"], dest))
    opener = opener or urllib.request.urlopen
    req = urllib.request.Request(info["url"], headers={"User-Agent": "ComfyUI-Manga-Screentone"})
    try:
        with opener(req, timeout=60) as resp, open(tmp, "wb") as fh:
            total = int(resp.headers.get("Content-Length") or 0)
            done = 0
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
    except Exception as err:                              # noqa: BLE001
        tmp.unlink(missing_ok=True)
        raise ModelError("下載 %s 失敗：%s\n可以手動下載後放到指定位置：\n%s" % (name, err, where(name)))
    size = tmp.stat().st_size
    if size < info.get("min_bytes", 0):
        tmp.unlink(missing_ok=True)
        raise ModelError("下載的 %s 太小（%d bytes），可能不是模型檔。\n%s" % (name, size, where(name)))
    os.replace(tmp, dest)
    return dest
