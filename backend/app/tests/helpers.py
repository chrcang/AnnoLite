from fastapi.testclient import TestClient


def assert_success(response, status_code=200):
    assert response.status_code == status_code, response.text
    payload = response.json()
    assert payload["code"] == 0
    return payload["data"]


def login_headers(client: TestClient, username: str, password: str) -> dict:
    """Login and return Authorization headers using the JWT from the httpOnly cookie."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert_success(response)
    # Extract JWT from the httpOnly cookie, then clear cookies to avoid cross-user conflicts
    token = response.cookies.get("annolite_token")
    client.cookies.clear()
    return {"Authorization": f"Bearer {token}"} if token else {}


def login_headers_and_cookies(client: TestClient, username: str, password: str) -> tuple[dict, dict]:
    """Returns (headers, cookies) for the logged-in user."""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert_success(response)
    token = response.cookies.get("annolite_token")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    cookies = dict(response.cookies)
    return headers, cookies


def create_annotator(client: TestClient, admin_headers: dict) -> dict:
    response = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "username": "annotator01",
            "password": "Annotator123!",
            "display_name": "Annotator 01",
            "role": "annotator",
        },
    )
    return assert_success(response)


def create_project_with_text(client: TestClient, admin_headers: dict, name: str = "Test project") -> int:
    response = client.post(
        "/api/v1/projects",
        headers=admin_headers,
        json={"name": name, "required_annotations_per_item": 1, "allow_update_annotation": True},
    )
    project = assert_success(response)
    project_id = project["id"]
    response = client.post(
        f"/api/v1/projects/{project_id}/text-items/upload",
        headers=admin_headers,
        data={"has_header": "true", "content_column": "content", "external_id_column": "external_id"},
        files={"file": ("items.csv", b"external_id,content\n001,Hello world\n002,Test text\n", "text/csv")},
    )
    assert_success(response)
    return project_id


def assign_project(client: TestClient, admin_headers: dict, project_id: int, annotator_ids: list[int]) -> dict:
    response = client.put(
        f"/api/v1/projects/{project_id}/assignments",
        headers=admin_headers,
        json={"annotator_ids": annotator_ids},
    )
    return assert_success(response)
