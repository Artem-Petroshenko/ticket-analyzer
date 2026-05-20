import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from app.main import app

client = TestClient(app)

# ---------- Базовый корректный запрос ----------

VALID_TICKET = {
    "ticket_id": "TKT-001",
    "source": "monitoring",
    "priority": "high",
    "service": "IPTV",
    "description": "Массовые проблемы с IPTV multicast на узле MSK-01",
    "metrics": {
        "error_rate": 0.45,
        "affected_users": 200,
        "node": "MSK-01"
    }
}

VALID_LLM_RESPONSE = {
    "summary": "Проблемы с IPTV на узле MSK-01",
    "probable_cause": "Потери пакетов на multicast-дереве",
    "recommended_actions": ["Проверить IGMP snooping", "Проверить uplink"],
    "risk_level": "high",
}


# ---------- 1. Успешная обработка корректного обращения ----------

def test_successful_analysis():
    with patch("app.main.call_llm", return_value=(VALID_LLM_RESPONSE, 0)):
        response = client.post("/analyze", json=VALID_TICKET)

    assert response.status_code == 200
    data = response.json()

    assert data["ticket_id"] == "TKT-001"
    assert data["processing_status"] == "success"
    assert data["risk_level"] in ("low", "medium", "high", "critical")
    assert isinstance(data["recommended_actions"], list)
    assert len(data["recommended_actions"]) > 0
    assert isinstance(data["needs_human_review"], bool)
    assert isinstance(data["used_sources"], list)


# ---------- 2. Ошибка при отсутствии обязательного поля ----------

def test_missing_required_field():
    ticket = VALID_TICKET.copy()
    del ticket["description"]

    response = client.post("/analyze", json=ticket)
    assert response.status_code == 422


def test_missing_ticket_id():
    ticket = VALID_TICKET.copy()
    del ticket["ticket_id"]

    response = client.post("/analyze", json=ticket)
    assert response.status_code == 422


# ---------- 3. Ошибка при недопустимом значении priority ----------

def test_invalid_priority():
    ticket = {**VALID_TICKET, "priority": "urgent"}
    response = client.post("/analyze", json=ticket)
    assert response.status_code == 422


def test_invalid_source():
    ticket = {**VALID_TICKET, "source": "telegram"}
    response = client.post("/analyze", json=ticket)
    assert response.status_code == 422


# ---------- 4. Безопасный ответ при невалидном ответе LLM ----------

def test_invalid_llm_response_returns_safe_answer():
    with patch("app.main.call_llm", return_value=({"broken": "response"}, 2)):
        response = client.post("/analyze", json=VALID_TICKET)

    assert response.status_code == 200
    data = response.json()
    assert data["processing_status"] == "failed"
    assert data["needs_human_review"] is True


def test_empty_llm_response_returns_safe_answer():
    with patch("app.main.call_llm", return_value=({}, 2)):
        response = client.post("/analyze", json=VALID_TICKET)

    assert response.status_code == 200
    data = response.json()
    assert data["processing_status"] == "failed"


# ---------- 5. Уровень риска для critical priority ----------

def test_critical_priority_sets_high_risk():
    ticket = {**VALID_TICKET, "priority": "critical"}

    with patch("app.main.call_llm", return_value=(VALID_LLM_RESPONSE, 0)):
        response = client.post("/analyze", json=ticket)

    assert response.status_code == 200
    data = response.json()
    assert data["risk_level"] == "critical"
    assert data["needs_human_review"] is True


# ---------- 6. Сервис не падает без релевантных записей в справочнике ----------

def test_no_kb_match_does_not_crash():
    ticket = {
        **VALID_TICKET,
        "description": "абракадабра xyzzyx непонятное описание",
        "service": "неизвестный сервис",
    }

    with patch("app.main.call_llm", return_value=(VALID_LLM_RESPONSE, 0)):
        response = client.post("/analyze", json=ticket)

    assert response.status_code == 200
    data = response.json()
    assert data["used_sources"] == []


# ---------- 7. Метрики с неверным диапазоном ----------

def test_invalid_error_rate_range():
    ticket = {**VALID_TICKET, "metrics": {"error_rate": 1.5}}
    response = client.post("/analyze", json=ticket)
    assert response.status_code == 422


def test_invalid_affected_users_type():
    ticket = {**VALID_TICKET, "metrics": {"affected_users": "много"}}
    response = client.post("/analyze", json=ticket)
    assert response.status_code == 422


# ---------- 8. Healthcheck ----------

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}