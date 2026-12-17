from datetime import timedelta

import pytest

from app.services.password_reset_service import (
    ResetTokenError,
    consume_reset_token,
    find_valid_reset_token,
    generate_reset_token,
)
from app.utils.datetime_utils import utc_now


def test_full_reset_flow(client, db, seeded_admin, app):
    r = client.post("/auth/forgot", data={"email": "admin@example.com"})
    assert r.status_code == 302
    reset = db.password_resets.find_one({"user_id": {"$exists": True}})
    assert reset is not None


def test_forgot_generic_message_for_unknown_email(client):
    r = client.post("/auth/forgot", data={"email": "nope@example.com"})
    assert r.status_code == 302


def test_reset_token_single_use(db, seeded_admin, app):
    user = db.users.find_one({"username": "admin"})
    token = generate_reset_token(db, user["_id"], 3600)
    client = db.client  # MongoClient que creó el Database
    consume_reset_token(db, client, token, "newlongpassword")
    with pytest.raises(ResetTokenError):
        consume_reset_token(db, client, token, "anotherpassw0rd")


def test_reset_token_expired(db, seeded_admin):
    user = db.users.find_one({"username": "admin"})
    token = generate_reset_token(db, user["_id"], 1)
    db.password_resets.update_one(
        {"user_id": user["_id"]},
        {"$set": {"expires_at": utc_now() - timedelta(hours=1)}},
    )
    assert find_valid_reset_token(db, token) is None


def test_reset_invalid_token_redirects(client):
    r = client.get("/auth/reset/noexiste", follow_redirects=False)
    assert r.status_code == 302
    assert "/auth/login" in r.headers["Location"]


def test_reset_bumps_session_version(db, seeded_admin, app):
    user = db.users.find_one({"username": "admin"})
    before = user["session_version"]
    token = generate_reset_token(db, user["_id"], 3600)
    consume_reset_token(db, db.client, token, "newlongpassword")
    after = db.users.find_one({"_id": user["_id"]})["session_version"]
    assert after == before + 1