import json
import logging
import os
import time

from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole

logger = logging.getLogger(__name__)

MAX_RETRIES = 2

STUB_RESPONSE = {
    "summary": "Заглушка: анализ недоступен",
    "probable_cause": "Заглушка: причина не определена",
    "recommended_actions": ["Выполнить ручную проверку обращения"],
    "risk_level": "medium",
}


def _build_prompt(description: str, service: str, priority: str, kb_context: str) -> str:
    """Формирует промпт для языковой модели."""
    return f"""Ты — эксперт по технической поддержке оператора связи.
Проанализируй техническое обращение и верни ТОЛЬКО валидный JSON без какого-либо дополнительного текста.

Обращение:
- Сервис: {service}
- Приоритет: {priority}
- Описание: {description}

Справочный контекст:
{kb_context}

Верни JSON строго в таком формате:
{{
    "summary": "краткое описание проблемы (1-2 предложения)",
    "probable_cause": "наиболее вероятная причина",
    "recommended_actions": ["действие 1", "действие 2", "действие 3"],
    "risk_level": "low|medium|high|critical"
}}

Правила:
- Только JSON, никакого текста до или после
- recommended_actions должен содержать минимум 2 действия
- risk_level только одно из: low, medium, high, critical
"""


def _get_client() -> GigaChat:
    """Создаёт GigaChat клиент из переменных окружения."""
    credentials = os.getenv("GIGACHAT_AUTH_KEY")
    scope = os.getenv("GIGACHAT_SCOPE")

    if not credentials:
        raise ValueError("Переменная окружения GIGACHAT_AUTH_KEY не задана")
    if not scope:
        raise ValueError("Переменная окружения GIGACHAT_SCOPE не задана")

    return GigaChat(
        credentials=credentials,
        scope=scope,
        verify_ssl_certs=False,
    )


def call_llm(
    description: str,
    service: str,
    priority: str,
    kb_context: str,
) -> tuple[dict, int]:
    """
    Вызывает GigaChat и возвращает (parsed_json, retry_count).
    При сбое выполняет повторные попытки.
    При полном сбое возвращает заглушку.
    """
    prompt = _build_prompt(description, service, priority, kb_context)
    retry_count = 0

    for attempt in range(MAX_RETRIES):
        try:
            logger.info(f"Вызов языковой модели, попытка {attempt + 1}/{MAX_RETRIES}")
            start = time.monotonic()

            client = _get_client()
            response = client.chat(
                Chat(
                    messages=[
                        Messages(role=MessagesRole.USER, content=prompt)
                    ],
                    temperature=0.2,
                )
            )

            elapsed = time.monotonic() - start
            logger.info(f"Модель ответила за {elapsed:.2f}с")

            raw = response.choices[0].message.content or ""

            if not raw.strip():
                raise ValueError("Модель вернула пустой ответ")

            clean = raw.strip()
            if clean.startswith("```"):
                clean = clean.split("```")[1]
                if clean.startswith("json"):
                    clean = clean[4:]
                clean = clean.strip()

            parsed = json.loads(clean)
            return parsed, retry_count

        except ValueError as e:
            retry_count += 1
            logger.warning(f"Ошибка значения (попытка {attempt + 1}): {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)

        except json.JSONDecodeError as e:
            retry_count += 1
            logger.warning(f"Модель вернула невалидный JSON (попытка {attempt + 1}): {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)

        except Exception as e:
            retry_count += 1
            logger.warning(f"Ошибка вызова модели (попытка {attempt + 1}): {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(1)

    logger.error("Все попытки вызова модели исчерпаны, возвращаем заглушку")
    return STUB_RESPONSE.copy(), retry_count