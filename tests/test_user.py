import uuid

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.models.enums import UserRole
from app.models.user import User
from app.schemas.auth import UserCreate, UserLogin, UserResponse


def make_user(email="ravi@acme.com"):
    return User(email=email, password_hash="hashed", full_name="Ravi Kumar")


def test_create_and_read_user(db):
    user = make_user()
    db.add(user)
    db.flush()
    db.refresh(user)
    assert isinstance(user.id, uuid.UUID)
    assert user.email == "ravi@acme.com"
    assert user.created_at is not None


def test_user_defaults(db):
    user = make_user()
    db.add(user)
    db.flush()
    assert user.role == UserRole.DEVELOPER
    assert user.is_active is True


def test_duplicate_email_raises(db):
    db.add(make_user("same@acme.com"))
    db.flush()
    db.add(make_user("same@acme.com"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_user_create_rejects_bad_email():
    with pytest.raises(ValidationError):
        UserCreate(email="not-an-email", full_name="Ravi", password="password123")


@pytest.mark.parametrize("password", ["short", "x" * 65])
def test_user_create_rejects_bad_password_length(password):
    with pytest.raises(ValidationError):
        UserCreate(email="a@b.com", full_name="Ravi", password=password)


def test_user_create_accepts_valid_data():
    u = UserCreate(email="a@b.com", full_name="Ravi", password="password123")
    assert u.role == UserRole.DEVELOPER


def test_user_login_requires_valid_email():
    with pytest.raises(ValidationError):
        UserLogin(email="bad", password="x")


def test_user_response_has_no_password_hash():
    assert "password_hash" not in UserResponse.model_fields