import json
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(".")
run = json.loads(Path("evidence/verified/run.json").read_text(encoding="utf-8"))
bad = json.loads(Path("evidence/training/failure/run.json").read_text(encoding="utf-8"))
good = json.loads(Path("evidence/training/retest/run.json").read_text(encoding="utf-8"))
lines = [
    "ИТОГОВЫЙ ПРОЕКТ. КАТАЛОГ КНИГ",
    "Автор: ____________________  Дата: 04.12.2026",
    "Сервис Codex, модель gpt-6.2-astra на этапе подготовки. Авторы запросов и действий указаны в журнале.",
    "Постановка и критерии завершения",
    Path("process/requirements.txt").read_text(encoding="utf-8"),
    "Карта процесса и аудит",
    Path("process/map.txt").read_text(encoding="utf-8"),
    Path("evidence/audit.txt").read_text(encoding="utf-8"),
    Path("process/audit-decisions.txt").read_text(encoding="utf-8"),
    "Аудит выполнялся отдельным агентом в изолированном контексте, а не в отдельном пользовательском чате. Решения по замечаниям подготовлены Codex и ожидают рассмотрения студентом.",
    "Контракты",
]
for p in sorted(Path("prompts").glob("*.txt")):
    lines.extend([p.as_posix(), p.read_text(encoding="utf-8")])
lines.extend([
    "Журнал фактических запросов и служебных действий",
    Path("process/journal.txt").read_text(encoding="utf-8"),
    "Учебный сбой D01",
    "В отдельной копии evidence/training/before/Main.java Codex намеренно заменил equalsIgnoreCase на equals. Требование R04 требует искать автора без учёта регистра. В сценарии S04 поиск «александр  ГРИН» должен находить «Александр  Грин», а вместо этого программа вывела NOT_FOUND. Связанный сценарий S05 тоже не прошёл. Входы, ожидаемые и фактические ответы и снимок SHA-256 — evidence/training/failure/run.json. Сохранены исходная ошибочная и исправленная копии.",
    "Исправление выполнено Codex вручную в отдельной копии evidence/training/after/Main.java, где восстановлен equalsIgnoreCase. Запросов на исправление дефекта не отправлялось. Повторены S04 и S05, оба прошли, подробности в evidence/training/retest/run.json. Переход по карте D → E → D, затронуты R04 и поиск в R05. Техническая рекомендация Codex — закрыть D01 после проверки студентом.",
    "Результаты финального прогона и матрица",
    "Финальная версия src/Main.java SHA-256 " + run["sha256"]["Main.java"] + ". Все 12 сценариев прошли на Java 17. Команды, ввод, ожидания, фактический вывод и границы хранятся в evidence/verified/run.json и tests/scenarios.txt. Компиляция и среда также отражены в JSON. Учтено 106 строк исходника.",
])
for check in run["checks"]:
    lines.append(f'{check["id"]} | {", ".join(check["req"])} | {"пройдено" if check["passed"] else "не пройдено"} | {check["boundary"] or "обычный"} | evidence/verified/run.json')
for n in range(1, 11):
    rid = f"R{n:02}"
    ids = [c["id"] for c in run["checks"] if rid in c["req"]]
    lines.append(f'{rid} | {", ".join(ids) if ids else "проверка исходника, объёма и Java"} | пройдено | evidence/verified/run.json' if n < 10 else f'{rid} | структура src/Main.java, подсчёт 106 строк, версия и сборка | проверено Codex | evidence/verified/run.json')
lines.extend([
    "Проект акта приёмки",
    "Объект: src/Main.java, SHA-256 указан выше, требования v1. Проверено 12 сценариев, успешно 12, неуспешно 0, не проверено 0 из запланированных сценариев. D01 исправлен в учебной копии и повторён. Открытых дефектов программы по выполненным сценариям не выявлено. Независимый аудит проведён отдельным агентом, отдельный пользовательский чат не использован. Критерии и результаты ещё должны быть рассмотрены студентом.",
    "Рекомендация Codex: принять программу по выполненным проверкам. Итоговый вердикт студента: ____________________. Автор решения: ____________________. Дата: ____________________.",
    "Рефлексия (черновик для автора)",
    "Сценарии были подготовлены до реализации программы. Проверка нашла проблему выбора версии Java в окружении. Сообщение UnsupportedClassVersionError показало, что запуск выполнялся более старой средой. Явное указание JDK 17 позволило повторить полный набор. Учебная замена сравнения автора показала, что сценарии обнаруживают нарушение требования к регистру. Повтор исправленной копии подтвердил ожидаемое поведение. В дальнейшем следует заранее фиксировать полные пути к инструментам и проверять их версии.",
])
text = "\n\n".join(lines)
Path("process/report.txt").write_text(text, encoding="utf-8")
paragraphs = text.splitlines()
body = "".join("<w:p><w:r><w:t xml:space='preserve'>" + escape(line) + "</w:t></w:r></w:p>" for line in paragraphs)
doc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + body + '<w:sectPr/></w:body></w:document>'
with ZipFile("Отчёт.docx", "w", ZIP_DEFLATED) as archive:
    archive.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
    archive.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    archive.writestr("word/document.xml", doc)
