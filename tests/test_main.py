from models.user import User
from models.loan_application import LoanApplication
from utils.security import hash_password
from utils.token import create_access_token, create_refresh_token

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


def test_signup_rejects_role_mass_assignment(client):
    response = client.post(
        "/api/v1/auth/signup",
        json={
            "full_name": "Hacker",
            "email": "hacker@example.com",
            "password": "Hacker@123",
            "role": "admin"
        }
    )

    assert response.status_code == 422
    assert response.json()["success"] is False
    assert response.json()["message"] == "Validation failed"



def test_signup_rejects_is_active_mass_assignment(client):
    response = client.post(
        "/api/v1/auth/signup",
        json={
            "full_name": "Hacker",
            "email": "hacker2@example.com",
            "password": "Hacker@123",
            "is_active": False
        }
    )

    assert response.status_code == 422
    assert response.json()["success"] is False
    assert response.json()["message"] == "Validation failed"


def test_create_loan_rejects_user_id_mass_assignment(client, auth_token):
    response = client.post(
        "/api/v1/loan-applications/",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "loan_type": "Home",
            "loan_amount": 500000,
            "address": {
                "city": "Indore",
                "state": "Madhya Pradesh",
                "pincode": "452001"
            },
            "user_id": 999
        }
    )

    assert response.status_code == 422
    assert response.json()["success"] is False

def test_create_loan_rejects_status_mass_assignment(client, auth_token):
    response = client.post(
        "/api/v1/loan-applications/",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "loan_type": "Home",
            "loan_amount": 500000,
            "address": {
                "city": "Indore",
                "state": "Madhya Pradesh",
                "pincode": "452001"
            },
            "loan_status": "Approved"
        }
    )

    assert response.status_code == 422
    assert response.json()["success"] is False


def test_update_loan_rejects_user_id_mass_assignment(client, auth_token):
    response = client.patch(
        "/api/v1/loan-applications/99999",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "user_id": 999
        }
    )

    assert response.status_code == 422
    assert response.json()["success"] is False

def test_update_loan_rejects_status_mass_assignment(client, auth_token):
    response = client.patch(
        "/api/v1/loan-applications/99999",
        headers={"Authorization": f"Bearer {auth_token}"},
        json={
            "loan_status": "Approved"
        }
    )

    assert response.status_code == 422
    assert response.json()["success"] is False

def test_security_headers(client):
    response = client.get("/")

    assert response.status_code == 200

    assert response.headers["X-Content-Type-Options"] == "nosniff"

    assert response.headers["X-Frame-Options"] == "DENY"



def test_loan_officer_can_only_search_assigned_loans(
    client, db, test_user
):
    # Create two loan officers
    officer_a = User(
        full_name="Officer A",
        email="officer_a@example.com",
        phone="9000000001",
        hashed_password=hash_password("Test@123"),
        role="loan_officer",
        is_active=True
    )

    officer_b = User(
        full_name="Officer B",
        email="officer_b@example.com",
        phone="9000000002",
        hashed_password=hash_password("Test@123"),
        role="loan_officer",
        is_active=True
    )

    db.add_all([officer_a, officer_b])
    db.commit()
    db.refresh(officer_a)
    db.refresh(officer_b)

    # Create loans assigned to different officers
    loan_a = LoanApplication(
        user_id=test_user.id,
        assigned_officer_id=officer_a.id,
        loan_type="Home",
        loan_amount=500000,
        loan_status="Pending",
        city="Indore",
        state="Madhya Pradesh",
        pincode="452001"
    )

    loan_b = LoanApplication(
        user_id=test_user.id,
        assigned_officer_id=officer_b.id,
        loan_type="Personal",
        loan_amount=300000,
        loan_status="Pending",
        city="Indore",
        state="Madhya Pradesh",
        pincode="452001"
    )

    db.add_all([loan_a, loan_b])
    db.commit()
    db.refresh(loan_a)
    db.refresh(loan_b)

    # Generate Officer A token
    token = create_access_token({
        "sub": str(officer_a.id),
        "role": officer_a.role
    })

    response = client.get(
        "/api/v1/loan-applications/search",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    items = response.json()["data"]["items"]

    application_ids = [
        loan["application_id"] for loan in items
    ]

    assert loan_a.application_id in application_ids
    assert loan_b.application_id not in application_ids


def test_admin_can_search_all_loan_applications(
    client, db, test_user
):
    # Create two loan officers and one admin
    officer_a = User(
        full_name="Officer A",
        email="officer_a@example.com",
        phone="9000000001",
        hashed_password=hash_password("Test@123"),
        role="loan_officer",
        is_active=True
    )

    officer_b = User(
        full_name="Officer B",
        email="officer_b@example.com",
        phone="9000000002",
        hashed_password=hash_password("Test@123"),
        role="loan_officer",
        is_active=True
    )

    admin = User(
        full_name="Admin",
        email="admin@example.com",
        phone="9000000003",
        hashed_password=hash_password("Test@123"),
        role="admin",
        is_active=True
    )

    db.add_all([officer_a, officer_b, admin])
    db.commit()
    db.refresh(officer_a)
    db.refresh(officer_b)
    db.refresh(admin)

    loan_a = LoanApplication(
        user_id=test_user.id,
        assigned_officer_id=officer_a.id,
        loan_type="Home",
        loan_amount=500000,
        loan_status="Pending",
        city="Indore",
        state="Madhya Pradesh",
        pincode="452001"
    )

    loan_b = LoanApplication(
        user_id=test_user.id,
        assigned_officer_id=officer_b.id,
        loan_type="Personal",
        loan_amount=300000,
        loan_status="Pending",
        city="Indore",
        state="Madhya Pradesh",
        pincode="452001"
    )

    db.add_all([loan_a, loan_b])
    db.commit()
    db.refresh(loan_a)
    db.refresh(loan_b)

    token = create_access_token({
        "sub": str(admin.id),
        "role": admin.role
    })

    response = client.get(
        "/api/v1/loan-applications/search",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    items = response.json()["data"]["items"]

    application_ids = [
        loan["application_id"] for loan in items
    ]

    assert loan_a.application_id in application_ids
    assert loan_b.application_id in application_ids


def test_loan_officer_cannot_search_other_officer_loans(
    client, db, test_user
):
    officer_a = User(
        full_name="Officer A",
        email="officer_a@example.com",
        phone="9000000001",
        hashed_password=hash_password("Test@123"),
        role="loan_officer",
        is_active=True
    )

    officer_b = User(
        full_name="Officer B",
        email="officer_b@example.com",
        phone="9000000002",
        hashed_password=hash_password("Test@123"),
        role="loan_officer",
        is_active=True
    )

    db.add_all([officer_a, officer_b])
    db.commit()
    db.refresh(officer_a)
    db.refresh(officer_b)

    loan = LoanApplication(
        user_id=test_user.id,
        assigned_officer_id=officer_b.id,
        loan_type="Personal",
        loan_amount=300000,
        loan_status="Pending",
        city="Indore",
        state="Madhya Pradesh",
        pincode="452001"
    )

    db.add(loan)
    db.commit()

    token = create_access_token({
        "sub": str(officer_a.id),
        "role": officer_a.role
    })

    response = client.get(
        "/api/v1/loan-applications/search",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200

    items = response.json()["data"]["items"]

    assert items == []



def test_refresh_token_generates_new_tokens(client, test_user):
    refresh_token = create_refresh_token({
        "sub": str(test_user.id),
        "role": test_user.role
    })

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )

    assert response.status_code == 200

    data = response.json()["data"]

    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"] == "bearer"

    assert data["refresh_token"] != refresh_token


def test_old_refresh_token_cannot_be_reused(client, test_user):
    refresh_token = create_refresh_token({
        "sub": str(test_user.id),
        "role": test_user.role
    })

    # First refresh request
    first_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )

    assert first_response.status_code == 200

    # Reuse old refresh token
    second_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )

    assert second_response.status_code == 401
    assert second_response.json()["message"] == (
        "Refresh token has been revoked. Please login again."
    )


def test_invalid_refresh_token_rejected(client):
    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "invalid_token"}
    )

    assert response.status_code == 401
    assert response.json()["message"] == (
        "Invalid or expired refresh token"
    )



def test_loan_crud_lifecycle(client, auth_token, monkeypatch):
    # Avoid external Redis and Celery calls during this test
    monkeypatch.setattr(
        "routers.loan_applications.clear_user_loan_cache",
        lambda user_id: None
    )
    monkeypatch.setattr(
        "routers.loan_applications.send_loan_notification.delay",
        lambda *args: None
    )

    headers = {"Authorization": f"Bearer {auth_token}"}

    # 1. Create loan
    create_response = client.post(
        "/api/v1/loan-applications/",
        headers=headers,
        json={
            "loan_type": "Personal",
            "loan_amount": 500000,
            "address": {
                "city": "Indore",
                "state": "Madhya Pradesh",
                "pincode": "452001"
            }
        }
    )

    assert create_response.status_code == 201
    assert create_response.json()["success"] is True

    application_id = create_response.json()["data"]["application_id"]

    # 2. Get loan
    get_response = client.get(
        f"/api/v1/loan-applications/{application_id}",
        headers=headers
    )

    assert get_response.status_code == 200
    assert get_response.json()["data"]["loan_type"] == "Personal"

    # 3. Replace loan using PUT
    put_response = client.put(
        f"/api/v1/loan-applications/{application_id}",
        headers=headers,
        json={
            "loan_type": "Home",
            "loan_amount": 800000,
            "address": {
                "city": "Bhopal",
                "state": "Madhya Pradesh",
                "pincode": "462001"
            }
        }
    )

    assert put_response.status_code == 200
    assert put_response.json()["data"]["loan_type"] == "Home"

    # 4. Partially update using PATCH
    patch_response = client.patch(
        f"/api/v1/loan-applications/{application_id}",
        headers=headers,
        json={"loan_amount": 600000}
    )

    assert patch_response.status_code == 200
    assert float(patch_response.json()["data"]["loan_amount"]) == 600000

    # 5. Delete loan
    delete_response = client.delete(
        f"/api/v1/loan-applications/{application_id}",
        headers=headers
    )

    assert delete_response.status_code == 204

    # 6. Verify deleted loan returns 404
    final_response = client.get(
        f"/api/v1/loan-applications/{application_id}",
        headers=headers
    )

    assert final_response.status_code == 404
