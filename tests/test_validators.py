import pytest

from app.utils.validators import (
    normalize_email,
    normalize_username,
    validate_email,
    validate_password,
    validate_username,
)


@pytest.mark.parametrize("value", ["admin", "user.name-01", "abc", "u_1"])
def test_username_valid(value):
    validate_username(value)


@pytest.mark.parametrize("value", ["", "ab", "Admin", "user name", "-bad", "user@x"])
def test_username_invalid(value):
    with pytest.raises(ValueError):
        validate_username(value)


@pytest.mark.parametrize("value", ["user@example.com", "a.b+tag@sub.example.org"])
def test_email_valid(value):
    validate_email(value)


@pytest.mark.parametrize("value", ["", "no-at-sign", "a@b", "@example.com"])
def test_email_invalid(value):
    with pytest.raises(ValueError):
        validate_email(value)


def test_password_min_length():
    with pytest.raises(ValueError):
        validate_password("short")
    validate_password("longenoughpass")


def test_normalize():
    assert normalize_username("  Admin ") == "admin"
    assert normalize_email("  User@Example.COM ") == "user@example.com"