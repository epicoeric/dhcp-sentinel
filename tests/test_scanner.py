from sensor.app.scanner import _option_map


def test_option_map_accepts_latin1_bytes() -> None:
    mapped = _option_map([("hostname", b"Jos\xe9")])
    assert mapped["hostname"] == "Jos\u00e9"


def test_option_map_normalizes_nested_values() -> None:
    mapped = _option_map([("vendor_specific", [b"abc", b"\xff\xfe"])])
    assert mapped["vendor_specific"] == ["abc", "\u00ff\u00fe"]
