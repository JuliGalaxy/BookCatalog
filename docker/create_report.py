"""Generate the Docker assignment PDF from the actual saved verification results."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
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

local = json.loads(Path("docker/local-verification.json").read_text(encoding="utf-8"))
published = json.loads(Path("docker/published-verification.json").read_text(encoding="utf-8"))
run = json.loads(Path("docker/github-run.json").read_text(encoding="utf-8"))
if not local["passed"] or not published["passed"] or not published["pulled_anonymously"]:
    raise SystemExit("Docker verification is incomplete")
if len(run["jobs"]) != 3 or not all(job["conclusion"] == "success" for job in run["jobs"]):
    raise SystemExit("GitHub Actions jobs have not all succeeded")
if not published["image"].endswith("sha-" + run["head_sha"]):
    raise SystemExit("The checked image does not match the GitHub Actions commit")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleRu", fontName="ArialBold", fontSize=19, leading=24,
                          textColor=colors.HexColor("#18375A"), spaceAfter=12))
styles.add(ParagraphStyle(name="H1Ru", fontName="ArialBold", fontSize=12, leading=16,
                          textColor=colors.HexColor("#18375A"), spaceBefore=11, spaceAfter=6,
                          keepWithNext=True))
styles.add(ParagraphStyle(name="BodyRu", fontName="Arial", fontSize=9.5, leading=14, spaceAfter=7))
styles.add(ParagraphStyle(name="CodeRu", fontName="Consolas", fontSize=7, leading=9.5,
                          leftIndent=6, rightIndent=6, spaceAfter=2,
                          backColor=colors.HexColor("#F2F5F8")))
styles.add(ParagraphStyle(name="SmallRu", fontName="Arial", fontSize=8, leading=11))

doc = SimpleDocTemplate("docker/Отчёт Docker.pdf", pagesize=A4,
                        leftMargin=19*mm, rightMargin=19*mm, topMargin=18*mm, bottomMargin=18*mm,
                        title="Docker — Каталог книг", author="Юлия Ведина")
story = []


def p(text, style="BodyRu"):
    story.append(Paragraph(text, styles[style]))


def heading(text):
    p(text, "H1Ru")


def table(rows, widths):
    cells = [[Paragraph(escape(str(cell)), styles["SmallRu"]) for cell in row] for row in rows]
    block = Table(cells, colWidths=widths, repeatRows=1, hAlign="LEFT")
    block.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E5EDF5")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C4CFDB")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(block)


def code_file(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    for start in range(0, len(lines), 22):
        story.append(Preformatted("\n".join(lines[start:start + 22]), styles["CodeRu"]))
        story.append(Spacer(1, 3*mm))


p("Docker-образ и публикация в Registry<br/>«Каталог книг»", "TitleRu")
p("Автор: Юлия Ведина &nbsp;&nbsp;•&nbsp;&nbsp; 4 декабря 2026 года")
heading("1. Проект и репозиторий")
p('Выбран «Каталог книг» — консольное Java 17 приложение для добавления, поиска, выдачи и возврата книг. '
  'Данные хранятся в памяти сеанса.')
p('Открытый репозиторий: <link href="https://github.com/JuliGalaxy/BookCatalog" color="blue">'
  'github.com/JuliGalaxy/BookCatalog</link>. В нём доступны Dockerfile, '
  '.github/workflows/ci-cd.yml и инструкция README.md.')
heading("2. Многоэтапная сборка")
p('На этапе build образ maven:3.9-eclipse-temurin-17 собирает исполняемый JAR командой Maven. '
  'Этап runtime использует eclipse-temurin:17-jre и получает из предыдущего этапа только JAR. '
  'Исходники и Maven не копируются. Приложение запускается через ENTRYPOINT от непривилегированного пользователя.')
heading("3. Pipeline и теги")
p('Workflow запускается на push, pull request и вручную. Задание build собирает и тестирует Java-приложение. '
  'После его успеха задание container при push в main или ручном запуске на main получает код, '
  'входит в GHCR и собирает и публикует образ. Задание container-check на отдельном runner скачивает '
  'образ по тегу коммита и проверяет его запуск и состав runtime.')
table([
    ["Действие / job", "Назначение"],
    ["actions/checkout@v4", "Получение исходного кода."],
    ["actions/setup-java@v4", "Установка JDK 17 и кэширование Maven."],
    ["docker/login-action@v3", "Вход в ghcr.io с временным GITHUB_TOKEN."],
    ["docker/build-push-action@v6", "Многоэтапная сборка, тегирование и публикация."],
    ["container-check", "Скачивание опубликованного тега и проверка контейнера."],
], [63*mm, 107*mm])
p('Registry — GitHub Container Registry. Образу назначаются теги latest и sha-&lt;полный SHA коммита&gt;. '
  'Тег sha указывает на конкретную проверенную версию; latest обновляется при следующих успешных публикациях.')
heading("4. Результаты")
p('Локальная сборка выполнена командой docker build на сервере Ubuntu. Контейнер прошёл поиск по названию, '
  'выдачу и возврат. Дополнительно проверено отсутствие Maven, javac и исходников в /app. '
  'Результат сохранён в docker/local-verification.json.')
p('Публикация и проверка в GitHub Actions завершились успешно для коммита <b>' +
  escape(run["head_sha"][:7]) + '</b>. '
  '<link href="' + escape(run["html_url"]) + '" color="blue">Страница успешного запуска</link>.')
p('Проверенный тег: ' + escape(published["image"]) + '. '
  'Опубликованный образ скачан на Ubuntu без авторизации и запущен. '
  'Проверены поиск «Анна», выдача, повторный поиск и возврат; результаты совпали с ожиданием. '
  'Подтверждение — docker/published-verification.json.')
p('При проверке публичного API GitHub временно сработал лимит запросов. '
  'Результат job подтверждён по публичной странице запуска; скачивание и запуск проверены отдельно на сервере.')
heading("5. Скачивание и запуск")
p('Образ публичный. В Linux или PowerShell:')
code = [
    "docker pull ghcr.io/juligalaxy/bookcatalog:latest",
    "docker run --rm -it ghcr.io/juligalaxy/bookcatalog:latest",
]
story.append(Preformatted("\n".join(code), styles["CodeRu"]))
p('После запуска можно ввести add|Анна Каренина|Лев Толстой, затем find|Анна. '
  'Команда exit завершает сеанс. Для готового каталога из 100 книг в README приведена команда '
  'с подключением файла через volume.')
story.append(PageBreak())
heading("6. Dockerfile")
code_file("Dockerfile")
heading("7. Конфигурация GitHub Actions")
p("Полный текст .github/workflows/ci-cd.yml, включая сборку приложения, публикацию и проверку образа.")
code_file(".github/workflows/ci-cd.yml")


def footer(canvas, document):
    canvas.setFont("Arial", 8)
    canvas.setFillColor(colors.HexColor("#667788"))
    canvas.drawRightString(A4[0] - 19*mm, 10*mm, str(document.page))


doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("Created docker/Отчёт Docker.pdf")
