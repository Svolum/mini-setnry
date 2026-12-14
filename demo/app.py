import argparse
import logging
import sys
import time
from tracker_connector import ExceptionHandler

# Настраиваем логгер
logger = logging.getLogger("demo_app")

def setup_logging(source):
    logger.setLevel(logging.DEBUG)
    # Чтобы не спамить в консоль стандартными логами, оставим только вывод в наш коннектор
    logger.propagate = False 
    
    handler = ExceptionHandler(
        source=source, 
        endpoint="http://127.0.0.1:8000/events"
    )
    logger.addHandler(handler)

def function_with_error(i):
    # Специально вызываем ошибку из одной и той же строки
    raise ValueError(f"Некорректный заказ №{i}")

def function_with_distinct_error():
    # Ошибка из другой строки (чтобы сформировать новую группу)
    raise ValueError("Совсем другая ошибка")

def main():
    parser = argparse.ArgumentParser(description="Mini Sentry Demo App")
    parser.add_argument("--source", required=True, help="Имя приложения")
    parser.add_argument("--repeat", type=int, default=1, help="Количество повторов")
    parser.add_argument("--include-distinct", action="store_true", help="Добавить ошибку из другой строки")
    
    args = parser.parse_args()
    
    setup_logging(args.source)

    print(f"Запуск демо. Source: {args.source}")

    # 1. Вызываем повторяющиеся ошибки (одна и та же строка)
    for i in range(1, args.repeat + 1):
        try:
            function_with_error(i)
        except ValueError:
            # Ловим и отправляем в логгер с exc_info=True
            logger.exception(f"Ошибка в цикле, повтор {i}")

    # 2. Вызываем ошибку из другой строки (если нужен флаг)
    if args.include_distinct:
        try:
            function_with_distinct_error()
        except ValueError:
            logger.exception("Ошибка из другой строки")

    # 3. Вызываем просто error без exc_info (коннектор должен её проигнорировать)
    logger.error("Ошибка без исключения")
    
    # Даем время на отправку HTTP-запросов перед закрытием
    time.sleep(1)
    print("Демо завершено.")

if __name__ == "__main__":
    main()