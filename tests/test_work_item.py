import uuid

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.models.enums import WorkItemPriority, WorkItemType
from app.models.project import Project
from app.models.sprint import Sprint, WorkflowState
from app.models.user import User
from app.models.work_item import WorkItem
from app.schemas.work_item import WorkItemCreate, WorkItemUpdate


def make_basics(db):
    """Create the project, board column and reporter every ticket needs."""
    project = Project(name="Work Project", key="WRK")
    reporter = User(
        email="reporter@acme.com", password_hash="hashed", full_name="Reporter"
    )
    db.add_all([project, reporter])
    db.flush()
    state = WorkflowState(project_id=project.id, name="To Do")
    db.add(state)
    db.flush()
    return project, state, reporter


def make_item(project, state, reporter, key="WRK-1", **kwargs):
    return WorkItem(
        project_id=project.id,
        ticket_key=key,
        title="Login screen",
        status_id=state.id,
        reporter_id=reporter.id,
        **kwargs,
    )


def test_work_item_defaults(db):
    project, state, reporter = make_basics(db)
    item = make_item(project, state, reporter)
    db.add(item)
    db.flush()
    assert item.item_type == WorkItemType.STORY
    assert item.priority == WorkItemPriority.MEDIUM
    assert item.created_at is not None


def test_ticket_key_must_be_unique(db):
    project, state, reporter = make_basics(db)
    db.add(make_item(project, state, reporter, key="WRK-1"))
    db.flush()
    db.add(make_item(project, state, reporter, key="WRK-1"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_parent_child_link(db):
    project, state, reporter = make_basics(db)
    epic = make_item(project, state, reporter, key="WRK-1", item_type=WorkItemType.EPIC)
    db.add(epic)
    db.flush()
    story = make_item(project, state, reporter, key="WRK-2", parent_id=epic.id)
    db.add(story)
    db.flush()
    db.refresh(epic)
    assert story in epic.children
    assert story.parent is epic


def test_item_without_sprint_is_in_backlog(db):
    project, state, reporter = make_basics(db)
    item = make_item(project, state, reporter)
    db.add(item)
    db.flush()
    assert item.sprint_id is None


def test_item_can_be_assigned_to_sprint(db):
    project, state, reporter = make_basics(db)
    sprint = Sprint(project_id=project.id, name="Sprint 1")
    db.add(sprint)
    db.flush()
    item = make_item(project, state, reporter, sprint_id=sprint.id)
    db.add(item)
    db.flush()
    db.refresh(sprint)
    assert item in sprint.work_items


def test_deleting_assignee_sets_assignee_to_null(db):
    project, state, reporter = make_basics(db)
    assignee = User(
        email="assignee@acme.com", password_hash="hashed", full_name="Assignee"
    )
    db.add(assignee)
    db.flush()
    item = make_item(project, state, reporter, assignee_id=assignee.id)
    db.add(item)
    db.flush()
    db.delete(assignee)
    db.flush()
    db.refresh(item)
    assert item.assignee_id is None


def _create(points):
    return WorkItemCreate(
        project_id=uuid.uuid4(),
        title="Login screen",
        status_id=uuid.uuid4(),
        story_points=points,
    )


@pytest.mark.parametrize("points", [0, 5, 100, None])
def test_story_points_accepts_valid_values(points):
    assert _create(points).story_points == points


@pytest.mark.parametrize("points", [-1, 101, 150])
def test_story_points_rejects_invalid_values(points):
    with pytest.raises(ValidationError):
        _create(points)


def test_work_item_create_defaults():
    item = _create(None)
    assert item.item_type == WorkItemType.STORY
    assert item.priority == WorkItemPriority.MEDIUM


def test_work_item_create_rejects_short_title():
    with pytest.raises(ValidationError):
        WorkItemCreate(
            project_id=uuid.uuid4(), title="ab", status_id=uuid.uuid4()
        )


def test_work_item_update_all_fields_optional():
    assert WorkItemUpdate().title is None