import logging

import main  # noqa: F401


def test_http_client_loggers_are_limited_to_warning() -> None:
    for logger_name in ("httpx", "httpcore", "urllib3", "botocore"):
        assert logging.getLogger(logger_name).getEffectiveLevel() >= logging.WARNING
