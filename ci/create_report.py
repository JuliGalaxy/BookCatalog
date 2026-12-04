"""Generate the GitHub Actions assignment report with the saved run evidence."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted,
)

pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("ArialBold", "C:/Windows/Fonts/arialbd.ttf"))
pdfmetrics.registerFont(TTFont("Consolas", "C:/Windows/Fonts/consola.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="ArialBold")

saved = json.loads(Path("ci/github-run.json").read_text(encoding="utf-8-sig"))
deployment = json.loads(Path("ci/server-search.json").read_text(encoding="utf-8"))
run = saved["run"]
jobs = saved["jobs"]
if isinstance(jobs, dict):
    jobs = [jobs]
artifacts = saved["artifacts"]
if isinstance(artifacts, dict):
    artifacts = [artifacts]
if run["conclusion"] != "success" or not any(a["name"] == "book-catalog-jar" for a in artifacts):
    raise SystemExit("The saved run must have succeeded and contain the expected artifact.")
if not any(step["name"] == "Maven cache hit = true" for job in jobs for step in job["steps"]):
    raise SystemExit("The saved run does not confirm a Maven cache hit.")
if not deployment["passed"] or deployment["commit"] != run["head_sha"]:
    raise SystemExit("Server deployment must match the verified CI commit.")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleRu", fontName="ArialBold", fontSize=19, leading=24,
                          textColor=colors.HexColor("#18375A"), spaceAfter=12))
styles.add(ParagraphStyle(name="H1Ru", fontName="ArialBold", fontSize=12, leading=16,
                          textColor=colors.HexColor("#18375A"), spaceBefore=11, spaceAfter=6,
                          keepWithNext=True))
styles.add(ParagraphStyle(name="BodyRu", fontName="Arial", fontSize=9.5, leading=14, spaceAfter=7))
styles.add(ParagraphStyle(name="CodeRu", fontName="Consolas", fontSize=7.6, leading=10.4,
                          leftIndent=6, rightIndent=6, spaceAfter=2,
                          backColor=colors.HexColor("#F2F5F8")))
styles.add(ParagraphStyle(name="SmallRu", fontName="Arial", fontSize=8, leading=11))

doc = SimpleDocTemplate("ci/Отчёт GitHub Actions.pdf", pagesize=A4,
                        leftMargin=19*mm, rightMargin=19*mm, topMargin=18*mm, bottomMargin=18*mm,
                        title="GitHub Actions — Каталог книг", author="Юлия Ведина")
story = []


def p(text, style="BodyRu"):
    story.append(Paragraph(text, styles[style]))


def heading(text):
    p(text, "H1Ru")


def make_table(rows, widths):
    content = [[Paragraph(escape(str(cell)), styles["SmallRu"]) for cell in row] for row in rows]
    table = Table(content, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E5EDF5")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C4CFDB")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(table)


p("GitHub Actions<br/>Сборка и тестирование «Каталога книг»", "TitleRu")
p("Автор: Юлия Ведина &nbsp;&nbsp;•&nbsp;&nbsp; 4 декабря 2026 года")
heading("1. Выбранный проект")
p('«Каталог книг» — консольное приложение на Java 17. Оно добавляет книги, ищет по автору, '
  'позволяет выдавать и возвращать экземпляры. Исходный код компилируется в исполняемый JAR; '
  'данные каталога хранятся в памяти.')
p('Открытый репозиторий: <link href="https://github.com/JuliGalaxy/BookCatalog" color="blue">'
  'github.com/JuliGalaxy/BookCatalog</link>. Конфигурация: .github/workflows/ci-cd.yml.')
heading("2. События и задание")
p('Workflow запускается на каждый push, при создании или обновлении pull request, а также вручную '
  'через workflow_dispatch. Одна задача build выполняется на ubuntu-latest с правом contents: read.')
make_table([
    ["Шаг", "Назначение"],
    ["actions/checkout@v4", "Получает исходный код репозитория."],
    ["actions/setup-java@v4", "Устанавливает Temurin JDK 17 и подключает кэш Maven по pom.xml."],
    ["Maven cache hit", "Показывает в имени шага, восстановлен ли кэш Maven."],
    ["mvn clean verify", "Компилирует код и собирает исполняемый JAR с главным классом Main."],
    ["Проверки Python", "Выполняют 13 сценариев каталога и 5 проверок загрузки файла и ошибок."],
    ["Проверка деплоя", "Четыре теста проверяют, что ошибка, PR или другой коммит не разрешают установку."],
    ["Проверка JAR", "Запускает собранный JAR и сверяет вывод с ожидаемым."],
    ["actions/upload-artifact@v4", "Сохраняет JAR под именем book-catalog-jar для скачивания."],
], [55*mm, 115*mm])
heading("3. Кэширование и распространение")
p('В pom.xml заданы плагины Maven. Внешних библиотек у приложения нет, однако Maven скачивает '
  'плагины и их транзитивные зависимости. setup-java с cache: maven сохраняет локальный '
  'репозиторий Maven и восстанавливает его при совпадении ключа на следующих запусках. '
  'В проверенном повторном запуске шаг «Maven cache hit = true» подтвердил восстановление кэша.')
p('Результат сборки доступен как артефакт в разделе Artifacts страницы запуска. '
  'Сервер Ubuntu расположен в частной сети и сам проверяет состояние CI через публичный API GitHub. '
  'Таймер systemd запускает проверку каждые пять минут. После успешного push-запуска '
  'для текущего коммита main сервер получает именно этот исходный код, собирает JAR на JDK 17 '
  'и проверяет его запуск. Только затем ссылка current атомарно переключается на новый релиз; '
  'предыдущие версии сохраняются. Сервер пересобирает проверенный исходный код, а не скачивает '
  'артефакт GitHub. Пароль сервера в репозитории и GitHub Actions не хранится.')
heading("4. Результат проверки")
p('Запуск для коммита <b>' + escape(run["head_sha"][:7]) + '</b> завершился со статусом '
  '<b>success</b>. Сборка, обе группы тестов, проверка запуска JAR и публикация артефакта '
  'успешны. Артефакт book-catalog-jar создан и не просрочен.')
p('Запуск: <link href="' + escape(run["html_url"]) + '" color="blue">' + escape(run["html_url"]) +
  '</link>. Данные публичного API о запуске, шагах и артефакте сохранены в ci/github-run.json.')
p('Проверено развёртывание коммита <b>' + escape(deployment["commit"][:7]) +
  '</b> на Ubuntu 24.04: таймер активен, загружены 100 книг, прошли поиск по названию '
  '«Анна», «Анна Каренина» и «Казаки», выдача и возврат. Результат сохранён в ci/server-search.json.')
p('Локально также выполнены mvn clean verify, повторная сборка Maven в offline-режиме '
  'с уже загруженными плагинами, 13 основных и 5 дополнительных проверок. '
  'При запуске тестов локальный Python и JDK 17 должны быть доступны в PATH.')
heading("5. Как использовать результат")
p('На сервере пользователь dion переходит в каталог <font name="Consolas">~/bookcatalog/current</font> '
  'и запускает <font name="Consolas">java -Dfile.encoding=UTF-8 -jar book-catalog.jar '
  '--catalog catalog-100.txt</font>. Приложение консольное и хранит данные в памяти сеанса. '
  'Состояние таймера проверяется командой <font name="Consolas">systemctl status bookcatalog-sync.timer</font>.')
story.append(PageBreak())
heading("6. Код .github/workflows/ci-cd.yml")
lines = Path(".github/workflows/ci-cd.yml").read_text(encoding="utf-8").splitlines()
for start in range(0, len(lines), 20):
    story.append(Preformatted("\n".join(lines[start:start+20]), styles["CodeRu"]))
    story.append(Spacer(1, 3*mm))


def footer(canvas, document):
    canvas.setFont("Arial", 8)
    canvas.setFillColor(colors.HexColor("#667788"))
    canvas.drawRightString(A4[0] - 19*mm, 10*mm, str(document.page))


doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("Created ci/Отчёт GitHub Actions.pdf")
