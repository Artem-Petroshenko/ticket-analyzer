import logging
import time

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.knowledge_base import search_knowledge_base
from app.llm_client import call_llm, STUB_RESPONSE
from app.models import TicketRequest, AnalysisResult, UsedSource, ModelInfo
from app.risk import calculate_risk_level, needs_human_review
from app.validator import validate_llm_response

# ---------- Настройка логирования ----------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ---------- Приложение ----------

app = FastAPI(
    title="Ticket Analyzer",
    description="Мини-сервис анализа технических обращений с использованием LLM",
    version="1.0.0",
)


# ---------- Обработчик ошибок валидации ----------

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Необработанная ошибка: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера"},
    )


# ---------- Основной роут ----------

@app.post("/analyze", response_model=AnalysisResult)
async def analyze_ticket(ticket: TicketRequest) -> AnalysisResult:
    start_total = time.monotonic()

    # 1. Получение запроса
    logger.info(f"Получен запрос | ticket_id={ticket.ticket_id} | priority={ticket.priority} | source={ticket.source}")

    # 2. Поиск по справочнику
    start_kb = time.monotonic()
    kb_records = search_knowledge_base(ticket.description, ticket.service)
    elapsed_kb = time.monotonic() - start_kb

    if kb_records:
        logger.info(f"Справочник | найдено записей: {len(kb_records)} | ids={[r.id for r in kb_records]} | за {elapsed_kb:.3f}с")
    else:
        logger.warning(f"Справочник | релевантных записей не найдено | ticket_id={ticket.ticket_id}")

    # 3. Формируем контекст справочника для промпта
    if kb_records:
        kb_context = "\n\n".join(
            f"[{r.id}] {r.title}\n"
            f"Типичные причины: {', '.join(r.typical_causes)}\n"
            f"Рекомендуемые действия: {', '.join(r.recommended_actions)}"
            for r in kb_records
        )
    else:
        kb_context = "Релевантных записей в справочнике не найдено."

    # 4. Вызов языковой модели
    logger.info(f"Вызов LLM | ticket_id={ticket.ticket_id}")
    start_llm = time.monotonic()

    llm_response, retry_count = call_llm(
        description=ticket.description,
        service=ticket.service,
        priority=ticket.priority,
        kb_context=kb_context,
    )

    elapsed_llm = time.monotonic() - start_llm
    logger.info(f"LLM ответила | ticket_id={ticket.ticket_id} | retries={retry_count} | за {elapsed_llm:.2f}с")

    # 5. Валидация ответа модели
    is_valid, validation_errors = validate_llm_response(llm_response)
    logger.info(f"Валидация ответа LLM | valid={is_valid} | errors={validation_errors}")

    # 6. Определяем статус обработки
    if is_valid and retry_count == 0:
        processing_status = "success"
    elif is_valid and retry_count > 0:
        processing_status = "partial_success"
    else:
        processing_status = "failed"
        llm_response = STUB_RESPONSE.copy()

    # 7. Рассчитываем уровень риска
    risk = calculate_risk_level(ticket, llm_response.get("risk_level"))
    review_needed = needs_human_review(risk, ticket)

    if processing_status == "failed":
        review_needed = True

    # 8. Формируем used_sources
    used_sources = [
        UsedSource(
            id=r.id,
            title=r.title,
            relevance=f"Ключевые слова совпали с описанием обращения",
        )
        for r in kb_records
    ]

    # 9. Итоговый ответ
    elapsed_total = time.monotonic() - start_total
    logger.info(
        f"Обработка завершена | ticket_id={ticket.ticket_id} | "
        f"status={processing_status} | risk={risk} | "
        f"needs_review={review_needed} | total={elapsed_total:.2f}с"
    )

    return AnalysisResult(
        ticket_id=ticket.ticket_id,
        summary=llm_response.get("summary", STUB_RESPONSE["summary"]),
        probable_cause=llm_response.get("probable_cause", STUB_RESPONSE["probable_cause"]),
        recommended_actions=llm_response.get("recommended_actions", STUB_RESPONSE["recommended_actions"]),
        risk_level=risk,
        needs_human_review=review_needed,
        used_sources=used_sources,
        model_info=ModelInfo(
            provider="GigaChat",
            model_name="stub" if processing_status == "failed" else "llm",
            retry_count=retry_count,
        ),
        processing_status=processing_status,
    )


# ---------- Healthcheck ----------

@app.get("/health")
async def health():
    return {"status": "ok"}