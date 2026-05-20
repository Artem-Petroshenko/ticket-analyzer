from app.models import TicketRequest


# Пороговые значения для расчёта риска
ERROR_RATE_HIGH_THRESHOLD = 0.3
ERROR_RATE_CRITICAL_THRESHOLD = 0.7
AFFECTED_USERS_HIGH_THRESHOLD = 100
AFFECTED_USERS_CRITICAL_THRESHOLD = 1000


def calculate_risk_level(ticket: TicketRequest, llm_risk: str | None = None) -> str:
    """
    Рассчитывает итоговый уровень риска на основе:
    - priority из входных данных
    - метрик (error_rate, affected_users)
    - уровня риска от языковой модели (если валиден)

    Возвращает наивысший из всех уровней.
    """
    levels = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    reverse_levels = {v: k for k, v in levels.items()}

    scores: list[int] = []

    scores.append(levels.get(ticket.priority, 0))

    if ticket.metrics:
        if ticket.metrics.error_rate is not None:
            if ticket.metrics.error_rate >= ERROR_RATE_CRITICAL_THRESHOLD:
                scores.append(levels["critical"])
            elif ticket.metrics.error_rate >= ERROR_RATE_HIGH_THRESHOLD:
                scores.append(levels["high"])

        if ticket.metrics.affected_users is not None:
            if ticket.metrics.affected_users >= AFFECTED_USERS_CRITICAL_THRESHOLD:
                scores.append(levels["critical"])
            elif ticket.metrics.affected_users >= AFFECTED_USERS_HIGH_THRESHOLD:
                scores.append(levels["high"])

    if llm_risk and llm_risk in levels:
        scores.append(levels[llm_risk])

    final_score = max(scores) if scores else 0
    return reverse_levels[final_score]


def needs_human_review(risk_level: str, ticket: TicketRequest) -> bool:
    """
    Определяет, нужна ли ручная проверка.
    """
    if risk_level in ("high", "critical"):
        return True

    if ticket.priority in ("high", "critical"):
        return True

    if ticket.metrics:
        if ticket.metrics.affected_users and ticket.metrics.affected_users >= AFFECTED_USERS_HIGH_THRESHOLD:
            return True

    return False