from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.models.enums import SprintStatus, StateCategory
from app.models.project import Project
from app.models.sprint import Sprint, WorkflowState
from app.schemas.sprint import SprintCreate, SprintUpdate


def make_project(key="SPR"):
    return Project(name="Sprint Project", key=key)


def test_sprint_defaults_to_planned(db):
    project = make_project()
    db.add(project)
    db.flush()
    sprint = Sprint(project_id=project.id, name="Sprint 1")
    db.add(sprint)
    db.flush()
    assert sprint.status == SprintStatus.PLANNED
    assert sprint.created_at is not None


def test_workflow_states_ordered_by_position(db):
    project = make_project("WFS")
    db.add(project)
    db.flush()
    db.add_all([
        WorkflowState(project_id=project.id, name="Done", category=StateCategory.DONE, position=2),
        WorkflowState(project_id=project.id, name="To Do", category=StateCategory.TO_DO, position=0),
        WorkflowState(project_id=project.id, name="In Progress", category=StateCategory.IN_PROGRESS, position=1),
    ])
    db.flush()
    names = db.scalars(
        select(WorkflowState.name)
        .where(WorkflowState.project_id == project.id)
        .order_by(WorkflowState.position)
    ).all()
    assert names == ["To Do", "In Progress", "Done"]


def test_deleting_project_deletes_sprints_and_states(db):
    project = make_project("DEL")
    db.add(project)
    db.flush()
    db.add(Sprint(project_id=project.id, name="Sprint 1"))
    db.add(WorkflowState(project_id=project.id, name="To Do"))
    db.flush()
    db.refresh(project)
    db.delete(project)
    db.flush()
    assert db.scalars(select(Sprint)).all() == []
    assert db.scalars(select(WorkflowState)).all() == []


def test_sprint_create_rejects_end_before_start():
    start = datetime(2026, 12, 14, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        SprintCreate(
            project_id="00000000-0000-0000-0000-000000000001",
            name="Sprint 1",
            start_date=start,
            end_date=start - timedelta(days=1),
        )


def test_sprint_create_rejects_end_equal_to_start():
    start = datetime(2026, 12, 14, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        SprintCreate(
            project_id="00000000-0000-0000-0000-000000000001",
            name="Sprint 1",
            start_date=start,
            end_date=start,
        )


def test_sprint_create_accepts_valid_dates():
    start = datetime(2026, 12, 14, tzinfo=timezone.utc)
    sprint = SprintCreate(
        project_id="00000000-0000-0000-0000-000000000001",
        name="Sprint 1",
        start_date=start,
        end_date=start + timedelta(days=14),
    )
    assert sprint.end_date > sprint.start_date


def test_sprint_update_all_fields_optional():
    assert SprintUpdate().status is None