import pytest
from datetime import timedelta
from app.core.config import settings, validate_jwt_secret_key
from app.core.security import get_password_hash, verify_password, create_access_token, verify_token, _encode_jwt
from app.core.exceptions import BusinessError, ErrorCode
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.user import User
from app.models.text_item import TextItem
from app.repositories import user_repo, project_repo, text_item_repo, annotation_repo
from app.services import project_service, annotation_service, auth_service, upload_service
from app.utils.csv_parser import parse_csv, parse_txt
from app.utils.date import _utcnow


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture
def admin_user(db):
    user = User(
        username="admin",
        password_hash=get_password_hash("Admin123456!"),
        display_name="Admin",
        role="admin",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def annotator_user(db):
    user = User(
        username="annotator",
        password_hash=get_password_hash("Annotator123!"),
        display_name="Annotator",
        role="annotator",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# --- Security tests ---

def test_password_hash_and_verify():
    password = "SecurePass123!"
    hashed = get_password_hash(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong", hashed) is False


def test_jwt_token_create_and_verify():
    data = {"sub": "1", "username": "admin", "role": "admin"}
    token = create_access_token(data)
    payload = verify_token(token)
    assert payload is not None
    assert payload["sub"] == "1"
    assert payload["username"] == "admin"
    assert payload["iss"] == settings.jwt_issuer
    assert payload["aud"] == settings.jwt_audience


def test_jwt_token_invalid():
    payload = verify_token("invalid.token.here")
    assert payload is None


def test_jwt_token_rejects_missing_or_wrong_issuer_audience():
    data = {"sub": "1", "username": "admin", "role": "admin"}

    missing_claims_token = _encode_jwt(data, settings.jwt_secret_key)
    assert verify_token(missing_claims_token) is None

    wrong_issuer_token = _encode_jwt(
        {**data, "iss": "other-service", "aud": settings.jwt_audience},
        settings.jwt_secret_key,
    )
    assert verify_token(wrong_issuer_token) is None

    wrong_audience_token = _encode_jwt(
        {**data, "iss": settings.jwt_issuer, "aud": "other-api"},
        settings.jwt_secret_key,
    )
    assert verify_token(wrong_audience_token) is None


@pytest.mark.parametrize(
    "secret",
    [
        "",
        " ",
        "short-secret",
        "dev-secret-change-in-production",
        "DEV-SECRET-CHANGE-IN-PRODUCTION",
        "dev-secret-change-in-production ",
        " dev-secret-change-in-production",
    ],
)
def test_jwt_secret_validation_rejects_weak_values(secret):
    with pytest.raises(RuntimeError):
        validate_jwt_secret_key(secret)


def test_jwt_secret_validation_accepts_strong_value():
    secret = "strong-test-jwt-secret-key-32bytes"
    assert validate_jwt_secret_key(secret) == secret


# --- Repository tests ---

def test_user_repo_create_and_get(db, admin_user):
    found = user_repo.get_by_username(db, "admin")
    assert found is not None
    assert found.id == admin_user.id
    assert found.display_name == "Admin"


def test_user_repo_update_status(db, admin_user):
    user = user_repo.update_status(db, admin_user.id, False)
    assert user is not None
    assert user.is_active is False


def test_project_repo_create_and_get(db, admin_user):
    project = project_repo.create(db, name="Test", description="Desc", required_annotations_per_item=1, allow_update_annotation=True, created_by=admin_user.id)
    assert project.id is not None
    assert project.status == "draft"

    found = project_repo.get_by_id(db, project.id)
    assert found is not None
    assert found.name == "Test"


def test_project_repo_update(db, admin_user):
    project = project_repo.create(db, name="Old Name", created_by=admin_user.id)
    updated = project_repo.update(db, project.id, name="New Name")
    assert updated.name == "New Name"


def test_project_repo_update_clear_description(db, admin_user):
    project = project_repo.create(db, name="Test", description="Has desc", created_by=admin_user.id)
    updated = project_repo.update(db, project.id, description=None)
    assert updated.description is None


def test_text_item_repo_bulk_create(db, admin_user):
    project = project_repo.create(db, name="Test", created_by=admin_user.id)
    items = [{"content": "Hello", "external_id": "001"}, {"content": "World", "external_id": "002"}]
    inserted, duplicate, invalid, errors = text_item_repo.bulk_create(db, project.id, items)
    assert inserted == 2
    assert duplicate == 0
    assert invalid == 0


def test_text_item_repo_duplicate_detection(db, admin_user):
    project = project_repo.create(db, name="Test", created_by=admin_user.id)
    items = [{"content": "Same", "external_id": "001"}, {"content": "Same", "external_id": "002"}]
    inserted, duplicate, _, _ = text_item_repo.bulk_create(db, project.id, items)
    assert inserted == 1
    assert duplicate == 1


def test_text_item_repo_content_validation(db, admin_user):
    project = project_repo.create(db, name="Test", created_by=admin_user.id)
    items = [{"content": "", "external_id": "001"}, {"content": "a" * 2001, "external_id": "002"}]
    inserted, _, invalid, errors = text_item_repo.bulk_create(db, project.id, items)
    assert inserted == 0
    assert invalid == 2


def test_annotation_repo_create_and_count(db, admin_user, annotator_user):
    project = project_repo.create(db, name="Test", created_by=admin_user.id)
    items = [{"content": "Text 1", "external_id": "001"}]
    text_item_repo.bulk_create(db, project.id, items)
    text_item = db.query(TextItem).first()

    ann = annotation_repo.create(db, project_id=project.id, text_item_id=text_item.id, annotator_id=annotator_user.id, label="positive")
    assert ann.id is not None

    count = annotation_repo.count_by_text_item(db, text_item.id)
    assert count == 1

    count = annotation_repo.count_by_annotator_in_project(db, project.id, annotator_user.id)
    assert count == 1


def test_annotation_repo_label_distribution(db, admin_user, annotator_user):
    project = project_repo.create(db, name="Test", created_by=admin_user.id)
    text_item_repo.bulk_create(db, project.id, [{"content": "T1"}, {"content": "T2"}])
    items = db.query(TextItem).all()

    annotation_repo.create(db, project_id=project.id, text_item_id=items[0].id, annotator_id=annotator_user.id, label="positive")
    annotation_repo.create(db, project_id=project.id, text_item_id=items[1].id, annotator_id=annotator_user.id, label="negative")

    dist = annotation_repo.get_label_distribution(db, project.id)
    dist_dict = {label: count for label, count in dist}
    assert dist_dict["positive"] == 1
    assert dist_dict["negative"] == 1


# --- Service tests ---

def test_project_service_state_transitions(db, admin_user):
    project = project_repo.create(db, name="Test", required_annotations_per_item=1, created_by=admin_user.id)
    text_item_repo.bulk_create(db, project.id, [{"content": "Hello"}])

    # draft -> active
    p = project_service.update_status(db, project.id, "active")
    assert p.status == "active"

    # active -> paused
    p = project_service.update_status(db, project.id, "paused")
    assert p.status == "paused"

    # paused -> active
    p = project_service.update_status(db, project.id, "active")
    assert p.status == "active"

    text_item = db.query(TextItem).filter(TextItem.project_id == project.id).first()
    annotation_service.submit_annotation(db, project.id, admin_user, text_item.id, "positive", None, None)

    # active -> completed
    p = project_service.update_status(db, project.id, "completed")
    assert p.status == "completed"

    # completed -> archived
    p = project_service.update_status(db, project.id, "archived")
    assert p.status == "archived"


def test_project_service_invalid_transitions(db, admin_user):
    project = project_repo.create(db, name="Test", required_annotations_per_item=1, created_by=admin_user.id)
    text_item_repo.bulk_create(db, project.id, [{"content": "Hello"}])

    with pytest.raises(BusinessError):
        project_service.update_status(db, project.id, "completed")

    with pytest.raises(BusinessError):
        project_service.update_status(db, project.id, "paused")

    project_service.update_status(db, project.id, "active")

    with pytest.raises(BusinessError):
        project_service.update_status(db, project.id, "draft")

    with pytest.raises(BusinessError):
        project_service.update_status(db, project.id, "completed")


def test_annotation_service_submit_and_update(db, admin_user, annotator_user):
    project = project_repo.create(db, name="Test", required_annotations_per_item=1, allow_update_annotation=True, created_by=admin_user.id)
    text_item_repo.bulk_create(db, project.id, [{"content": "Hello"}])
    project_service.update_status(db, project.id, "active")
    text_item = db.query(TextItem).first()

    result = annotation_service.submit_annotation(db, project.id, annotator_user, text_item.id, "positive", None, 1000)
    assert result["label"] == "positive"
    assert result["comment"] is None
    assert "progress" in result

    updated = annotation_service.update_annotation(db, result["id"], annotator_user, "negative", "revised")
    assert updated["label"] == "negative"
    assert updated["comment"] == "revised"
    assert "progress" in updated


def test_annotation_service_update_missing_annotation_uses_annotation_error_code(db, annotator_user):
    with pytest.raises(BusinessError) as exc_info:
        annotation_service.update_annotation(db, 999999, annotator_user, "negative", None)

    assert exc_info.value.code == ErrorCode.ANNOTATION_NOT_FOUND
    assert exc_info.value.status_code == 404


def test_annotation_service_submit_to_inactive_project(db, admin_user, annotator_user):
    project = project_repo.create(db, name="Test", required_annotations_per_item=1, created_by=admin_user.id)
    text_item_repo.bulk_create(db, project.id, [{"content": "Hello"}])
    text_item = db.query(TextItem).first()

    with pytest.raises(BusinessError):
        annotation_service.submit_annotation(db, project.id, annotator_user, text_item.id, "positive", None, None)


def test_skipped_text_item_can_be_restored(db, admin_user, annotator_user):
    project = project_repo.create(db, name="Test", required_annotations_per_item=1, created_by=admin_user.id)
    text_item_repo.bulk_create(db, project.id, [{"content": "Hello"}])
    project_service.update_status(db, project.id, "active")
    text_item = db.query(TextItem).filter(TextItem.project_id == project.id).first()

    skip_result = annotation_service.skip_text_item(db, project.id, annotator_user, text_item.id)
    assert skip_result["status"] == "skipped"
    db.refresh(text_item)
    assert text_item.status == "skipped"
    assert annotation_service.get_next_text(db, project.id, annotator_user)["text_item"] is None

    restore_result = annotation_service.unskip_text_item(db, project.id, admin_user, text_item.id)
    assert restore_result["status"] == "pending"
    db.refresh(text_item)
    assert text_item.status == "pending"
    next_item = annotation_service.get_next_text(db, project.id, annotator_user)["text_item"]
    assert next_item["id"] == text_item.id


def test_auth_service_login(db, admin_user):
    result = auth_service.login(db, "admin", "Admin123456!")
    assert "access_token" in result
    assert result["user"]["username"] == "admin"


def test_auth_service_wrong_password(db, admin_user):
    with pytest.raises(BusinessError):
        auth_service.login(db, "admin", "wrong")


def test_auth_service_locks_account_after_repeated_failures(db, admin_user):
    for _ in range(settings.auth_max_failed_attempts):
        with pytest.raises(BusinessError):
            auth_service.login(db, "admin", "wrong")

    db.refresh(admin_user)
    assert admin_user.failed_login_attempts == settings.auth_max_failed_attempts
    assert admin_user.locked_until is not None

    with pytest.raises(BusinessError) as exc_info:
        auth_service.login(db, "admin", "Admin123456!")

    assert exc_info.value.code == ErrorCode.NO_PERMISSION
    assert exc_info.value.status_code == 403


def test_auth_service_success_clears_failed_attempts(db, admin_user):
    with pytest.raises(BusinessError):
        auth_service.login(db, "admin", "wrong")

    db.refresh(admin_user)
    assert admin_user.failed_login_attempts == 1

    result = auth_service.login(db, "admin", "Admin123456!")
    assert result["user"]["username"] == "admin"
    db.refresh(admin_user)
    assert admin_user.failed_login_attempts == 0
    assert admin_user.locked_until is None


def test_auth_service_expired_lockout_allows_new_attempt_window(db, admin_user):
    admin_user.failed_login_attempts = settings.auth_max_failed_attempts
    admin_user.locked_until = _utcnow() - timedelta(minutes=1)
    db.commit()

    with pytest.raises(BusinessError):
        auth_service.login(db, "admin", "wrong")

    db.refresh(admin_user)
    assert admin_user.failed_login_attempts == 1
    assert admin_user.locked_until is None


def test_auth_service_missing_user_still_verifies_password(db, admin_user, monkeypatch):
    checked_hashes = []

    def fake_verify_password(plain_password, hashed_password):
        checked_hashes.append(hashed_password)
        return False

    monkeypatch.setattr(auth_service, "verify_password", fake_verify_password)

    with pytest.raises(BusinessError):
        auth_service.login(db, "missing-user", "wrong")

    assert checked_hashes == [auth_service._DUMMY_PASSWORD_HASH]


def test_auth_service_disabled_user(db, admin_user):
    admin_user.is_active = False
    db.commit()
    with pytest.raises(BusinessError):
        auth_service.login(db, "admin", "Admin123456!")


def test_upload_service_rejects_binary_content_with_csv_extension(db, admin_user):
    project = project_repo.create(db, name="Upload validation", created_by=admin_user.id)

    with pytest.raises(BusinessError) as exc_info:
        upload_service.upload_text_items(
            db,
            project.id,
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR",
            "items.csv",
        )

    assert exc_info.value.code == ErrorCode.FILE_FORMAT_ERROR


def test_upload_service_rejects_csv_without_content_column(db, admin_user):
    project = project_repo.create(db, name="Upload validation", created_by=admin_user.id)

    with pytest.raises(BusinessError) as exc_info:
        upload_service.upload_text_items(
            db,
            project.id,
            b"external_id,title\n001,Missing content column\n",
            "items.csv",
            has_header=True,
            content_column="content",
        )

    assert exc_info.value.code == ErrorCode.FILE_FORMAT_ERROR


# --- CSV parser tests ---

def test_parse_csv_with_header():
    text = "external_id,content\n001,Hello world\n002,Test text\n"
    items = parse_csv(text, has_header=True, content_column="content", external_id_column="external_id")
    assert len(items) == 2
    assert items[0]["content"] == "Hello world"
    assert items[0]["external_id"] == "001"


def test_parse_csv_without_header():
    text = "Hello world\nTest text\n"
    items = parse_csv(text, has_header=False)
    assert len(items) == 2
    assert items[0]["content"] == "Hello world"


def test_parse_txt():
    text = "Line one\nLine two\n\nLine three\n"
    items = parse_txt(text)
    assert len(items) == 3


def test_parse_csv_empty():
    items = parse_csv("", has_header=True)
    assert len(items) == 0


def test_parse_csv_missing_content_column():
    text = "id,name\n001,Hello\n"
    items = parse_csv(text, has_header=True, content_column="content")
    assert len(items) == 1
    assert items[0]["content"] == "001"  # falls back to first column
