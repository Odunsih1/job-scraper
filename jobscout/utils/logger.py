import logging


def configure_logging(level: str = "INFO") -> None:
    # httpx request logs can contain query strings; keep API keys out of logs.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
