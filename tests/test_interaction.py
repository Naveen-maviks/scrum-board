from sqlalchemy import select

from app.models.interaction import Attachment, Comment
from app.models.project import Project
from app.models.sprint import WorkflowState
from app.models.user import User
from app.models.work_item import WorkItem
from app.schemas.work_item import WorkItemDetailResponse


def make_item(db):
    """Create a project, board column, reporter and one ticket."""
    project = Project(name="Interaction Project", key="INT")
    reporter = User(
        email="int-reporter@acme.com", password_hash="hashed", full_name="Reporter"
    )
    db.add_all([project, reporter])
    db.flush()
    state = WorkflowState(project_id=project.id, name="To Do")
    db.add(state)
    db.flush()
    item = WorkItem(
        project_id=project.id,
        ticket_key="INT-1",
        title="Login screen",
        status_id=state.id,
        reporter_id=reporter.id,
    )
    db.add(item)
    db.flush()
    return item, reporter


def test_add_comment_and_read_back(db):
    item, reporter = make_item(db)
    db.add(Comment(work_item_id=item.id, author_id=reporter.id, body="Started work"))
    db.flush()
    db.refresh(item)
    assert len(item.comments) == 1
    assert item.comments[0].body == "Started work"
    assert item.comments[0].author is reporter
    assert item.comments[0].created_at is not None


def test_add_attachment_and_read_back(db):
    item, reporter = make_item(db)
    db.add(
        Attachment(
            work_item_id=item.id,
            uploaded_by_id=reporter.id,
            file_name="design.png",
            s3_url="https://example.com/design.png",
            file_size_bytes=204800,
            mime_type="image/png",
        )
    )
    db.flush()
    db.refresh(item)
    assert len(item.attachments) == 1
    assert item.attachments[0].file_name == "design.png"
    assert item.attachments[0].uploader is reporter


def test_deleting_item_deletes_comments_and_attachments(db):
    item, reporter = make_item(db)
    db.add(Comment(work_item_id=item.id, author_id=reporter.id, body="Note"))
    db.add(
        Attachment(
            work_item_id=item.id,
            uploaded_by_id=reporter.id,
            file_name="a.txt",
            s3_url="https://example.com/a.txt",
            file_size_bytes=10,
            mime_type="text/plain",
        )
    )
    db.flush()
    db.refresh(item)
    db.delete(item)
    db.flush()
    assert db.scalars(select(Comment)).all() == []
    assert db.scalars(select(Attachment)).all() == []


def test_detail_response_nests_related_data(db):
    item, reporter = make_item(db)
    db.add(Comment(work_item_id=item.id, author_id=reporter.id, body="Looks good"))
    db.add(
        Attachment(
            work_item_id=item.id,
            uploaded_by_id=reporter.id,
            file_name="spec.pdf",
            s3_url="https://example.com/spec.pdf",
            file_size_bytes=2048,
            mime_type="application/pdf",
        )
    )
    db.flush()
    db.refresh(item)
    detail = WorkItemDetailResponse.model_validate(item)
    assert detail.ticket_key == "INT-1"
    assert detail.reporter.email == "int-reporter@acme.com"
    assert detail.assignee is None
    assert detail.comments[0].body == "Looks good"
    assert detail.comments[0].author.full_name == "Reporter"
    assert detail.attachments[0].file_name == "spec.pdf"