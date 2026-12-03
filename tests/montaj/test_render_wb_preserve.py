"""Ağ balansı düzəlişi (wbPreserve) parlaqlığı saxlamalıdır: colortemperature pl=1 ilə."""
from montaj import render


def test_wb_preserve_adds_pl():
    f = render.color_filters({"temperature": 8000, "wbPreserve": True})
    assert "colortemperature=temperature=8000:pl=1" in f


def test_temperature_without_preserve_unchanged():
    f = render.color_filters({"temperature": 8000})
    assert "colortemperature=temperature=8000" in f
    assert not any(":pl=1" in x for x in f)
