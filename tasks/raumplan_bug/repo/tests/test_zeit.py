import pytest

from raumplan import zeit


def test_parse_und_fmt():
    assert zeit.parse("09:30") == 570
    assert zeit.fmt(570) == "09:30"
    assert zeit.parse("24:00") == 1440


@pytest.mark.parametrize("text", ["25:00", "12:60", "24:01"])
def test_ungueltige_uhrzeit(text):
    with pytest.raises(ValueError):
        zeit.parse(text)
