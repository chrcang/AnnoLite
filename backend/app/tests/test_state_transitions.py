from app.tests.helpers import assert_success, login_headers, create_annotator, create_project_with_text, assign_project


def activate_project(client, admin_headers, project_id):
    response = client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "active"})
    return assert_success(response)


def complete_all_text_items(client, admin_headers, project_id):
    items = assert_success(client.get(f"/api/v1/projects/{project_id}/text-items", headers=admin_headers))["items"]
    for item in items:
        assert_success(client.post(
            f"/api/v1/projects/{project_id}/annotations",
            headers=admin_headers,
            json={"text_item_id": item["id"], "label": "positive"},
        ))


# --- State transition tests ---

def test_draft_to_active_requires_text_items(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    response = client.post("/api/v1/projects", headers=admin_headers, json={"name": "Empty project", "required_annotations_per_item": 1})
    project = assert_success(response)
    response = client.patch(f"/api/v1/projects/{project['id']}/status", headers=admin_headers, json={"status": "active"})
    assert response.status_code == 400
    assert response.json()["code"] == 40903


def test_valid_transitions(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    project_id = create_project_with_text(client, admin_headers)

    # draft -> active
    p = assert_success(client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "active"}))
    assert p["status"] == "active"

    # active -> paused
    p = assert_success(client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "paused"}))
    assert p["status"] == "paused"

    # paused -> active
    p = assert_success(client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "active"}))
    assert p["status"] == "active"

    complete_all_text_items(client, admin_headers, project_id)

    # active -> completed
    p = assert_success(client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "completed"}))
    assert p["status"] == "completed"

    # completed -> archived
    p = assert_success(client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "archived"}))
    assert p["status"] == "archived"


def test_invalid_transitions_rejected(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    project_id = create_project_with_text(client, admin_headers)

    # draft -> completed (invalid)
    response = client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "completed"})
    assert response.status_code == 400

    # draft -> paused (invalid)
    response = client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "paused"})
    assert response.status_code == 400

    # Activate for next tests
    activate_project(client, admin_headers, project_id)

    # active -> draft (invalid)
    response = client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "draft"})
    assert response.status_code == 400

    # active -> completed before all text items are annotated (invalid)
    response = client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "completed"})
    assert response.status_code == 400
    assert response.json()["code"] == 40903

    complete_all_text_items(client, admin_headers, project_id)

    # Complete and test archived immutability
    assert_success(client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "completed"}))
    assert_success(client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "archived"}))

    # archived -> anything (invalid)
    response = client.patch(f"/api/v1/projects/{project_id}/status", headers=admin_headers, json={"status": "active"})
    assert response.status_code == 400


# --- Annotation tests ---

def test_submit_and_update_annotation(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    annotator = create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")
    project_id = create_project_with_text(client, admin_headers)
    assign_project(client, admin_headers, project_id, [annotator["id"]])
    activate_project(client, admin_headers, project_id)

    next_item = assert_success(client.get(f"/api/v1/projects/{project_id}/annotations/next", headers=annotator_headers))
    text_item_id = next_item["text_item"]["id"]

    # Submit annotation
    ann = assert_success(client.post(
        f"/api/v1/projects/{project_id}/annotations",
        headers=annotator_headers,
        json={"text_item_id": text_item_id, "label": "positive", "elapsed_ms": 1000},
    ))
    assert ann["label"] == "positive"
    assert "comment" in ann
    assert "progress" in ann

    # Update annotation
    updated = assert_success(client.put(
        f"/api/v1/annotations/{ann['id']}",
        headers=annotator_headers,
        json={"label": "negative", "comment": "changed my mind"},
    ))
    assert updated["label"] == "negative"
    assert updated["comment"] == "changed my mind"
    assert "progress" in updated
    assert updated["progress"]["my_completed"] == ann["progress"]["my_completed"]


def test_duplicate_annotation_rejected_when_update_disabled(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    annotator = create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")

    # Create project with allow_update_annotation=False
    response = client.post(
        "/api/v1/projects", headers=admin_headers,
        json={"name": "No update project", "required_annotations_per_item": 1, "allow_update_annotation": False},
    )
    project = assert_success(response)
    project_id = project["id"]
    assign_project(client, admin_headers, project_id, [annotator["id"]])
    client.post(
        f"/api/v1/projects/{project_id}/text-items/upload",
        headers=admin_headers,
        data={"has_header": "true", "content_column": "content", "external_id_column": "external_id"},
        files={"file": ("items.csv", b"external_id,content\n001,Hello\n", "text/csv")},
    )
    activate_project(client, admin_headers, project_id)

    next_item = assert_success(client.get(f"/api/v1/projects/{project_id}/annotations/next", headers=annotator_headers))
    text_item_id = next_item["text_item"]["id"]

    # First annotation succeeds
    assert_success(client.post(
        f"/api/v1/projects/{project_id}/annotations",
        headers=annotator_headers,
        json={"text_item_id": text_item_id, "label": "positive"},
    ))

    # Second annotation rejected
    response = client.post(
        f"/api/v1/projects/{project_id}/annotations",
        headers=annotator_headers,
        json={"text_item_id": text_item_id, "label": "negative"},
    )
    assert response.status_code == 409


def test_annotator_cannot_update_others_annotation(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    annotator1 = create_annotator(client, admin_headers)
    response = client.post(
        "/api/v1/users", headers=admin_headers,
        json={"username": "annotator02", "password": "Annotator123!", "display_name": "Annotator 02", "role": "annotator"},
    )
    annotator2 = assert_success(response)
    ann1_headers = login_headers(client, "annotator01", "Annotator123!")
    ann2_headers = login_headers(client, "annotator02", "Annotator123!")

    project_id = create_project_with_text(client, admin_headers, "Shared project")
    assign_project(client, admin_headers, project_id, [annotator1["id"], annotator2["id"]])
    activate_project(client, admin_headers, project_id)

    next_item = assert_success(client.get(f"/api/v1/projects/{project_id}/annotations/next", headers=ann1_headers))
    text_item_id = next_item["text_item"]["id"]

    ann = assert_success(client.post(
        f"/api/v1/projects/{project_id}/annotations",
        headers=ann1_headers,
        json={"text_item_id": text_item_id, "label": "positive"},
    ))

    # annotator02 cannot update annotator01's annotation
    response = client.put(f"/api/v1/annotations/{ann['id']}", headers=ann2_headers, json={"label": "negative"})
    assert response.status_code == 403


def test_annotation_on_inactive_project_rejected(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    annotator = create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")
    project_id = create_project_with_text(client, admin_headers)
    assign_project(client, admin_headers, project_id, [annotator["id"]])

    # Project is still draft, not active — annotator has no access
    response = client.get(f"/api/v1/projects/{project_id}/annotations/next", headers=annotator_headers)
    assert response.status_code == 403


# --- Upload edge cases ---

def test_upload_txt_file(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    response = client.post("/api/v1/projects", headers=admin_headers, json={"name": "TXT project", "required_annotations_per_item": 1})
    project = assert_success(response)

    response = client.post(
        f"/api/v1/projects/{project['id']}/text-items/upload",
        headers=admin_headers,
        data={"has_header": "false", "content_column": "content", "external_id_column": "external_id"},
        files={"file": ("items.txt", b"Line one\nLine two\nLine three\n", "text/plain")},
    )
    upload = assert_success(response)
    assert upload["inserted_count"] == 3


def test_upload_empty_file_rejected(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    response = client.post("/api/v1/projects", headers=admin_headers, json={"name": "Empty upload", "required_annotations_per_item": 1})
    project = assert_success(response)

    response = client.post(
        f"/api/v1/projects/{project['id']}/text-items/upload",
        headers=admin_headers,
        data={"has_header": "true", "content_column": "content", "external_id_column": "external_id"},
        files={"file": ("empty.csv", b"external_id,content\n", "text/csv")},
    )
    assert response.status_code == 400


def test_upload_duplicate_content_deduplicated(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    response = client.post("/api/v1/projects", headers=admin_headers, json={"name": "Dedup project", "required_annotations_per_item": 1})
    project = assert_success(response)

    response = client.post(
        f"/api/v1/projects/{project['id']}/text-items/upload",
        headers=admin_headers,
        data={"has_header": "true", "content_column": "content", "external_id_column": "external_id"},
        files={"file": ("dup.csv", b"external_id,content\n001,Same text\n002,Same text\n", "text/csv")},
    )
    upload = assert_success(response)
    assert upload["inserted_count"] == 1
    assert upload["duplicate_count"] == 1


# --- User management tests ---

def test_create_and_disable_user(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    user = assert_success(client.post(
        "/api/v1/users", headers=admin_headers,
        json={"username": "testuser", "password": "Test1234!", "display_name": "Test", "role": "annotator"},
    ))
    assert user["is_active"] is True

    # Disable user
    result = assert_success(client.patch(f"/api/v1/users/{user['id']}/status", headers=admin_headers, json={"is_active": False}))
    assert result["is_active"] is False

    # Disabled user cannot login
    response = client.post("/api/v1/auth/login", json={"username": "testuser", "password": "Test1234!"})
    assert response.status_code == 403


def test_duplicate_username_rejected(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    assert_success(client.post(
        "/api/v1/users", headers=admin_headers,
        json={"username": "duplicate", "password": "Test1234!", "role": "annotator"},
    ))
    response = client.post(
        "/api/v1/users", headers=admin_headers,
        json={"username": "duplicate", "password": "Test1234!", "role": "annotator"},
    )
    assert response.status_code == 409
