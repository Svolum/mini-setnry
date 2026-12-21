import logging
import json
import urllib.request
import os
import traceback

class ExceptionHandler(logging.Handler):
    def __init__(self, *, source, endpoint, project_root=None):
        super().__init__()
        self.source = source
        self.endpoint = endpoint
        self.project_root = project_root or os.getcwd()

    def emit(self, record):
        # Обрабатываем только ошибки (ERROR и выше) с объектом исключения
        if record.levelno < logging.ERROR or not record.exc_info:
            return

        try:
            exc_type, exc_value, exc_tb = record.exc_info
            
            # Получаем тип исключения в формате "модуль.класс"
            exception_type = f"{exc_type.__module__}.{exc_type.__qualname__}"
            # Получаем текст ошибки
            message = str(exc_value)
            # Получаем traceback
            tb_text = "".join(traceback.format_exception(*record.exc_info))

            # Ищем последний кадр (где произошла ошибка), чтобы взять файл и строку
            last_frame = traceback.extract_tb(exc_tb)[-1]
            file_path = last_frame.filename
            line_no = last_frame.lineno

            # Делаем путь относительным, если файл находится внутри project_root
            try:
                if os.path.isabs(file_path) or file_path.startswith(self.project_root):
                    file_path = os.path.relpath(file_path, self.project_root)
            except ValueError:
                pass # Если пути на разных дисках, оставляем как есть

            # Заменяем обратные слеши Windows на прямые для контракта
            file_path = file_path.replace("\\", "/")

            # Обрезаем до лимитов контракта
            message = message[:4000]
            tb_text = tb_text[:64000]

            payload = {
                "source": self.source,
                "exception_type": exception_type,
                "message": message,
                "file": file_path,
                "line": line_no,
                "traceback": tb_text
            }

            # Отправка JSON через стандартный urllib
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(
                self.endpoint,
                data=data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            
            with urllib.request.urlopen(req, timeout=5) as response:
                # Если статус не 201, это вызовет ошибку, но мы ее просто пропустим
                if response.status != 201:
                    print(f"[Connector] Server returned {response.status}")
                    
        except Exception as e:
            # Если коннектор сам упал при отправке, выводим это в консоль, 
            # но не даем упасть самому приложению
            print(f"[Connector] Failed to send event: {e}")