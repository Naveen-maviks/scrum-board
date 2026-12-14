import pytest

from app.models.enums import (
    SprintStatus,
    StateCategory,
    UserRole,
    WorkItemPriority,
    WorkItemType,
)


def test_user_role_members():
    assert {r.name for r in UserRole} == {
        "ADMIN", "PRODUCT_OWNER", "SCRUM_MASTER", "DEVELOPER"
    }


def test_work_item_type_members():
    assert {t.name for t in WorkItemType} == {"EPIC", "STORY", "TASK", "BUG"}


def test_work_item_priority_members():
    assert {p.name for p in WorkItemPriority} == {"LOW", "MEDIUM", "HIGH", "URGENT"}


def test_sprint_status_members():
    assert {s.name for s in SprintStatus} == {"PLANNED", "ACTIVE", "COMPLETED"}


def test_state_category_members():
    assert {c.name for c in StateCategory} == {"TO_DO", "IN_PROGRESS", "DONE"}


def test_enum_values_are_strings():
    assert UserRole.ADMIN == "ADMIN"
    assert isinstance(WorkItemType.EPIC, str)
    assert WorkItemPriority.URGENT.value == "URGENT"


def test_invalid_value_raises_value_error():
    with pytest.raises(ValueError):
        UserRole("SUPERUSER")