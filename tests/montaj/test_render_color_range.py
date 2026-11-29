"""Tam diapazonlu (iPhone yuvj420p) mənbə render-də məhdud diapazona çevrilməlidir — əks halda video qırmızımtıl/kontrastlı çıxır."""
from montaj import render


def test_full_range_source_is_converted_to_limited():
    m = {"pixFmt": "yuvj420p", "hdr": False}
    assert render.is_full_range(m)
    assert render.input_color(m) == [render.FULL_TO_LIMITED]


def test_limited_range_source_untouched():
    assert render.input_color({"pixFmt": "yuv420p", "hdr": False}) == []


def test_hdr_source_uses_tonemap_only():
    assert render.input_color({"pixFmt": "yuv420p10le", "hdr": True}) == [render.HDR_TO_SDR]


def test_video_chain_starts_with_range_conversion():
    c = {"srcIn": 0.0, "srcOut": 2.0, "frame": None, "adjust": {}}
    m = {"pixFmt": "yuvj420p", "width": 1080, "height": 1920, "fps": 30.0, "fpsRate": "30/1"}
    chain = render.video_chain(c, m, 1080, 1920, "30/1", False, 60)
    assert chain.startswith(render.FULL_TO_LIMITED)
