КАТАЛОГ КНИГ

Консольная программа Java 17 хранит книги в памяти до завершения.
Подробная инструкция и пример диалога находятся в README.md.
Ввод UTF-8 по одной команде в строке:
add|название|автор
find|часть названия или имени автора
lend|номер
return|номер
exit

Сборка и запуск из корня проекта в PowerShell:
New-Item -ItemType Directory -Force out
javac -encoding UTF-8 --release 17 -d out src/Main.java
java '-Dfile.encoding=UTF-8' -cp out Main
После запуска программа ожидает ввода команды.
Если в PATH несколько версий Java, используйте полный путь к java.exe и javac.exe из одной JDK 17.

Для запуска с готовым каталогом из 100 книг после сборки выполните:
java '-Dfile.encoding=UTF-8' -cp out Main --catalog tests/catalog-100.txt
После загрузки можно искать, выдавать и возвращать книги в том же сеансе.
Каталог живёт до выхода. Проверка загрузки: evidence/catalog-startup.json.

Проверка с Python 3 и JDK 17 на Windows:
$env:BOOKCATALOG_JAVA_HOME = 'C:\Program Files\Java\jdk-17'
python tests/run.py src evidence/verified
В src/Main.java 144 непустые строки, строк только с комментариями нет.
Требования, карта, журнал и памятка находятся в process/, сценарии в tests/, фактические результаты в evidence/, промпты в prompts/.
