"""Build a formatted Word report from the saved evidence, using only Python."""
import json
from pathlib import Path
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

run = json.loads(Path("evidence/verified/run.json").read_text(encoding="utf-8"))
parts = []
plain = []


def paragraph(value, style=None):
    plain.append(value)
    prop = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    parts.append(f'<w:p>{prop}<w:r><w:t xml:space="preserve">{escape(value)}</w:t></w:r></w:p>')


def table(headers, rows, widths):
    plain.append(" | ".join(headers))
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    xml = ['<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>'
           '<w:top w:val="single" w:sz="4" w:color="CBD5E1"/>'
           '<w:left w:val="single" w:sz="4" w:color="CBD5E1"/>'
           '<w:bottom w:val="single" w:sz="4" w:color="CBD5E1"/>'
           '<w:right w:val="single" w:sz="4" w:color="CBD5E1"/>'
           '<w:insideH w:val="single" w:sz="4" w:color="CBD5E1"/>'
           '<w:insideV w:val="single" w:sz="4" w:color="CBD5E1"/>'
           '</w:tblBorders></w:tblPr><w:tblGrid>' + grid + '</w:tblGrid>']
    for index, row in enumerate([headers, *rows]):
        if index:
            plain.append(" | ".join(map(str, row)))
        xml.append('<w:tr>' + ('<w:trPr><w:tblHeader/></w:trPr>' if index == 0 else ''))
        for value, width in zip(row, widths):
            shading = '<w:shd w:fill="E8EFF7"/>' if index == 0 else ''
            bold = '<w:b/>' if index == 0 else ''
            xml.append(f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shading}</w:tcPr>'
                       f'<w:p><w:r><w:rPr>{bold}</w:rPr><w:t xml:space="preserve">'
                       f'{escape(str(value))}</w:t></w:r></w:p></w:tc>')
        xml.append('</w:tr>')
    parts.append("".join(xml) + '</w:tbl>')


def heading(value):
    paragraph(value, "Heading1")


paragraph("ИТОГОВЫЙ ПРОЕКТ", "Subtitle")
paragraph("Каталог книг", "Title")
paragraph("Дисциплина «Промпт-инжиниринг для разработчиков»", "Subtitle")
paragraph("Автор проекта: Юлия Ведина")
paragraph("Инструмент: Codex. Модель ведущего агента при подготовке — gpt-6.2-astra.")
paragraph("Дата работы: 4 декабря 2026 года")
paragraph("Материалы проекта: BookCatalog.zip. Пути в отчёте указаны относительно корня архива.")

heading("1. Задача и требования")
paragraph("Программа предназначена для библиотекаря, который ведёт учёт книг в течение одного сеанса. Пользователь вводит консольные команды и получает сообщения о результате. Данные хранятся в памяти. Учёт читателей, сроков и сохранение на диск не входят в учебную версию.")
paragraph("Ввод с терминала использует его кодировку, перенаправленные потоки — UTF-8. Команды: add|название|автор, find|текст, lend|номер, return|номер, exit. Поиск выполняется по части названия или имени автора. Точный контракт вывода и обработки ошибок приведён ниже и в process/requirements.txt.")
requirements = Path("process/requirements.txt").read_text(encoding="utf-8").splitlines()
for line in requirements:
    if line.startswith("R") and line[1:3].isdigit():
        paragraph(line, "Requirement")
paragraph("Критерии завершения v1 сохранены до первого рабочего запроса. Для завершения требуются сборка на Java 17, минимум восемь различных сценариев с тремя границами, покрытие всех требований, сохранённый журнал, разбор сбоя и решение по результатам проверки. Полный текст — process/requirements.txt, служебная запись — process/history.txt.")

heading("2. Схема работы с моделью")
rows = [
    ("A", "Проверка требований", "Требования v1 и карта", "Таблица правил и вопросы; КТ1"),
    ("B", "Подготовка сценариев", "Требования и решение КТ1", "Входы, ожидаемые ответы; КТ2"),
    ("C", "Реализация", "Требования и сценарии", "Java-код и сборка"),
    ("D", "Анализ запусков", "Код и фактические результаты", "Расхождения; КТ3"),
    ("E", "Исправление, условно", "Карточка дефекта и код", "Исправление и возврат к D"),
    ("F", "Итог", "Финальный прогон и требования", "Матрица и проект акта; КТ4"),
]
table(("Шаг", "Назначение", "Вход", "Выход и контроль"), rows, (550, 2100, 2450, 3700))
paragraph("На контрольных точках студент сверяет соответствующие материалы и принимает решение о переходе. При ошибке требования предусмотрен возврат к A, при ошибке сценария — к B, при дефекте кода — к E, затем к D. При недостатке данных предусмотрена остановка для решения человека. Подробные условия, источники и версии сохранены в process/map-v1.txt и process/map.txt.")
paragraph("Фактическое выполнение отличается от схемы: A и B были переданы экспертам через ссылки на контракты с дополнительными инструкциями. C–F как отдельные промпты не отправлялись. Ведущий агент реализовал код, провёл проверки и вручную исправил учебную копию. Решения студента на контрольных точках в журнале пока не зафиксированы.")
paragraph("Шесть подготовленных контрактов находятся в prompts/A-v1.txt — prompts/F-v1.txt. Каждый содержит цель, вход, действие, ограничения, выход, критерий и порядок действий при неопределённости. E подготовлен для условного исправления.")

heading("3. Аудит карты")
paragraph("Независимый агент проверил требования v1 и карту v1 в отдельном изолированном контексте. В задании указан новый чат; отдельный пользовательский чат не создавался. Запрос и результат сохранены в журнале и evidence/audit.txt.")
table(("Замечание", "Решение Codex", "Изменение карты v2"), [
    ("Версии могли смешаться", "Принято: один путь не определяет редакцию", "Указаны версии, SHA-256 и снимки."),
    ("Учебный сбой допускал ошибку ожидания", "Принято: нужен дефект кода", "Добавлены отдельная копия и повтор тестов."),
    ("Переход после полного прогона не проверял его статус", "Принято: возможна регрессия", "КТ3 требует сверку финального прогона."),
    ("Открытый дефект мог не попасть в итог", "Принято: нужен маршрут в F", "Передаются дефект, статусы и причины пропусков."),
], (2600, 3000, 3200))
paragraph("Решения подготовлены Codex и сохранены в process/audit-decisions.txt. Их согласование студентом не зафиксировано.")

heading("4. Журнал работы")
paragraph("Ниже приведены фактические запросы и служебные действия. Записи Q относятся к запросам, S — к действиям и результатам. Подготовленные шаблоны не представлены как самостоятельно отправленные промпты. Полный журнал также сохранён в process/journal.txt и Журнал.docx.")
for line in Path("process/journal.txt").read_text(encoding="utf-8").splitlines():
    if line.strip():
        paragraph(line)

heading("5. Разбор учебного сбоя D01")
paragraph("Для учебной версии v1 Codex намеренно изменил отдельную копию программы: equalsIgnoreCase заменён на equals. Правило R04 той версии требовало находить автора без учёта регистра. При вводе сценария S04 поиск «александр  ГРИН» должен был найти «Александр  Грин», но выдал NOT_FOUND. Связанный сценарий S05 тоже обнаружил расхождение.")
table(("Этап", "Сценарии", "Результат", "Подтверждение"), [
    ("До исправления", "S04, S05", "0 из 2", "evidence/training/failure/run.json"),
    ("После исправления", "S04, S05", "2 из 2", "evidence/training/retest/run.json"),
], (2000, 1300, 1500, 4000))
paragraph("Исходные файлы копий находятся в evidence/training/before/ и evidence/training/after/. Восстановление equalsIgnoreCase выполнено Codex вручную, запросов на исправление не отправлялось. По карте — D → E → D. Рекомендация Codex: закрыть D01 после рассмотрения результатов студентом.")
paragraph("Реальный дефект D02: пользователь сообщил, что после загрузки 100 книг поиск по кириллическому имени автора выдаёт NOT_FOUND. Ошибка воспроизведена в интерактивной Windows PTY. Причина — несовпадение кодировки терминального ввода и UTF-8, ожидаемого Scanner. Codex заменил чтение с терминала на Console.reader(), сохранив UTF-8 для перенаправленного ввода. После исправления поиск показал пять книг, выдача и возврат прошли. Снимок до исправления и запись запуска — evidence/console-fix/.")
paragraph("Реальный дефект D03: после исправления поиска пользователь увидел искажённые русские буквы в выводе. Программа записывала UTF-8 в терминал с другой кодовой страницей. Codex перевёл интерактивный вывод на Console.writer(), сохранив UTF-8 для перенаправленного вывода. Повтор в интерактивной PTY с chcp 65001 показал русские названия, поиск, выдачу и возврат. Пользователь позднее сообщил, что в PowerShell программа и кодировка работают нормально. Записи и снимок до исправления — evidence/console-output/.")

heading("6. Проверки программы")
paragraph("Сборка и запуск выполнены на Java 17.0.12. Проверены 13 различных сценариев; все прошли. В каждом случае сохранены ввод, ожидаемый и фактический вывод, код завершения и хеш исходника. Подробности — tests/scenarios.txt и evidence/verified/run.json.")
paragraph("SHA-256 src/Main.java: " + run["sha256"]["Main.java"] + ". Код содержит 144 непустые строки, строк только с комментариями нет. Проверочный код расположен отдельно в tests/.")
scenario_rows = [(c["id"], ", ".join(c["req"]), c["title"], "пройдено" if c["passed"] else "не пройдено") for c in run["checks"]]
table(("Сценарий", "Требования", "Условие", "Статус"), scenario_rows, (1100, 1600, 4700, 1400))
paragraph("Граничные проверки включают пустой поток S01, пустой каталог S03, границы номера 0/1 и 2147483647/2147483648 в S07, пустые поля S09 и особенности регистра Unicode S12. Их точные входы и результаты находятся в evidence/verified/run.json.")
paragraph("Требования v2 добавили загрузку файла через --catalog по просьбе пользователя. До изменения сохранена версия v1 в process/requirements-v1.txt. После изменения повторены все 12 прежних сценариев и выполнены пять дополнительных проверок загрузки, включая продолжение ввода, отсутствие файла, неверные аргументы, файл без конечного перевода строки и exit в файле. Все прошли. Подробности — evidence/verified/run.json и evidence/catalog-startup.json. Прежняя версия прогона и результаты учебного сбоя сохранены.")
paragraph("Версия требований v3 уточняет кодировку ввода с терминала после реального дефекта D02. Текущие 12 и 5 автоматических проверок повторены после исправления. Интерактивная проверка кириллицы и перехода состояния книги описана в evidence/console-fix/result.txt.")
paragraph("Версия v4 расширяет поиск по запросу пользователя: теперь find ищет по части названия или имени автора. Сценарий S13 проверяет поиск «Анна», «Анна Каренина», часть фамилии автора и состояние выданной книги. На сервере дополнительно проверены реальные запросы «Анна», «Анна Каренина» и «Казаки» — ci/server-search.json.")

heading("7. Матрица требований")
matrix = []
for n in range(1, 12):
    rid = f"R{n:02}"
    ids = ", ".join(c["id"] for c in run["checks"] if rid in c["req"])
    if n == 10:
        ids = "Сборка, версии Java, просмотр исходника и подсчёт строк"
    if n == 11:
        ids = "Пять проверок запуска с файлом и ошибок аргументов"
    proof = "evidence/catalog-startup.json" if n == 11 else "evidence/verified/run.json; src/Main.java"
    matrix.append((rid, ids, "пройдено", proof))
table(("ID", "Проверка", "Статус", "Подтверждение"), matrix, (650, 3100, 1400, 3650))
paragraph("Первый прогон завершился ошибкой среды: запуск выбрал старую Java. После явного указания JDK 17 полный набор прошёл. Неудачные прогоны сохранены в evidence/final/run.json и evidence/jdk17/run.json.")

heading("8. Проект акта приёмки")
paragraph("Объект проверки — src/Main.java с указанным выше SHA-256, требования v4. Пройдено 13 основных и 5 дополнительных проверок загрузки. Поиск по трём указанным пользователем названиям проверен на сервере. Пользователь ранее подтвердил нормальную работу программы и кодировки в PowerShell. Учебный дефект исправлен в копии версии v1 и повторно проверен. Формальное решение студента о приёмке не зафиксировано.")
paragraph("Рекомендация Codex — принять программу по выполненным проверкам. Итоговый вердикт студента: ______________________________")
paragraph("Автор проекта: Юлия Ведина. Дата решения: ____________________")
paragraph("Открытые вопросы процесса: отдельный пользовательский чат для аудита не использован; решения студента по контрольным точкам и приёмке не записаны. Перед сдачей автору следует рассмотреть их и выбрать вердикт.")

heading("9. Рефлексия")
paragraph("Черновик для рассмотрения автором. Сценарии подготовлены до реализации программы. Проверка обнаружила проблему выбора версии Java в окружении. Сообщение UnsupportedClassVersionError показало, что запуск выполнялся более старой средой. Явное указание JDK 17 позволило повторить полный набор. Учебная замена сравнения автора показала, что сценарии обнаруживают нарушение требования к регистру. Повтор исправленной копии подтвердил ожидаемое поведение. При следующей работе стоит заранее фиксировать полные пути к инструментам и проверять их версии.")

Path("process/report.txt").write_text("\n\n".join(plain), encoding="utf-8")
section = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1417" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>'
document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + "".join(parts) + section + '</w:body></w:document>'
styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="240" w:after="240"/></w:pPr><w:rPr><w:b/><w:color w:val="17365D"/><w:sz w:val="44"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:rPr><w:color w:val="526579"/><w:sz w:val="24"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="340" w:after="160"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="17365D"/><w:sz w:val="29"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Requirement"><w:name w:val="Requirement"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="240"/><w:spacing w:after="120"/></w:pPr></w:style>
</w:styles>'''
with ZipFile("Отчёт.docx", "w", ZIP_DEFLATED) as archive:
    archive.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
    archive.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    archive.writestr("word/_rels/document.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    archive.writestr("word/document.xml", document)
    archive.writestr("word/styles.xml", styles)
