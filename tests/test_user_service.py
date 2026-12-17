import pytest

from app.services.auth_service import authenticate
from app.services.role_service import get_role_by_code, seed_system_roles
from app.services.user_service import (
    UserServiceError,
    change_password,
    create_user,
    deactivate_user,
)
from app.utils.security import verify_password


@pytest.fixture()
def role_id(db):
    seed_system_roles(db)
    return get_role_by_code(db, "admin")["_id"]


def test_create_user_hashes_password(db, role_id):
    uid = create_user(
        db,
        username="Admin",
        email="ADMIN@Example.COM",
        password="longenoughpass",
        full_name="Admin User",
        role_id=role_id,
    )
    user = db.users.find_one({"_id": uid})
    assert user["username"] == "admin"
    assert user["email"] == "admin@example.com"
    assert user["password_hash"] != "longenoughpass"
    assert verify_password("longenoughpass", user["password_hash"])
    assert user["active"] is True
    assert user["session_version"] == 1


def test_create_user_rejects_duplicate(db, role_id):
    create_user(
        db,
        username="admin",
        email="a@example.com",
        password="longenoughpass",
        full_name="A",
        role_id=role_id,
    )
    with pytest.raises(UserServiceError):
        create_user(
            db,
            username="admin",
            email="b@example.com",
            password="longenoughpass",
            full_name="B",
            role_id=role_id,
        )
    with pytest.raises(UserServiceError):
        create_user(
            db,
            username="other",
            email="A@example.com",
            password="longenoughpass",
            full_name="C",
            role_id=role_id,
        )


def test_create_user_rejects_invalid_role(db, role_id):
    from bson import ObjectId

    with pytest.raises(UserServiceError):
        create_user(
            db,
            username="usr",
            email="usr@example.com",
            password="longenoughpass",
            full_name="U",
            role_id=ObjectId(),
        )


def test_change_password_increments_session_version(db, role_id):
    uid = create_user(
        db,
        username="usr",
        email="usr@example.com",
        password="longenoughpass",
        full_name="U",
        role_id=role_id,
    )
    change_password(db, uid, "evenlongerpassword")
    user = db.users.find_one({"_id": uid})
    assert user["session_version"] == 2
    assert verify_password("evenlongerpassword", user["password_hash"])


def test_deactivate_user(db, role_id):
    uid = create_user(
        db,
        username="usr",
        email="usr@example.com",
        password="longenoughpass",
        full_name="U",
        role_id=role_id,
    )
    deactivate_user(db, uid)
    user = db.users.find_one({"_id": uid})
    assert user["active"] is False
    assert user["session_version"] == 2


def test_authenticate_success(db, role_id):
    create_user(
        db,
        username="usr",
        email="usr@example.com",
        password="longenoughpass",
        full_name="U",
        role_id=role_id,
    )
    user, reason = authenticate(db, "usr", "longenoughpass")
    assert reason == "ok"
    assert user["username"] == "usr"


def test_authenticate_wrong_password(db, role_id):
    create_user(
        db,
        username="usr",
        email="usr@example.com",
        password="longenoughpass",
        full_name="U",
        role_id=role_id,
    )
    user, reason = authenticate(db, "usr", "wrongpass")
    assert user is None
    assert reason == "invalid"


def test_authenticate_lockout_after_failures(db, role_id):
    create_user(
        db,
        username="usr",
        email="usr@example.com",
        password="longenoughpass",
        full_name="U",
        role_id=role_id,
    )
    for _ in range(5):
        authenticate(db, "usr", "wrongpass")
    user, reason = authenticate(db, "usr", "longenoughpass")
    assert user is None
    assert reason == "locked"


def test_authenticate_inactive_user(db, role_id):
    uid = create_user(
        db,
        username="usr",
        email="usr@example.com",
        password="longenoughpass",
        full_name="U",
        role_id=role_id,
    )
    deactivate_user(db, uid)
    user, reason = authenticate(db, "usr", "longenoughpass")
    assert user is None
    assert reason == "inactive"