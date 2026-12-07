import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")                     # 在 ComfyUI 的 Python 環境裡跑
from PIL import Image, ImageDraw


PACK = Path(__file__).resolve().parent.parent


def _load():
    if "manga_screentone_pack" in sys.modules:
        return sys.modules["manga_screentone_pack"]
    spec = importlib.util.spec_from_file_location("manga_screentone_pack", PACK / "__init__.py",
                                                  submodule_search_locations=[str(PACK)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules["manga_screentone_pack"] = mod
    spec.loader.exec_module(mod)
    return mod


pack = _load()


nodes = pack.nodes
from manga_screentone_pack.screentone import finish, models, spec, workflow  # noqa: E402


def _tensor(img):
    return torch.from_numpy(np.asarray(img.convert("RGB"), dtype=np.float32)[None] / 255.0)


def _mask(img):
    return torch.from_numpy(np.asarray(img.convert("L"), dtype=np.float32)[None] / 255.0)


def _gray(size, v=128):
    return Image.new("RGB", size, (v, v, v))


def _left(size):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rectangle((0, 0, size[0] // 2 - 1, size[1] - 1), fill=255)
    return m


def _widget_names(node_cls):
    req = node_cls.INPUT_TYPES()["required"]
    return [k for k, v in req.items() if not (isinstance(v[0], str) and v[0].isupper() and v[0] not in ("FLOAT", "INT", "BOOLEAN", "STRING"))]


def test_widget_order_matches_spec():
    assert _widget_names(nodes.MangaScreentone) == [n for n, _t, _o in spec.SCREENTONE_WIDGETS]
    assert _widget_names(nodes.MangaRegionTone) == [n for n, _t, _o in spec.REGION_WIDGETS]
    assert _widget_names(nodes.MangaPersonMask) == [n for n, _t, _o in spec.PERSON_WIDGETS]
    assert _widget_names(nodes.MangaDepthMask) == [n for n, _t, _o in spec.DEPTH_WIDGETS]
    assert _widget_names(nodes.MangaBodyParts) == [n for n, _t, _o in spec.PARTS_WIDGETS]
    assert _widget_names(nodes.MangaStyleFilter) == [n for n, _t, _o in spec.STYLE_FILTER_WIDGETS]
    assert _widget_names(nodes.MangaPaperTexture) == [n for n, _t, _o in spec.PAPER_WIDGETS]


def test_screentone_node_matches_core():
    img = _gray((120, 80))
    regs = {"person": {"tone": "same"}, "background": {"tone": "lines"}}
    cfg = finish.normalize_finish({"mode": "screentone", "line_strength": 0,
                                   "regions": dict(regs, enabled=True)})
    kw = dict(zip([n for n, _t, _o in spec.SCREENTONE_WIDGETS], spec.widgets_from_finish(cfg)))
    tones = {"person_tone": nodes.MangaRegionTone().run(**dict(zip([n for n, _t, _o in spec.REGION_WIDGETS],
                                                                     spec.widgets_from_region(cfg["regions"]["person"]))))[0],
             "background_tone": nodes.MangaRegionTone().run(**dict(zip([n for n, _t, _o in spec.REGION_WIDGETS],
                                                                         spec.widgets_from_region(cfg["regions"]["background"]))))[0]}
    batch = torch.cat([_tensor(img), _tensor(img)])
    (out,) = nodes.MangaScreentone().run(batch, person_mask=_mask(_left(img.size)), **kw, **tones)
    assert tuple(out.shape) == (2, 80, 120, 3)
    want = np.asarray(finish.apply_finish(img, cfg, person=_left(img.size)), dtype=np.float32) / 255.0
    assert np.allclose(out[1].numpy(), want, atol=1 / 255)
    assert out[0, 40, 100].sum().item() > 2.9                                 # 背景只留線稿：白
    # 沒接遮罩 → 整張主網點
    (plain,) = nodes.MangaScreentone().run(_tensor(img), **kw)
    assert plain[0, 40, 100].sum().item() < 2.9 or plain[0, 41, 101].sum().item() < 2.9


def test_parts_masks_become_labels():
    lab = nodes._parts_labels((10, 10), _left((10, 10)), None, Image.new("L", (10, 10), 255))
    assert lab.getpixel((2, 2)) == 1 and lab.getpixel((8, 2)) == 3


def test_workflow_is_consistent():
    defs = {name: cls.INPUT_TYPES() for name, cls in nodes.NODE_CLASS_MAPPINGS.items()}
    core_widgets = {"LoadImage": 2, "SaveImage": 1, "PreviewImage": 0, "Note": 1}
    for path in sorted((PACK / "example_workflows").glob("*.json")):
        wf = json.loads(path.read_text(encoding="utf-8"))
        assert wf["version"] == 0.4
        by_id = {n["id"]: n for n in wf["nodes"]}
        for n in wf["nodes"]:
            if n["type"] in defs:
                assert len(n["widgets_values"]) == len(_widget_names(nodes.NODE_CLASS_MAPPINGS[n["type"]])), (path, n["type"])
            else:
                assert len(n["widgets_values"]) == core_widgets[n["type"]]
        for lid, src, slot, dst, dslot, ltype in wf["links"]:
            assert by_id[src]["outputs"][slot]["type"] == ltype and lid in by_id[src]["outputs"][slot]["links"]
            inp = by_id[dst]["inputs"][dslot]
            assert inp["link"] == lid and inp["type"] == ltype
            if by_id[dst]["type"] in defs:
                d = defs[by_id[dst]["type"]]
                allowed = dict(d["required"], **d.get("optional", {}))
                assert allowed[inp["name"]][0] == ltype
        assert wf["last_link_id"] == len(wf["links"])


def test_examples_are_up_to_date():
    import importlib.util
    s = importlib.util.spec_from_file_location("build_examples", PACK / "tools" / "build_examples.py")
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    for name in mod.EXAMPLES:
        assert (PACK / "example_workflows" / (name + ".json")).read_text(encoding="utf-8") == mod.render(name) + "\n", name


def test_all_regions_example_wires_every_mask():
    wf = json.loads((PACK / "example_workflows" / "manga_screentone_all_regions.json").read_text(encoding="utf-8"))
    tone = next(n for n in wf["nodes"] if n["type"] == "MangaScreentone")
    linked = {i["name"] for i in tone["inputs"] if i["link"]}
    assert linked == {"image", "person_mask", "depth_mask", "skin_mask", "hair_mask", "clothes_mask",
                      "person_tone", "background_tone", "far_tone", "skin_tone", "hair_tone", "clothes_tone"}


# ---------------------------------------------------------------------------------------- 模型

def test_model_missing_explains_where(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "LOCAL_DIR", tmp_path)
    name = spec.models_of("depth")[0]
    with pytest.raises(models.ModelError) as err:
        models.ensure(name, auto_download=False)
    assert str(tmp_path / name) in str(err.value) and "huggingface.co" in str(err.value)
    with pytest.raises(models.ModelError):
        models.ensure("../evil.onnx")


class _Resp:
    def __init__(self, data):
        self.data, self.headers = data, {"Content-Length": str(len(data))}

    def read(self, n):
        chunk, self.data = self.data[:n], self.data[n:]
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_download_and_size_check(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "LOCAL_DIR", tmp_path)
    info = {"url": "https://example.invalid/m.onnx", "page": "", "license": "MIT", "min_bytes": 10}
    path = models.download("anime_seg/x.onnx", info, opener=lambda req, timeout: _Resp(b"0123456789abc"))
    assert path == tmp_path / "anime_seg" / "x.onnx" and path.read_bytes() == b"0123456789abc"
    with pytest.raises(models.ModelError):
        models.download("anime_seg/y.onnx", info, opener=lambda req, timeout: _Resp(b"tiny"))
    assert not (tmp_path / "anime_seg" / "y.onnx").exists() and not (tmp_path / "anime_seg" / "y.onnx.part").exists()
    assert "anime_seg/x.onnx" in models.choices("person")


def _fake_onnx(path, kind):
    onnx = pytest.importorskip("onnx")
    pytest.importorskip("onnxruntime")
    from onnx import TensorProto, helper
    if kind == "person":
        node = helper.make_node("Slice", ["img", "starts", "ends", "axes"], ["mask"])
        inits = [helper.make_tensor("starts", TensorProto.INT64, [1], [0]),
                 helper.make_tensor("ends", TensorProto.INT64, [1], [1]),
                 helper.make_tensor("axes", TensorProto.INT64, [1], [1])]
        graph = helper.make_graph([node], "f", [helper.make_tensor_value_info("img", TensorProto.FLOAT, [1, 3, 1024, 1024])],
                                  [helper.make_tensor_value_info("mask", TensorProto.FLOAT, [1, 1, 1024, 1024])], inits)
    else:
        node = helper.make_node("ReduceMean", ["pixel_values"], ["predicted_depth"], axes=[1], keepdims=0)
        graph = helper.make_graph([node], "f", [helper.make_tensor_value_info("pixel_values", TensorProto.FLOAT, [1, 3, "h", "w"])],
                                  [helper.make_tensor_value_info("predicted_depth", TensorProto.FLOAT, [1, "h", "w"])])
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)])
    model.ir_version = 8
    path.parent.mkdir(parents=True, exist_ok=True)
    onnx.save(model, str(path))


def test_person_and_depth_nodes(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "LOCAL_DIR", tmp_path)
    pname, dname = spec.models_of("person")[0], spec.models_of("depth")[0]
    _fake_onnx(tmp_path / pname, "person")
    _fake_onnx(tmp_path / dname, "depth")
    img = Image.new("RGB", (64, 48), (0, 0, 0))
    ImageDraw.Draw(img).rectangle((0, 0, 31, 47), fill=(255, 255, 255))
    (m,) = nodes.MangaPersonMask().run(_tensor(img), pname, auto_download=False)
    assert tuple(m.shape) == (1, 48, 64) and m[0, 24, 5] > 0.9 and m[0, 24, 60] < 0.1
    (d,) = nodes.MangaDepthMask().run(_tensor(img), dname, auto_download=False)
    assert tuple(d.shape) == (1, 48, 64) and d[0, 24, 5] > 0.9 and d[0, 24, 60] < 0.1


def test_body_parts_node_without_face():
    pytest.importorskip("cv2")
    img = Image.new("RGB", (160, 240), (255, 255, 255))
    dr = ImageDraw.Draw(img)
    dr.rectangle((40, 20, 119, 69), fill=(40, 35, 50))
    dr.rectangle((40, 70, 119, 129), fill=(250, 205, 175))
    dr.rectangle((40, 130, 119, 229), fill=(60, 90, 170))
    person = Image.new("L", img.size, 0)
    ImageDraw.Draw(person).rectangle((40, 20, 119, 229), fill=255)
    skin, hair, clothes, prev = nodes.MangaBodyParts().run(_tensor(img), _mask(person), use_face_detect=False)
    assert hair[0, 40, 80] == 1 and skin[0, 100, 80] == 1 and clothes[0, 180, 80] == 1
    assert tuple(prev.shape) == (1, 240, 160, 3)


def test_style_nodes_match_core():
    from manga_screentone_pack.screentone import stylize
    img = Image.new("RGB", (120, 90), (200, 180, 160))
    ImageDraw.Draw(img).ellipse((20, 10, 100, 80), outline=(10, 10, 10), width=3)
    kw = dict(zip([n for n, _t, _o in spec.STYLE_FILTER_WIDGETS],
                  spec.widgets_from_style({"filter": "lineart", "keep_shading": 0.3}, spec.STYLE_FILTER_WIDGETS)))
    (out,) = nodes.MangaStyleFilter().run(_tensor(img), **kw)
    want = finish.apply_finish(img, {"mode": "off", "style": {"filter": "lineart", "keep_shading": 0.3}})
    assert np.allclose(out[0].numpy(), np.asarray(want, dtype=np.float32) / 255.0, atol=1 / 255)
    pk = dict(zip([n for n, _t, _o in spec.PAPER_WIDGETS],
                  spec.widgets_from_style({"paper": "aged", "paper_strength": 1.0, "outline": True}, spec.PAPER_WIDGETS)))
    (pap,) = nodes.MangaPaperTexture().run(_tensor(Image.new("RGB", (120, 90), "white")), line_source=_tensor(img), **pk)
    r, g, b = (pap[0, 45, 5].numpy() * 255).round()
    assert r > b                                                               # 泛黃
    assert pap[0, 45, 21].sum() < pap[0, 45, 60].sum()                         # 從 line_source 抓到的墨線


def test_style_example_wiring():
    wf = json.loads((PACK / "example_workflows" / "recipe_cel_washi.json").read_text(encoding="utf-8"))
    types = [n["type"] for n in wf["nodes"]]
    assert "MangaStyleFilter" in types and "MangaPaperTexture" in types
    note = next(n for n in wf["nodes"] if n.get("title") == "這組設定怎麼調")["widgets_values"][0]
    assert "賽璐璐平塗" in note and "和紙" in note
