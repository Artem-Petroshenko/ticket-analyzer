from typing import Optional
from pydantic import BaseModel, Field, field_validator


# ---------- Входные данные ----------

class TicketMetrics(BaseModel):
    """Необязательные метрики из обращения."""
    error_rate: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Доля ошибок от 0.0 до 1.0"
    )
    affected_users: Optional[int] = Field(
        default=None,
        ge=0,
        description="Количество затронутых пользователей"
    )
    node: Optional[str] = Field(
        default=None,
        description="Узел сети или оборудования"
    )


class TicketRequest(BaseModel):
    """Входящее техническое обращение."""
    ticket_id: str = Field(description="Идентификатор обращения")
    source: str = Field(description="Источник обращения")
    priority: str = Field(description="Приоритет обращения")
    service: str = Field(description="Затронутый сервис")
    description: str = Field(description="Описание проблемы")
    metrics: Optional[TicketMetrics] = None

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        allowed = {"low", "medium", "high", "critical"}
        if v not in allowed:
            raise ValueError(f"priority должен быть одним из: {allowed}")
        return v

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        allowed = {"monitoring", "user_report", "noc", "manual"}
        if v not in allowed:
            raise ValueError(f"source должен быть одним из: {allowed}")
        return v


# ---------- Выходные данные ----------

class UsedSource(BaseModel):
    """Одна запись справочника, использованная при анализе."""
    id: str = Field(description="Идентификатор записи справочника")
    title: str = Field(description="Название записи")
    relevance: str = Field(description="Почему эта запись релевантна")


class ModelInfo(BaseModel):
    """Информация о языковой модели."""
    model_config = {"protected_namespaces": ()}

    provider: str
    model_name: str
    retry_count: int = 0


class AnalysisResult(BaseModel):
    """Итоговый структурированный ответ сервиса."""
    model_config = {"protected_namespaces": ()}

    ticket_id: str
    summary: str
    probable_cause: str
    recommended_actions: list[str]
    risk_level: str
    needs_human_review: bool
    used_sources: list[UsedSource]
    model_info: ModelInfo
    processing_status: str  # success | partial_success | failed

    @field_validator("risk_level")
    @classmethod
    def validate_risk_level(cls, v: str) -> str:
        allowed = {"low", "medium", "high", "critical"}
        if v not in allowed:
            raise ValueError(f"risk_level должен быть одним из: {allowed}")
        return v

    @field_validator("processing_status")
    @classmethod
    def validate_processing_status(cls, v: str) -> str:
        allowed = {"success", "partial_success", "failed"}
        if v not in allowed:
            raise ValueError(f"processing_status должен быть одним из: {allowed}")
        return v