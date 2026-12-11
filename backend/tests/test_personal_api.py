import os
from datetime import date

os.environ["DATA_SCHEDULER_ENABLED"] = "false"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.services.expense_ml import find_anomalies


def _client(tmp_path):
    engine = create_engine(
        URL.create("sqlite", database=str(tmp_path / "personal.db")),
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = test_sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), engine


def _register(client: TestClient, email: str) -> str:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "a-secure-demo-password", "name": email.split("@")[0]},
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def test_registration_authentication_and_expense_ownership(tmp_path):
    client, engine = _client(tmp_path)
    try:
        with client:
            assert client.get("/api/v1/expenses").status_code == 401
            owner_token = _register(client, "Owner@example.com")
            other_token = _register(client, "other@example.com")
            assert client.post(
                "/api/v1/auth/register",
                json={"email": "owner@example.com", "password": "a-secure-demo-password", "name": "Owner"},
            ).status_code == 409
            assert client.post(
                "/api/v1/auth/login",
                json={"email": "owner@example.com", "password": "incorrect-password"},
            ).status_code == 401

            headers = {"Authorization": f"Bearer {owner_token}"}
            created = client.post(
                "/api/v1/expenses",
                headers=headers,
                json={
                    "spent_on": date.today().isoformat(),
                    "merchant": "Market",
                    "category": "Food",
                    "amount": "1250.50",
                },
            )
            assert created.status_code == 201
            expense_id = created.json()["id"]

            assert len(client.get("/api/v1/expenses", headers=headers).json()) == 1
            other_headers = {"Authorization": f"Bearer {other_token}"}
            assert client.get("/api/v1/expenses", headers=other_headers).json() == []
            assert client.delete(f"/api/v1/expenses/{expense_id}", headers=other_headers).status_code == 404
            assert client.delete(f"/api/v1/expenses/{expense_id}", headers=headers).status_code == 204
            assert client.get("/api/v1/expenses", headers=headers).json() == []
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_profile_csv_import_and_budget_spending_are_scoped(tmp_path):
    client, engine = _client(tmp_path)
    try:
        with client:
            token = _register(client, "spender@example.com")
            headers = {"Authorization": f"Bearer {token}"}
            profile = client.put(
                "/api/v1/profile",
                headers=headers,
                json={"city": "Pune", "monthly_income": "85000.00"},
            )
            assert profile.status_code == 200
            assert profile.json()["city"] == "Pune"

            imported = client.post(
                "/api/v1/expenses/import",
                headers=headers,
                json={"csv_text": f"date,merchant,category,amount\n{date.today().replace(day=1).isoformat()},Grocer,Food,1200.00\n"},
            )
            assert imported.status_code == 201
            assert imported.json()[0]["source"] == "csv"
            budget = client.put(
                "/api/v1/budgets",
                headers=headers,
                json={"category": "Food", "monthly_limit": "5000.00"},
            )
            assert budget.status_code == 200
            assert float(budget.json()["spent"]) == 1200.0
            assert client.get("/api/v1/alerts", headers=headers).json()["alerts"] == []
            updated_budget = client.put(
                "/api/v1/budgets",
                headers=headers,
                json={"category": "Food", "monthly_limit": "1000.00"},
            )
            assert updated_budget.status_code == 200
            alert = client.get("/api/v1/alerts", headers=headers).json()["alerts"][0]
            assert alert["category"] == "Food"
            assert alert["severity"] == "overrun"
            assert client.put(
                "/api/v1/budgets",
                headers=headers,
                json={"category": "Food", "monthly_limit": "-1"},
            ).status_code == 422
            assert client.post(
                "/api/v1/expenses/import",
                headers=headers,
                json={"csv_text": "date,merchant,category,amount\nnot-a-date,Shop,Food,100\n"},
            ).status_code == 422
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_missing_csv_category_is_suggested_and_assistant_states_missing_data(tmp_path):
    client, engine = _client(tmp_path)
    try:
        with client:
            token = _register(client, "ml@example.com")
            headers = {"Authorization": f"Bearer {token}"}
            imported = client.post(
                "/api/v1/expenses/import",
                headers=headers,
                json={
                    "csv_text": f"date,merchant,category,amount\n{date.today().isoformat()},BigBasket groceries,,850.00\n"
                },
            )
            assert imported.status_code == 201
            assert imported.json()[0]["category"] == "Food"

            answer = client.post(
                "/api/v1/assistant/ask",
                headers=headers,
                json={"question": "Why are vegetable prices increasing?"},
            )
            assert answer.status_code == 200
            assert answer.json()["sources"] == []
            assert "can’t give a data-backed explanation" in answer.json()["answer"]

            category = client.post(
                "/api/v1/expenses/categorize",
                headers=headers,
                json={"merchant": "IndianOil petrol fuel station"},
            )
            assert category.status_code == 200
            assert category.json()["category"] == "Transport"
            assert 0 <= category.json()["score"] <= 1
            assert "weighted_f1" in category.json()["evaluation"]
            anomalies = client.get("/api/v1/expenses/anomalies", headers=headers)
            assert anomalies.status_code == 200
            assert anomalies.json()["available"] is False
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_isolation_forest_runs_only_with_enough_personal_expenses():
    insufficient = [{"id": number, "amount": 100, "merchant": "Shop", "spent_on": "2026-12-01"} for number in range(9)]
    assert find_anomalies(insufficient)["available"] is False

    sample = [
        {"id": number, "amount": 100 + number, "merchant": "Shop", "spent_on": "2026-12-01"}
        for number in range(10)
    ]
    sample.append({"id": 11, "amount": 100000, "merchant": "Large purchase", "spent_on": "2026-12-02"})
    result = find_anomalies(sample)
    assert result["available"] is True
    assert "Isolation Forest" in result["method"]
    assert result["evaluation"]["labelled_metrics"] is None
