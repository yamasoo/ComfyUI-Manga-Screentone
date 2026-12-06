"""重新產生 example_workflows/*.json（改了 spec.py 或 workflow.py 之後跑一次）。

    python tools/build_examples.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from screentone import finish, workflow  # noqa: E402

EXAMPLES = {
    "manga_screentone_basic": {"mode": "screentone"},
    "manga_screentone_person_background": {
        "mode": "screentone",
        "regions": {"enabled": True, "background": {"tone": "custom", "tone_angle": 75, "lighten": 0.25}},
    },
    "manga_screentone_all_regions": {
        "mode": "screentone",
        "regions": {"enabled": True, "use_depth": True, "use_parts": True,
                    "background": {"tone": "custom", "tone_angle": 75, "lighten": 0.25},
                    "far": {"tone": "lines"}, "skin": {"lighten": 0.5}, "hair": {"tone": "solid"}},
    },
    "manga_palette": {"mode": "palette", "colors": ["#141414", "#555555", "#B8B8B8", "#FFFFFF"]},
    # 作者實際調出來覺得好用的兩組
    "recipe_ligne_claire_palette": {
        "mode": "palette",
        "colors": ["#1C1C1C", "#2A6F97", "#D64933", "#E9B44C", "#5E8C61", "#D9A077", "#C8D5B9", "#F7F4EA"],
        "dither": 0.02, "blend": 1.0,
    },
    "recipe_bw_manga_full_regions": {
        "mode": "screentone", "tone_style": "dots", "tone_cell": 3.0, "tone_angle": 45,
        "black_cut": 0.22, "white_cut": 0.78, "contrast": 1.0, "sharpen": 0.0, "line_strength": 1.0, "line_crisp": False,
        "ink_color": "#141414", "paper_color": "#FFFFFF", "blend": 1.0,
        "regions": {
            "enabled": True, "use_depth": True, "depth_split": 0.35, "use_parts": True,
            "person": {"tone": "same", "lighten": 0.9},
            "background": {"tone": "lines"},
            "far": {"tone": "custom", "tone_style": "flat", "tone_cell": 3.5, "tone_angle": 75, "lighten": 0.55},
            "skin": {"tone": "lines"},
            "hair": {"tone": "solid"},
            "clothes": {"tone": "same", "lighten": 0.5},
        },
    },
}

GUIDES = {
    "recipe_ligne_claire_palette": "# 範例：歐漫清線派（Ligne Claire）8 色\n"
        "彩圖壓成乾淨俐落的 8 色平塗（丁丁歷險記那種歐漫風格）。不需要任何模型。",
    "recipe_bw_manga_full_regions": "# 範例：日式黑白頁漫＋全部分區\n"
        "細密 45° 圓點的黑白頁漫。人物幾乎留白（只剩很淡的網點）、近背景只留線稿、遠景鋪淡淡的連續灰，"
        "黑髮整片塗黑、皮膚不上網點、衣服用淡一點的網點。第一次執行會自動下載人物去背、深度與臉框模型。",
}


def render(name):
    spec = finish.normalize_finish(EXAMPLES[name])
    return workflow.dumps(workflow.build(spec, title=name.replace("_", " "), guide=GUIDES.get(name)))


def main():
    out = ROOT / "example_workflows"
    out.mkdir(exist_ok=True)
    for name in EXAMPLES:
        (out / (name + ".json")).write_text(render(name) + "\n", encoding="utf-8")
        print("wrote", name)


if __name__ == "__main__":
    main()
