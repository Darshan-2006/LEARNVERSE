"""End-to-end backend API verification tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register_and_headers(client: TestClient, email: str = "ada@learnverse.dev") -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Ada Lovelace",
            "password": "StrongPassword123!",
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["data"]["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_openapi(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    payload = health.json()
    assert payload["success"] is True
    assert payload["data"]["status"] == "healthy"

    openapi = client.get("/openapi.json")
    assert openapi.status_code == 200
    assert openapi.json()["info"]["title"] == "LEARNVERSE API"


def test_auth_lifecycle_and_user_isolation(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "euler@learnverse.dev",
            "full_name": "Leonhard Euler",
            "password": "EulerPassword123!",
        },
    )
    assert reg.status_code == 201
    tokens = reg.json()["data"]["tokens"]

    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["data"]["email"] == "euler@learnverse.dev"

    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    new_refresh = refresh_res.json()["data"]["refresh_token"]

    # Old refresh token must be revoked after rotation
    reused = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert reused.status_code == 401

    logout_res = client.post("/api/v1/auth/logout", json={"refresh_token": new_refresh})
    assert logout_res.status_code == 200


def test_catalog_and_knowledge_graph(client: TestClient) -> None:
    subjects = client.get("/api/v1/subjects")
    assert subjects.status_code == 200
    assert len(subjects.json()["data"]) >= 8

    sims = client.get("/api/v1/simulations")
    assert sims.status_code == 200
    assert len(sims.json()["data"]) >= 3

    graph = client.get("/api/v1/knowledge/graph")
    assert graph.status_code == 200
    data = graph.json()["data"]
    assert len(data["nodes"]) >= 10
    assert len(data["edges"]) >= 6


def test_tutor_conversation_and_honest_setup_state(client: TestClient) -> None:
    headers = _register_and_headers(client, "tutor_user@learnverse.dev")

    convo_res = client.post(
        "/api/v1/conversations",
        headers=headers,
        json={"title": "Vector Gradients Intuition", "tutor_mode": "tutor_me"},
    )
    assert convo_res.status_code == 201
    convo_id = convo_res.json()["data"]["id"]

    turn_res = client.post(
        f"/api/v1/tutor/conversations/{convo_id}/messages",
        headers=headers,
        json={"content": "Why is the gradient orthogonal to level curves?"},
    )
    assert turn_res.status_code == 201
    turn = turn_res.json()["data"]
    assert turn["engine_status"]["engine_ready"] is False
    assert turn["system_notice"]["status"] == "setup_required"

    # Another user cannot read this conversation
    other_headers = _register_and_headers(client, "other@learnverse.dev")
    forbidden = client.get(f"/api/v1/conversations/{convo_id}", headers=other_headers)
    assert forbidden.status_code == 403


def test_document_upload_lesson_quiz_and_library_flow(client: TestClient) -> None:
    headers = _register_and_headers(client, "scholar@learnverse.dev")

    upload = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={"file": ("notes.txt", b"Gradient descent follows -nabla f(x).", "text/plain")},
        data={"title": "Optimization Notes"},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["data"]["document"]["id"]

    lesson = client.post(
        "/api/v1/lessons",
        headers=headers,
        json={
            "title": "Directional Derivatives Visualized",
            "topic_prompt": "Geometric meaning of directional derivatives and gradients",
            "source_document_id": doc_id,
            "difficulty_level": "intermediate",
            "target_duration_minutes": 6,
        },
    )
    assert lesson.status_code == 201
    assert len(lesson.json()["data"]["lesson"]["chapters"]) >= 3

    quizzes = client.get("/api/v1/quizzes").json()["data"]
    assert len(quizzes) >= 1
    first_quiz = quizzes[0]

    attempt = client.post(
        f"/api/v1/quizzes/{first_quiz['id']}/attempts",
        headers=headers,
        json={
            "mode": "practice",
            "answers": [
                {
                    "question_id": first_quiz["questions"][0]["id"],
                    "selected_answer": "0",
                }
            ],
        },
    )
    assert attempt.status_code == 201
    assert attempt.json()["data"]["earned_points"] >= 1

    saved = client.post(
        "/api/v1/library/items",
        headers=headers,
        json={
            "item_type": "note",
            "title": "Gradient Theorem Note",
            "content_markdown": "$$\\nabla f(x, y) \\cdot u$$",
            "tags": ["calculus"],
        },
    )
    assert saved.status_code == 201

    summary = client.get("/api/v1/analytics/summary", headers=headers)
    assert summary.status_code == 200
    stats = summary.json()["data"]
    assert stats["documents_count"] == 1
    assert stats["lessons_count"] == 1
    assert stats["quiz_attempts_count"] == 1
    assert stats["saved_items_count"] == 1
