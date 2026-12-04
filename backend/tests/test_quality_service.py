import pytest

from plumbline.features.quality.service import _utc_z, list_connectors


def _fake(name, module, extensions=(".x",)):
    cls = type("C", (), {"__module__": module})
    c = cls()
    c.name, c.extensions, c.contract_version = name, extensions, 1
    return c


def test_sorted_by_name_with_extensions_as_list():
    out = list_connectors(
        {
            "b": _fake("b", "third.party", (".b", ".bb")),
            "a": _fake("a", "third.party", (".a",)),
        }
    )

    assert [c["name"] for c in out] == ["a", "b"]
    assert out[1]["extensions"] == [".b", ".bb"]
    assert out[0]["contract_version"] == 1


def test_builtin_is_a_whole_segment_match():
    out = {
        c["name"]: c["builtin"]
        for c in list_connectors(
            {
                "in": _fake("in", "plumbline.connectors.builtin.x"),
                "extra": _fake("extra", "plumbline.connectors.builtin_extra"),
                "ext": _fake("ext", "acme.connector"),
            }
        )
    }

    assert out == {"in": True, "extra": False, "ext": False}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2026-01-01T09:00:00+00:00", "2026-01-01T09:00:00Z"),
        ("2026-01-01T09:00:00Z", "2026-01-01T09:00:00Z"),
        ("2026-01-01T09:00:00.123+00:00", "2026-01-01T09:00:00.123Z"),
        ("2026-01-01T09:00:00.123456+00:00", "2026-01-01T09:00:00.123456Z"),
        ("2026-01-01T09:00:00.000000+00:00", "2026-01-01T09:00:00.000000Z"),
        ("2026-01-01T09:00:00-00:00", "2026-01-01T09:00:00Z"),
        ("2026-01-01T09:00:00+05:30", "2026-01-01T03:30:00Z"),
        ("2026-01-01T09:00:00.25+05:30", "2026-01-01T03:30:00.25Z"),
        ("2026-01-01T09:00:00", "2026-01-01T09:00:00"),
        ("yesterday", "yesterday"),
    ],
)
def test_utc_z(text, expected):
    assert _utc_z(text) == expected
