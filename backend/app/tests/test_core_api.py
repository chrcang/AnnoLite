from fastapi import FastAPI, Response
from fastapi.testclient import TestClient

from app.middleware.csrf import CSRFMiddleware, generate_csrf_token, _set_csrf_cookie
from app.tests.helpers import assert_success, login_headers, create_annotator, assign_project


def test_health_does_not_expose_database_state(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_csrf_token_is_echoed_without_rotation_after_authenticated_response():
    app = FastAPI()
    app.add_middleware(CSRFMiddleware, enabled=True)

    @app.post("/api/v1/auth/login")
    def login(response: Response):
        token = generate_csrf_token()
        _set_csrf_cookie(response, token, secure=False)
        return {"csrf_token": token}

    @app.get("/api/v1/auth/me")
    def get_me():
        return {"ok": True}

    @app.post("/api/v1/mutate")
    def mutate():
        return {"ok": True}

    client = TestClient(app)

    login_response = client.post("/api/v1/auth/login")
    csrf_token = login_response.json()["csrf_token"]
    assert client.cookies.get("annolite_csrf") == csrf_token

    sync_response = client.get("/api/v1/auth/me")
    assert sync_response.headers["x-csrf-token"] == csrf_token
    assert client.cookies.get("annolite_csrf") == csrf_token

    mutate_response = client.post(
        "/api/v1/mutate",
        headers={"X-CSRF-Token": csrf_token},
    )
    assert mutate_response.status_code == 200
    assert mutate_response.json() == {"ok": True}
    assert mutate_response.headers["x-csrf-token"] == csrf_token
    assert client.cookies.get("annolite_csrf") == csrf_token


def _create_active_project(client, admin_headers):
    response = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={
            "name": "Sentiment project",
            "description": "Core API test project",
            "required_annotations_per_item": 1,
            "allow_update_annotation": True,
        },
    )
    project = assert_success(response)
    project_id = project["id"]
    response = client.post(
        f"/api/v1/projects/{project_id}/text-items/upload",
        headers=admin_headers,
        data={"has_header": "true", "content_column": "content", "external_id_column": "external_id"},
        files={"file": ("items.csv", b"external_id,content\n001,Great product\n", "text/csv")},
    )
    upload = assert_success(response)
    assert upload["inserted_count"] == 1
    response = client.patch(
        f"/api/v1/projects/{project_id}/status",
        headers=admin_headers,
        json={"status": "active"},
    )
    assert_success(response)
    return project_id


def test_login_project_upload_annotation_and_stats_flow(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    annotator = create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")

    project_id = _create_active_project(client, admin_headers)
    assignment = assign_project(client, admin_headers, project_id, [annotator["id"]])
    assert assignment["annotators"][0]["id"] == annotator["id"]

    admin_projects = assert_success(
        client.get("/api/v1/projects", headers=admin_headers)
    )
    assert admin_projects["total"] == 1
    assert admin_projects["items"][0]["id"] == project_id

    annotator_projects = assert_success(
        client.get("/api/v1/projects", headers=annotator_headers)
    )
    assert annotator_projects["total"] == 1
    assert annotator_projects["items"][0]["status"] == "active"

    next_item = assert_success(
        client.get(
            f"/api/v1/projects/{project_id}/annotations/next",
            headers=annotator_headers,
        )
    )
    text_item_id = next_item["text_item"]["id"]

    annotation = assert_success(
        client.post(
            f"/api/v1/projects/{project_id}/annotations",
            headers=annotator_headers,
            json={
                "text_item_id": text_item_id,
                "label": "positive",
                "elapsed_ms": 1200,
            },
        )
    )
    assert annotation["text_item_id"] == text_item_id
    assert annotation["label"] == "positive"

    progress = assert_success(
        client.get(
            f"/api/v1/projects/{project_id}/stats/progress",
            headers=admin_headers,
        )
    )
    assert progress["total_items"] == 1
    assert progress["completed_items"] == 1
    assert progress["submitted_annotations"] == 1

    labels = assert_success(
        client.get(
            f"/api/v1/projects/{project_id}/stats/label-distribution",
            headers=admin_headers,
        )
    )
    assert labels["total"] == 1
    assert labels["labels"][0]["label"] == "positive"


def test_annotator_project_status_filter_excludes_annotated_projects_with_other_status(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    annotator = create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")

    project_id = _create_active_project(client, admin_headers)
    assign_project(client, admin_headers, project_id, [annotator["id"]])
    next_item = assert_success(
        client.get(
            f"/api/v1/projects/{project_id}/annotations/next",
            headers=annotator_headers,
        )
    )
    text_item_id = next_item["text_item"]["id"]
    assert_success(
        client.post(
            f"/api/v1/projects/{project_id}/annotations",
            headers=annotator_headers,
            json={"text_item_id": text_item_id, "label": "positive"},
        )
    )
    assert_success(
        client.patch(
            f"/api/v1/projects/{project_id}/status",
            headers=admin_headers,
            json={"status": "completed"},
        )
    )

    unfiltered = assert_success(client.get("/api/v1/projects", headers=annotator_headers))
    assert unfiltered["total"] == 1
    assert unfiltered["items"][0]["id"] == project_id
    assert unfiltered["items"][0]["status"] == "completed"

    active_projects = assert_success(
        client.get("/api/v1/projects?status=active", headers=annotator_headers)
    )
    assert active_projects["total"] == 0
    assert active_projects["items"] == []

    draft_projects = assert_success(
        client.get("/api/v1/projects?status=draft", headers=annotator_headers)
    )
    assert draft_projects["total"] == 0
    assert draft_projects["items"] == []


def test_project_list_rejects_invalid_status_filter(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")

    response = client.get("/api/v1/projects?status=invalid", headers=admin_headers)

    assert response.status_code == 422


def test_annotator_cannot_use_admin_project_endpoints(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")

    response = client.post(
        "/api/v1/projects",
        headers=annotator_headers,
        json={"name": "Forbidden project"},
    )

    assert response.status_code == 403
    payload = response.json()
    assert payload["code"] == 40301


def test_unassigned_annotator_cannot_access_active_project(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")

    project_id = _create_active_project(client, admin_headers)

    projects = assert_success(client.get("/api/v1/projects", headers=annotator_headers))
    assert projects["total"] == 0
    assert projects["items"] == []

    response = client.get(
        f"/api/v1/projects/{project_id}/annotations/next",
        headers=annotator_headers,
    )
    assert response.status_code == 403
    assert response.json()["code"] == 40301


def test_removed_assignment_blocks_active_project_even_with_existing_annotation(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    annotator = create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")

    project_id = _create_active_project(client, admin_headers)
    assign_project(client, admin_headers, project_id, [annotator["id"]])
    next_item = assert_success(
        client.get(
            f"/api/v1/projects/{project_id}/annotations/next",
            headers=annotator_headers,
        )
    )
    assert_success(
        client.post(
            f"/api/v1/projects/{project_id}/annotations",
            headers=annotator_headers,
            json={"text_item_id": next_item["text_item"]["id"], "label": "positive"},
        )
    )

    assign_project(client, admin_headers, project_id, [])

    projects = assert_success(client.get("/api/v1/projects", headers=annotator_headers))
    assert projects["total"] == 0
    response = client.get(
        f"/api/v1/projects/{project_id}/annotations/next",
        headers=annotator_headers,
    )
    assert response.status_code == 403


def test_auth_failures_return_business_response(client):
    response = client.get("/api/v1/projects")
    assert response.status_code == 401
    assert response.json() == {"code": 40101, "message": "未登录", "data": None}

    response = client.get(
        "/api/v1/projects",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401
    payload = response.json()
    assert payload["code"] == 40102
    assert payload["data"] is None


def test_upload_rejects_overlong_text_item(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    response = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={
            "name": "Upload validation",
            "required_annotations_per_item": 1,
            "allow_update_annotation": True,
        },
    )
    project = assert_success(response)

    overlong_content = "a" * 2001
    response = client.post(
        f"/api/v1/projects/{project['id']}/text-items/upload",
        headers=admin_headers,
        data={
            "has_header": "true",
            "content_column": "content",
            "external_id_column": "external_id",
        },
        files={
            "file": (
                "items.csv",
                f"external_id,content\n001,{overlong_content}\n".encode("utf-8"),
                "text/csv",
            )
        },
    )

    upload = assert_success(response)
    assert upload["inserted_count"] == 0
    assert upload["invalid_count"] == 1
    assert upload["errors"][0]["reason"] == "content 超过 2000 字符"


def test_admin_can_unskip_text_item(client):
    admin_headers = login_headers(client, "admin", "Admin123456!")
    annotator = create_annotator(client, admin_headers)
    annotator_headers = login_headers(client, "annotator01", "Annotator123!")

    project_id = _create_active_project(client, admin_headers)
    assign_project(client, admin_headers, project_id, [annotator["id"]])
    next_item = assert_success(
        client.get(
            f"/api/v1/projects/{project_id}/annotations/next",
            headers=annotator_headers,
        )
    )
    text_item_id = next_item["text_item"]["id"]

    skip_result = assert_success(
        client.post(
            f"/api/v1/projects/{project_id}/annotations/skip",
            headers=annotator_headers,
            json={"text_item_id": text_item_id},
        )
    )
    assert skip_result["status"] == "skipped"
    assert_success(
        client.get(
            f"/api/v1/projects/{project_id}/annotations/next",
            headers=annotator_headers,
        )
    )["text_item"] is None

    restore_result = assert_success(
        client.post(
            f"/api/v1/projects/{project_id}/text-items/{text_item_id}/unskip",
            headers=admin_headers,
        )
    )
    assert restore_result == {"text_item_id": text_item_id, "status": "pending"}

    restored_next = assert_success(
        client.get(
            f"/api/v1/projects/{project_id}/annotations/next",
            headers=annotator_headers,
        )
    )
    assert restored_next["text_item"]["id"] == text_item_id
