import pytest

from app.services.role_service import (
    RoleServiceError,
    create_role,
    get_role_by_code,
    seed_system_roles,
)


def test_seed_creates_all_system_roles(db):
    result = seed_system_roles(db)
    assert result["created"] == 5
    assert result["updated"] == 0
    codes = {r["code"] for r in db.roles.find({}, {"code": 1})}
    assert codes == {"admin", "contador", "vendedor", "pagos", "cajero"}


def test_seed_is_idempotent(db):
    seed_system_roles(db)
    result = seed_system_roles(db)
    assert result["created"] == 0
    assert result["updated"] == 5


def test_admin_has_all_permissions(db):
    seed_system_roles(db)
    admin = get_role_by_code(db, "admin")
    assert "usuarios:view" in admin["permissions"]
    assert "pos:descuentos" in admin["permissions"]
    assert "contabilidad:void" in admin["permissions"]


def test_create_custom_role(db):
    rid = create_role(
        db, code="auditor", name="Auditor", permissions=["auditoria:view"]
    )
    assert db.roles.find_one({"_id": rid})["code"] == "auditor"


def test_create_duplicate_role(db):
    create_role(db, code="x1", name="X1", permissions=[])
    with pytest.raises(RoleServiceError):
        create_role(db, code="x1", name="X1", permissions=[])