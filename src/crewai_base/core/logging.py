import json
import logging
import time


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps(
            {
                "time": time.time(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            },
            ensure_ascii=False,
        )


def configure_logging():
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    for name in ("httpx", "httpcore", "openai", "crewai"):
        logging.getLogger(name).setLevel(logging.ERROR)
