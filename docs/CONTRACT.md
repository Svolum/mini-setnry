# Общий контракт Mini Sentry

### Стек и файлы

- Python 3.11+, FastAPI, стандартный `sqlite3`. Для коннектора используйте стандартную библиотеку Python.
- Интерфейс на HTML, CSS и обычном JavaScript. FastAPI отдаёт страницу и API по одному адресу `http://127.0.0.1:8000`.
- Каждый участник меняет только файлы, перечисленные в своём задании. Объединение выполняется в общем репозитории. Запуск из его корня.

Основные файлы после объединения четырёх заданий.

```text
backend/
  __init__.py
  main.py
  db.py
  ingest.py
  queries.py
tracker_connector/
  __init__.py
  handler.py
demo/
  __init__.py
  app.py
frontend/
  index.html
  app.js
  style.css
requirements.txt
```

### Приём события

Основной сервер принимает события в версии 0.1.0. Маршруты чтения описывают интерфейс общего MVP.

Коннектор отправляет `POST /events` с заголовком `Content-Type: application/json`. `source` задаётся один раз при подключении коннектора к приложению. Несколько экземпляров одного приложения используют одно имя `source`.

```json
{
  "source": "orders-api",
  "exception_type": "builtins.ValueError",
  "message": "Некорректный заказ №42",
  "file": "demo/app.py",
  "line": 12,
  "traceback": "Traceback (most recent call last):\n  File \"demo/app.py\", line 12, in process_order\n    raise ValueError(message)\nValueError: Некорректный заказ №42\n"
}
```

| Поле | Тип и ограничения |
|---|---|
| `source` | Строка по шаблону `^[a-z0-9][a-z0-9_-]{0,62}$` |
| `exception_type` | Непустая строка с именем класса исключения в формате `модуль.класс` |
| `message` | Строка до 4 000 символов. Пустая строка допустима |
| `file` | Непустая строка. Относительный путь с `/` или имя файла |
| `line` | Целое число от 1 до 9 223 372 036 854 775 807 |
| `traceback` | Непустая строка до 64 000 символов |

Все шесть полей обязательны. Для лишних полей и невалидных данных возвращай `422` в стандартном формате FastAPI. Успешный ответ `201` содержит `id` записанного события и `fingerprint` его группы.

```json
{
  "id": 1,
  "fingerprint": "f4a83d05a2ed8aa8b486ea4128e7eb9419167adc5b75b66c4246f53c4f8eb7ff"
}
```

### Хранение и группировка

Один успешный `POST /events` добавляет одну строку в таблицу `events`. Сервер вычисляет `fingerprint` из массива `[source, exception_type, file, line]`. Используй `json.dumps` с `ensure_ascii=False` и `separators=(",", ":")`, затем UTF-8 и `hashlib.sha256(...).hexdigest()`. Это 64 строчных шестнадцатеричных символа. Группа объединяет ошибки одного типа, из одного приложения и одной строки кода. Разные тексты исключения внутри такой группы показываются в отдельных событиях. После изменения номера строки получится новая группа.

```sql
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    exception_type TEXT NOT NULL,
    message TEXT NOT NULL,
    file TEXT NOT NULL,
    line INTEGER NOT NULL,
    traceback TEXT NOT NULL,
    fingerprint TEXT NOT NULL,
    received_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_fingerprint ON events(fingerprint);
```

`received_at` — серверное время получения события в UTC. Используй ISO 8601 с шестью знаками долей секунды и суффиксом `Z`, например `2026-01-15T10:00:00.000000Z`.

### API чтения

| Запрос | Результат |
|---|---|
| `GET /sources` | `200` и объект `{"items":["billing-worker","orders-api"]}`. Источники уникальны, отсортированы по имени |
| `GET /issues` | `200` и объект `{"items":[...]}` со списком групп |
| `GET /issues?source=orders-api` | Тот же формат. В списке только группы с точным совпадением `source` |
| `GET /issues/{fingerprint}` | `200` и объект `{"issue":{...},"events":[...]}`. Для неизвестной группы верни `404` и `{"detail":"Issue not found"}` |

Если в источнике ещё нет событий или он неизвестен, список групп — `{"items":[]}`. При пустой базе `/sources` возвращает `{"items":[]}`. Группы отсортированы по `last_seen_at DESC, fingerprint ASC`. Подробности группы содержат до 20 последних событий в порядке `received_at DESC, id DESC`. `count` учитывает все события в группе.

Пример ответа `/issues/{fingerprint}`. Объект `issue` имеет ту же форму, что и каждый элемент `items` в `/issues`.

```json
{
  "issue": {
    "fingerprint": "f4a83d05a2ed8aa8b486ea4128e7eb9419167adc5b75b66c4246f53c4f8eb7ff",
    "source": "orders-api",
    "exception_type": "builtins.ValueError",
    "file": "demo/app.py",
    "line": 12,
    "count": 1,
    "last_seen_at": "2026-01-15T10:00:00.000000Z"
  },
  "events": [
    {
      "id": 1,
      "received_at": "2026-01-15T10:00:00.000000Z",
      "message": "Некорректный заказ №42",
      "traceback": "Traceback (most recent call last):\n  File \"demo/app.py\", line 12, in process_order\n    raise ValueError(message)\nValueError: Некорректный заказ №42\n"
    }
  ]
}
```
