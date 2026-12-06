"""ComfyUI-Manga-Screentone：漫畫網點／限定色碼表與網點分區（人物、背景遠近、皮膚／頭髮／衣服）。"""
if __package__:                                           # ComfyUI 一定以套件載入；pytest 收集時不是，略過
    from .screentone import models as _models

    _models.register()

    from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
else:                                                     # pragma: no cover
    NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS = {}, {}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
