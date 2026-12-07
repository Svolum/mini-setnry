import argparse
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "event.json"
EXPECTED_FINGERPRINT = "f4a83d05a2ed8aa8b486ea4128e7eb9419167adc5b75b66c4246f53c4f8eb7ff"


def send_event(url: str, event: dict) -> tuple[int, dict]:
    request = Request(
        url,
        data=json.dumps(event, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=5) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        with error:
            return error.code, json.load(error)
    except URLError as error:
        raise SystemExit(f"Сервер по адресу {url} недоступен. Запусти его по README.") from error


def main() -> None:
    parser = argparse.ArgumentParser(description="Проверить приём событий на запущенном сервере.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    url = f"{args.base_url.rstrip('/')}/events"
    event = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    second_event = {
        **event,
        "message": "Некорректный заказ №43",
        "traceback": event["traceback"].replace("№42", "№43"),
    }

    first_status, first = send_event(url, event)
    second_status, second = send_event(url, second_event)
    bad_status, _ = send_event(url, {**event, "line": 0})

    assert first_status == second_status == 201, (first_status, first, second_status, second)
    assert first["id"] != second["id"], (first, second)
    assert first["fingerprint"] == second["fingerprint"] == EXPECTED_FINGERPRINT, (first, second)
    assert bad_status == 422, bad_status
    print(f"OK: 201, 201, 422. События {first['id']} и {second['id']} попали в одну группу.")


if __name__ == "__main__":
    main()

