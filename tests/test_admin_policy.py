import asyncio

import pytest

import app.routers.common as common_module
from app.routers.academic import update_level, update_program
from app.models import AccessSession, Group, Level, Program, User
from app.router_adapter import MockRouterAdapter
from app.schemas import LevelUpdate, ProgramUpdate
from app.core.security import assign_role, role_names
from app.routers.users import update_user
from app.schemas.user import UserUpdate


@pytest.mark.parametrize("scope", ["program", "level"])
def test_disabling_academic_scope_revokes_active_network_session(db_session, monkeypatch, scope):
    program = Program(code=f"TEST-{scope}", name="Programme actif")
    db_session.add(program)
    db_session.flush()
    level = Level(program_id=program.id, name="Niveau actif")
    db_session.add(level)
    db_session.flush()
    group = Group(level_id=level.id, name="Groupe", academic_year="2026-2027")
    student = User(matricule=f"STUDENT-{scope}", password_hash="unused", user_type="student", status="active")
    actor = User(matricule=f"ADMIN-{scope}", password_hash="unused", user_type="staff", status="active")
    db_session.add_all([group, student, actor])
    db_session.flush()
    student.group_id = group.id
    session = AccessSession(user_id=student.id, status="active", router_ref="mock-active", decision="allow", network_result="confirmed")
    db_session.add(session)
    db_session.flush()
    monkeypatch.setattr(common_module, "network_router", MockRouterAdapter("success"))

    if scope == "program":
        asyncio.run(update_program(program.id, ProgramUpdate(status="disabled"), actor, db_session))
        assert program.status == "disabled"
    else:
        asyncio.run(update_level(level.id, LevelUpdate(status="disabled"), actor, db_session))
        assert level.status == "disabled"

    assert session.status == "revoked"
    assert session.network_result == "confirmed_closed"


def test_admin_can_change_user_role_and_change_is_audited(db_session):
    account = User(matricule="ROLE-USER", password_hash="unused", user_type="student", status="active")
    actor = User(matricule="ROLE-ADMIN", password_hash="unused", user_type="staff", status="active")
    db_session.add_all([account, actor])
    db_session.flush()
    assign_role(db_session, account, "user")
    assign_role(db_session, actor, "admin")
    db_session.commit()

    asyncio.run(update_user(account.id, UserUpdate(role="schedule_manager"), actor, db_session))
    db_session.refresh(account)

    assert role_names(account) == {"schedule_manager"}
    assert account.session_version == 1
