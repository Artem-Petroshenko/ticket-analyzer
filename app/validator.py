import logging

logger = logging.getLogger(__name__)

REQUIRED_FIELDS = {"summary", "probable_cause", "recommended_actions", "risk_level"}
VALID_RISK_LEVELS = {"low", "medium", "high", "critical"}


def validate_llm_response(response: dict) -> tuple[bool, list[str]]:
    """
    Проверяет ответ языковой модели.

    Возвращает (is_valid, list_of_errors).
    Если is_valid=True — ответ можно использовать.
    Если is_valid=False — список errors объясняет что не так.
    """
    errors: list[str] = []

    if not isinstance(response, dict):
        errors.append("Ответ модели не является объектом JSON")
        logger.warning("Валидация провалена: ответ не dict")
        return False, errors

    missing = REQUIRED_FIELDS - response.keys()
    if missing:
        errors.append(f"Отсутствуют обязательные поля: {missing}")
        logger.warning(f"Валидация провалена: отсутствуют поля {missing}")

    if "summary" in response and not isinstance(response["summary"], str):
        errors.append("Поле summary должно быть строкой")

    if "probable_cause" in response and not isinstance(response["probable_cause"], str):
        errors.append("Поле probable_cause должно быть строкой")

    if "recommended_actions" in response:
        if not isinstance(response["recommended_actions"], list):
            errors.append("Поле recommended_actions должно быть массивом")
        elif len(response["recommended_actions"]) == 0:
            errors.append("Поле recommended_actions не должно быть пустым")
        elif not all(isinstance(a, str) for a in response["recommended_actions"]):
            errors.append("Все элементы recommended_actions должны быть строками")

    if "risk_level" in response:
        if response["risk_level"] not in VALID_RISK_LEVELS:
            errors.append(
                f"Недопустимое значение risk_level: '{response['risk_level']}'. "
                f"Допустимые: {VALID_RISK_LEVELS}"
            )

    for field in ("summary", "probable_cause"):
        if field in response and isinstance(response[field], str):
            if not response[field].strip():
                errors.append(f"Поле {field} не должно быть пустой строкой")

    if errors:
        logger.warning(f"Валидация ответа модели провалена: {errors}")
        return False, errors

    logger.info("Валидация ответа модели прошла успешно")
    return True, []