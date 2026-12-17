import pytest
from app.utils.rnc import RNCError, compute_check_digit, normalize_rnc, validate_rnc


@pytest.mark.parametrize("value", ["131880681", "1-31-88068-1", " 131880681 "])
def test_normalize(value):
    assert normalize_rnc(value) == "131880681"


def test_compute_check_digit():
    assert compute_check_digit("13188068") == 1


def test_validate_ok():
    assert validate_rnc("131880681") == "131880681"


@pytest.mark.parametrize("value", ["", "123", "abcdefghi", "131880682"])
def test_invalid(value):
    with pytest.raises(RNCError):
        validate_rnc(value)