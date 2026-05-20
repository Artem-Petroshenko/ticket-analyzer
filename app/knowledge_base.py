from dataclasses import dataclass


@dataclass
class KBRecord:
    id: str
    title: str
    keywords: list[str]
    description: str
    typical_causes: list[str]
    recommended_actions: list[str]


KNOWLEDGE_BASE: list[KBRecord] = [
    KBRecord(
        id="kb-001",
        title="Ошибки авторизации PPPoE",
        keywords=["pppoe", "авторизация", "auth", "lcp", "radius", "диалап", "ppp"],
        description="Массовые или единичные сбои авторизации PPPoE-сессий.",
        typical_causes=[
            "Недоступность RADIUS-сервера",
            "Истечение срока действия учётных данных",
            "Перегрузка NAS-оборудования",
        ],
        recommended_actions=[
            "Проверить доступность RADIUS-сервера",
            "Проверить логи NAS на предмет rejection-сообщений",
            "Проверить баланс и статус аккаунта абонента",
        ],
    ),
    KBRecord(
        id="kb-002",
        title="Проблемы IPTV и multicast",
        keywords=["iptv", "multicast", "телевидение", "тв", "igmp", "стриминг", "поток", "канал"],
        description="Зависания, артефакты или полная недоступность IPTV-каналов.",
        typical_causes=[
            "Потери пакетов на multicast-дереве",
            "Неправильная настройка IGMP snooping",
            "Перегрузка uplink-канала",
        ],
        recommended_actions=[
            "Проверить потери на multicast-группах",
            "Проверить настройки IGMP snooping на коммутаторах",
            "Проверить утилизацию uplink-каналов",
        ],
    ),
    KBRecord(
        id="kb-003",
        title="Рост потерь и задержек на сетевом узле",
        keywords=["потери", "задержка", "latency", "ping", "packet loss", "деградация", "узел", "node", "jitter"],
        description="Увеличение RTT и/или packet loss на одном или нескольких узлах сети.",
        typical_causes=[
            "Перегрузка интерфейса или uplink",
            "Аппаратная неисправность порта или трансивера",
            "DDoS или аномальный трафик",
        ],
        recommended_actions=[
            "Снять утилизацию интерфейсов на узле",
            "Проверить ошибки на портах (CRC, input/output errors)",
            "Проверить графики трафика на аномалии",
        ],
    ),
    KBRecord(
        id="kb-004",
        title="Недоступность оборудования",
        keywords=["недоступен", "недоступность", "не пингуется", "down", "offline", "оборудование", "свитч", "роутер", "oltx"],
        description="Оборудование не отвечает на управляющие запросы (ICMP, SNMP, SSH).",
        typical_causes=[
            "Отключение питания",
            "Физический разрыв кабеля",
            "Зависание программного обеспечения устройства",
        ],
        recommended_actions=[
            "Проверить питание и физическое подключение",
            "Попытаться выполнить удалённую перезагрузку через OOB",
            "Направить выездного инженера при недоступности OOB",
        ],
    ),
    KBRecord(
        id="kb-005",
        title="Аварийные события мониторинга",
        keywords=["мониторинг", "alert", "алерт", "авария", "сигнализация", "trap", "snmp", "zabbix", "nagios"],
        description="Автоматические сигналы тревоги от системы мониторинга.",
        typical_causes=[
            "Превышение порогов утилизации",
            "Потеря связи с устройством",
            "Ошибки в работе сервисов",
        ],
        recommended_actions=[
            "Проверить исходное событие в системе мониторинга",
            "Сопоставить с другими алертами в том же окне времени",
            "Определить первопричину до закрытия тикета",
        ],
    ),
]


def search_knowledge_base(description: str, service: str = "", top_k: int = 2) -> list[KBRecord]:
    """
    Простой поиск по ключевым словам.
    Возвращает top_k наиболее релевантных записей.
    """
    text = (description + " " + service).lower()
    scores: list[tuple[int, KBRecord]] = []

    for record in KNOWLEDGE_BASE:
        score = sum(1 for kw in record.keywords if kw in text)
        if score > 0:
            scores.append((score, record))

    scores.sort(key=lambda x: x[0], reverse=True)
    return [record for _, record in scores[:top_k]]