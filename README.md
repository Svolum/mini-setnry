# Mini Sentry

Курсовой проект для команды из четырёх человек. Трекер принимает исключения Python-приложений и показывает повторяющиеся ошибки по источникам.

Версия **0.1.0** реализует приём событий по `POST /events`, проверку JSON, расчёт ключа группы и сохранение в SQLite. Следующие три задачи команды — Python-коннектор, API чтения и веб-интерфейс.

## 1. Запусти сервер

Нужен Python 3.11 или новее. Выполняй команды из папки `mini-sentry`, в которой лежит этот README.

**Windows PowerShell**

`py -3` запускает системный Python. Дальше команды используют отдельный Python из папки `.venv`.

~~~powershell
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

**Linux / macOS**

~~~bash
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

Открой `http://127.0.0.1:8000/docs` для просмотра схемы API и ручной отправки JSON. Сервер при запуске создаёт `tracker.db` в корне проекта. Для работы с другим файлом БД задай `TRACKER_DB_PATH` до запуска сервера.

## 2. Проверь приём событий

Оставь сервер запущенным. Во втором терминале открой ту же папку проекта.

~~~powershell
.\.venv\Scripts\python.exe -m scripts.smoke_test
~~~

На Linux и macOS используй `.venv/bin/python -m scripts.smoke_test`.

Ожидаемый результат — `OK: 201, 201, 422`. Скрипт отправляет два события из одной строки кода с разными сообщениями. У них разные `id` и одинаковый `fingerprint`. Событие со строкой `0` получает `422`. Каждый прогон сохраняет в БД два тестовых события.

## 3. Выложи основу на GitHub

Создай пустой репозиторий на GitHub, скопируй его HTTPS-адрес. В следующих командах подставь этот адрес вместо примера.

~~~bash
git init -b main
git add .
git commit -m "Initial event ingestion"
git remote add origin "https://github.com/YOUR-LOGIN/mini-sentry.git"
git push -u origin main
~~~

Первый коммит фиксирует общую основу. Дай коллегам доступ к репозиторию и передай ссылку с номером задачи из [заданий команды](docs/TEAM_TASKS.md). Каждый делает свою ветку от `main` и открывает pull request в `main`.

## 4. Раздай задачи

| Участник | Что делает | Как проверяет в своей ветке |
|---|---|---|
| 1 — владелец проекта(занято мной) | Приём событий и объединение кода | `scripts.smoke_test` на основном сервере |
| 2 | Python-коннектор и демо | Отправляет события через работающий `POST /events` |
| 3 | API чтения | Заполняет SQLite событиями через `POST /events`, проверяет ответы `GET` |
| 4 | Интерфейс | Запускает локальный стенд и использует те же URL, что в контракте |

Участник 4 запускает отдельный сервер с тестовыми данными из `examples/`.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn scripts.mock_read_api:app --host 127.0.0.1 --port 8001 --reload
~~~

На Linux и macOS замени `.\.venv\Scripts\python.exe` на `.venv/bin/python`. Страница открывается по `http://127.0.0.1:8001/`. Она может обращаться к `/sources`, `/issues?source=...` и `/issues/{fingerprint}` через относительные пути. Эти маршруты на порту 8001 отдают готовые примеры. После объединения открой страницу основного сервера на порту 8000 для проверки на настоящих данных.

## 5. Прими общий MVP

После слияния трёх задач запусти демо из раздела «Общая приёмка» в [заданиях команды](docs/TEAM_TASKS.md). Используй чистый файл БД. Пять событий должны дать три группы со счётчиками **3, 1 и 1**. Выбор `billing-worker` оставляет одну группу. В группе с тремя повторами видны три разных сообщения и их traceback.

## Проектирование

- [Общий контракт](docs/CONTRACT.md) — JSON, маршруты, формула fingerprint, таблица SQLite.
- [Задания команды](docs/TEAM_TASKS.md) — файлы каждого человека и критерии приёмки.
- [Mini_Sentry_Schemes.pdf](docs/design/Mini_Sentry_Schemes.pdf) — IDEF0, BPMN и диаграмма последовательности.
- [Mini_Sentry_Intake.bpmn](docs/design/Mini_Sentry_Intake.bpmn) — исходник диаграммы приёма.
