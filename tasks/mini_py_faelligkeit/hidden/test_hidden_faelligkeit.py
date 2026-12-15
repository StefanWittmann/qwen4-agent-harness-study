from datetime import date

import pytest

from fristen import plus_monate


@pytest.mark.parametrize("start, monate, ziel", [
    (date(2026, 3, 15), 1, date(2026, 4, 15)),
    (date(2026, 11, 10), 2, date(2027, 1, 10)),
    (date(2026, 5, 20), 24, date(2028, 5, 20)),
    (date(2026, 1, 31), 1, date(2026, 2, 28)),
    (date(2028, 1, 31), 1, date(2028, 2, 29)),
    (date(2026, 3, 31), 1, date(2026, 4, 30)),
])
def test_plus_monate(start, monate, ziel):
    assert plus_monate(start, monate) == ziel
