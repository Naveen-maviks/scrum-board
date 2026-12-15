import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.enums import UserRole
from app.models.project import Project, ProjectMember
from app.models.user import User
from app.schemas.project import ProjectCreate


def make_user(email):
    return User(email=email, password_hash="hashed", full_name="Test User")


def make_project(key="MOB", name="Mobile App"):
    return Project(name=name, key=key)


def test_create_project(db):
    project = make_project()
    db.add(project)
    db.flush()
    assert project.id is not None
    assert project.created_at is not None


def test_duplicate_project_key_fails(db):
    db.add(make_project("DUP"))
    db.flush()
    db.add(make_project("DUP", name="Other"))
    with pytest.raises(IntegrityError):
        db.flush()


@pytest.mark.parametrize("key", ["MOB", "SCRUM", "AB", "ABCDEFGHIJ"])
def test_project_create_accepts_valid_key(key):
    assert ProjectCreate(name="App", key=key).key == key


@pytest.mark.parametrize("key", ["mob", "M", "PROJ1", "ABCDEFGHIJK"])
def test_project_create_rejects_invalid_key(key):
    with pytest.raises(ValidationError):
        ProjectCreate(name="App", key=key)


def test_user_in_many_projects_and_project_has_many_users(db):
    u1, u2 = make_user("u1@acme.com"), make_user("u2@acme.com")
    p1, p2 = make_project("ONE"), make_project("TWO")
    db.add_all([u1, u2, p1, p2])
    db.flush()
    db.add_all([
        ProjectMember(project_id=p1.id, user_id=u1.id),
        ProjectMember(project_id=p2.id, user_id=u1.id),
        ProjectMember(project_id=p1.id, user_id=u2.id, member_role=UserRole.SCRUM_MASTER),
    ])
    db.flush()
    db.refresh(u1)
    db.refresh(p1)
    assert len(u1.project_memberships) == 2
    assert len(p1.members) == 2


def test_same_user_cannot_join_project_twice(db):
    user, project = make_user("dup@acme.com"), make_project("TWICE")
    db.add_all([user, project])
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id))
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id))
    with pytest.raises(IntegrityError):
        db.flush()


def test_deleting_project_deletes_memberships(db):
    user, project = make_user("del@acme.com"), make_project("GONE")
    db.add_all([user, project])
    db.flush()
    db.add(ProjectMember(project_id=project.id, user_id=user.id))
    db.flush()
    db.refresh(project)
    db.delete(project)
    db.flush()
    assert db.scalars(select(ProjectMember)).all() == []