
def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Hello"}


def test_create_test_user(test_user):
    assert test_user.id is not None
    assert test_user.email == "test@example.com"
    assert test_user.role == "applicant"
    assert test_user.is_active is True


def test_auth_token(auth_token):
    assert auth_token is not None
    assert isinstance(auth_token, str)
    assert len(auth_token) > 0


def test_get_loan_status_with_valid_token(client, auth_token):
    response = client.get(
        "/api/v1/loan-status/",
        headers={"Authorization": f"Bearer {auth_token}"}
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["data"] == []


def test_get_loan_status_without_token(client):
    response = client.get("/api/v1/loan-status/")

    assert response.status_code == 401
    assert response.json()["success"] is False


def test_get_loan_status_with_invalid_token(client):
    response = client.get(
        "/api/v1/loan-status/",
        headers={"Authorization": "Bearer invalid_token"}
    )

    assert response.status_code == 401
    assert response.json()["message"] == "Invalid or expired token"


def test_get_nonexistent_loan_status(client, auth_token):
    response = client.get(
        "/api/v1/loan-status/99999",
        headers={"Authorization": f"Bearer {auth_token}"}
    )

    assert response.status_code == 404
    assert response.json()["message"] == "Loan status not found"


def test_applicant_cannot_update_loan_status(client, auth_token):
    response = client.patch(
        "/api/v1/loan-status/99999/status",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={"loan_status": "Approved"}
    )

    assert response.status_code == 403
    assert response.json()["message"] == (
        "You do not have permission to perform this action"
    )
