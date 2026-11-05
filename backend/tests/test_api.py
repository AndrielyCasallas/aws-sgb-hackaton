import pytest

from app.core.database import get_session
from app.core.security import create_access_token, hash_password
from app.infrastructure.models.models import User, UserRole


async def create_user(client, role: UserRole, email: str) -> str:
    del client
    from app.main import app

    override = app.dependency_overrides[get_session]
    generator = override()
    session = await generator.__anext__()
    user = User(
        name=role.value,
        email=email,
        password_hash=hash_password("password123"),
        role=role,
    )
    session.add(user)
    await session.commit()
    token = create_access_token(user.id, user.role)
    await generator.aclose()
    return token


@pytest.mark.asyncio
async def test_api_key_is_required(client):
    response = await client.get("/health", headers={"X-API-Key": "wrong"})
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_creates_event_and_every_authenticated_role_reads_it(client):
    admin_token = await create_user(client, UserRole.admin, "admin@example.com")
    response = await client.post(
        "/api/v1/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Game Jam",
            "slug": "game-jam",
            "start_date": "2026-12-01T10:00:00",
            "end_date": "2026-12-03T18:00:00",
        },
    )
    assert response.status_code == 201
    event_id = response.json()["id"]

    for role, email in (
        (UserRole.participant, "participant@example.com"),
        (UserRole.jury, "jury@example.com"),
        (UserRole.admin, "second-admin@example.com"),
    ):
        token = await create_user(client, role, email)
        read_response = await client.get(
            "/api/v1/events",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert read_response.status_code == 200
        assert read_response.json()[0]["id"] == event_id


@pytest.mark.asyncio
async def test_only_admin_creates_events(client):
    for role, email in (
        (UserRole.participant, "participant2@example.com"),
        (UserRole.jury, "jury2@example.com"),
    ):
        token = await create_user(client, role, email)
        response = await client.post(
            "/api/v1/events",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "name": "Restricted",
                "slug": f"restricted-{role.value}",
                "start_date": "2026-12-01T10:00:00",
                "end_date": "2026-12-03T18:00:00",
            },
        )
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_project_creation_and_role_based_reading(client):
    admin_token = await create_user(client, UserRole.admin, "admin-project@example.com")
    event_response = await client.post(
        "/api/v1/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Project Jam",
            "slug": "project-jam",
            "start_date": "2026-12-01T10:00:00",
            "end_date": "2026-12-03T18:00:00",
        },
    )
    event_id = event_response.json()["id"]

    participant_token = await create_user(client, UserRole.participant, "owner@example.com")
    project_response = await client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {participant_token}"},
        json={
            "event_id": event_id,
            "title": "My Game",
            "description": "A small game",
            "repository_url": "https://github.com/example/my-game",
            "demo_url": "https://example.com/my-game",
        },
    )
    assert project_response.status_code == 201

    admin_project_response = await client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_id": event_id,
            "title": "Admin Game",
            "description": "An admin-created game",
            "repository_url": "https://github.com/example/admin-game",
            "demo_url": "https://example.com/admin-game",
        },
    )
    assert admin_project_response.status_code == 201

    participant_read = await client.get(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {participant_token}"},
    )
    assert participant_read.status_code == 403

    for role, email in (
        (UserRole.jury, "jury-project@example.com"),
        (UserRole.admin, "admin-read-project@example.com"),
    ):
        token = await create_user(client, role, email)
        response = await client.get(
            "/api/v1/projects",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert {project["title"] for project in response.json()} == {"My Game", "Admin Game"}


@pytest.mark.asyncio
async def test_login_returns_token_for_email(client):
    register_response = await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Login User",
            "email": "login@example.com",
            "password": "password123",
        },
    )
    assert register_response.status_code == 201

    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "login@example.com", "password": "password123"},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_only_jury_and_admin_can_evaluate_projects(client):
    admin_token = await create_user(client, UserRole.admin, "evaluation-admin@example.com")
    event_response = await client.post(
        "/api/v1/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Evaluation Jam",
            "slug": "evaluation-jam",
            "start_date": "2026-12-01T10:00:00",
            "end_date": "2026-12-03T18:00:00",
        },
    )
    project_response = await client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "event_id": event_response.json()["id"],
            "title": "Scored Game",
            "description": "A game to score",
            "repository_url": "https://github.com/example/scored-game",
            "demo_url": "https://example.com/scored-game",
        },
    )
    project_id = project_response.json()["id"]

    participant_token = await create_user(client, UserRole.participant, "evaluation-owner@example.com")
    forbidden = await client.post(
        f"/api/v1/projects/{project_id}/evaluations",
        headers={"Authorization": f"Bearer {participant_token}"},
        json={
            "criterion_one_score": 8,
            "criterion_two_score": 8,
            "criterion_three_score": 8,
            "criterion_four_score": 8,
        },
    )
    assert forbidden.status_code == 403

    jury_token = await create_user(client, UserRole.jury, "evaluation-jury@example.com")
    evaluated = await client.post(
        f"/api/v1/projects/{project_id}/evaluations",
        headers={"Authorization": f"Bearer {jury_token}"},
        json={
            "criterion_one_score": 8.5,
            "criterion_two_score": 7,
            "criterion_three_score": 9,
            "criterion_four_score": 8.5,
        },
    )
    assert evaluated.status_code == 201
    assert evaluated.json()["total_score"] == "33.00"

    updated = await client.post(
        f"/api/v1/projects/{project_id}/evaluations",
        headers={"Authorization": f"Bearer {jury_token}"},
        json={
            "criterion_one_score": 10,
            "criterion_two_score": 9,
            "criterion_three_score": 9,
            "criterion_four_score": 10,
        },
    )
    assert updated.status_code == 201
    assert updated.json()["total_score"] == "38.00"

    admin_evaluation = await client.post(
        f"/api/v1/projects/{project_id}/evaluations",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "criterion_one_score": 10,
            "criterion_two_score": 10,
            "criterion_three_score": 10,
            "criterion_four_score": 10,
        },
    )
    assert admin_evaluation.status_code == 201

    participant_projects = await client.get(
        "/api/v1/projects/mine",
        headers={"Authorization": f"Bearer {participant_token}"},
    )
    assert participant_projects.status_code == 200
    assert participant_projects.json() == []

    owner_projects = await client.get(
        "/api/v1/projects/mine",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert owner_projects.status_code == 200
    evaluations = await client.get(
        f"/api/v1/projects/{project_id}/evaluations",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert evaluations.status_code == 200
    assert len(evaluations.json()) == 2


@pytest.mark.asyncio
async def test_participant_can_see_own_project_evaluations_only(client):
    admin_token = await create_user(client, UserRole.admin, "results-admin@example.com")
    event_response = await client.post(
        "/api/v1/events",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "name": "Results Jam",
            "slug": "results-jam",
            "start_date": "2026-12-01T10:00:00",
            "end_date": "2026-12-03T18:00:00",
        },
    )
    participant_token = await create_user(client, UserRole.participant, "results-owner@example.com")
    project_response = await client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {participant_token}"},
        json={
            "event_id": event_response.json()["id"],
            "title": "My Results",
            "description": "A project with results",
            "repository_url": "https://github.com/example/results",
            "demo_url": "https://example.com/results",
        },
    )
    project_id = project_response.json()["id"]
    jury_token = await create_user(client, UserRole.jury, "results-jury@example.com")
    evaluation = await client.post(
        f"/api/v1/projects/{project_id}/evaluations",
        headers={"Authorization": f"Bearer {jury_token}"},
        json={
            "criterion_one_score": 8,
            "criterion_two_score": 9,
            "criterion_three_score": 7,
            "criterion_four_score": 10,
        },
    )
    assert evaluation.status_code == 201

    own_projects = await client.get(
        "/api/v1/projects/mine",
        headers={"Authorization": f"Bearer {participant_token}"},
    )
    assert own_projects.status_code == 200
    assert own_projects.json()[0]["id"] == project_id

    own_evaluations = await client.get(
        f"/api/v1/projects/{project_id}/evaluations",
        headers={"Authorization": f"Bearer {participant_token}"},
    )
    assert own_evaluations.status_code == 200
    assert own_evaluations.json()[0]["total_score"] == "34.00"


@pytest.mark.asyncio
async def test_only_admin_can_read_winners_by_category(client):
    admin_token = await create_user(client, UserRole.admin, "winners-admin@example.com")
    event_response = await client.post(
        "/api/v1/events",
        headers={"Authorization": "Bearer " + admin_token},
        json={
            "name": "Winners Jam",
            "slug": "winners-jam",
            "start_date": "2026-12-01T10:00:00",
            "end_date": "2026-12-03T18:00:00",
        },
    )
    participant_token = await create_user(client, UserRole.participant, "winners-owner@example.com")
    project_response = await client.post(
        "/api/v1/projects",
        headers={"Authorization": "Bearer " + participant_token},
        json={
            "event_id": event_response.json()["id"],
            "title": "Winning Game",
            "description": "A category winner",
            "repository_url": "https://github.com/example/winner",
            "demo_url": "https://example.com/winner",
        },
    )
    jury_token = await create_user(client, UserRole.jury, "winners-jury@example.com")
    evaluation = await client.post(
        f"/api/v1/projects/{project_response.json()['id']}/evaluations",
        headers={"Authorization": "Bearer " + jury_token},
        json={
            "criterion_one_score": 9,
            "criterion_two_score": 8,
            "criterion_three_score": 10,
            "criterion_four_score": 7,
        },
    )
    assert evaluation.status_code == 201

    forbidden = await client.get(
        "/api/v1/projects/winners",
        headers={"Authorization": "Bearer " + participant_token},
    )
    assert forbidden.status_code == 403

    winners = await client.get(
        "/api/v1/projects/winners",
        headers={"Authorization": "Bearer " + admin_token},
    )
    assert winners.status_code == 200
    assert {winner["category"] for winner in winners.json()} == {
        "Mejor videojuego",
        "Juego más creativo",
        "Mejor experiencia de juego",
        "Mejor diseño",
        "Mejor ejecución técnica y web",
    }
    awarded_projects = [
        winner["project"]["id"] for winner in winners.json() if winner["project"] is not None
    ]
    assert len(awarded_projects) == len(set(awarded_projects)) == 1
    assert winners.json()[0]["project"]["title"] == "Winning Game"
