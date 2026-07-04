from datetime import date

import pytest

from eurojackpotoracle.models import DrawRecord


def test_draw_record_valid() -> None:
    draw = DrawRecord(
        draw_date=date(2024, 1, 5),
        main_numbers=[44, 3, 11, 24, 36],
        euro_numbers=[10, 4],
    )
    assert draw.main_numbers == [3, 11, 24, 36, 44]
    assert draw.euro_numbers == [4, 10]


def test_draw_record_duplicate_main_rejected() -> None:
    with pytest.raises(ValueError):
        DrawRecord(
            draw_date=date(2024, 1, 5),
            main_numbers=[1, 1, 2, 3, 4],
            euro_numbers=[1, 2],
        )


def test_draw_record_main_out_of_range_rejected() -> None:
    with pytest.raises(ValueError):
        DrawRecord(
            draw_date=date(2024, 1, 5),
            main_numbers=[1, 2, 3, 4, 51],
            euro_numbers=[1, 2],
        )


def test_draw_record_euro_out_of_range_rejected() -> None:
    with pytest.raises(ValueError):
        DrawRecord(
            draw_date=date(2024, 1, 5),
            main_numbers=[1, 2, 3, 4, 5],
            euro_numbers=[1, 13],
        )
