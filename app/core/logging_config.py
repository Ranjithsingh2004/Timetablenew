import logging
import logging.config
import sys
from pathlib import Path
from typing import Dict, Any

from app.core.config import get_settings


def get_logging_config() -> Dict[str, Any]:
    """
    Generate logging configuration dictionary for logging.config.dictConfig.

    Configures:
    - Rotating file handler (max 10MB, keeps 5 backups)
    - Console handler for stdout
    - Structured, timestamped messages
    - Integration with uvicorn loggers
    """
    settings = get_settings()

    # Ensure log directory exists
    log_path = Path(settings.LOG_PATH)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
            "detailed": {
                "format": (
                    "%(asctime)s - %(name)s - %(levelname)s - "
                    "[%(filename)s:%(lineno)d] - %(funcName)s - %(message)s"
                ),
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
            "uvicorn": {
                "format": "%(asctime)s - %(levelname)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": settings.LOG_LEVEL,
                "formatter": "default",
                "stream": sys.stdout,
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": settings.LOG_LEVEL,
                "formatter": "detailed",
                "filename": settings.LOG_PATH,
                "maxBytes": settings.LOG_MAX_BYTES,
                "backupCount": settings.LOG_BACKUP_COUNT,
                "encoding": "utf-8",
            },
            "uvicorn_console": {
                "class": "logging.StreamHandler",
                "level": "INFO",
                "formatter": "uvicorn",
                "stream": sys.stdout,
            },
        },
        "loggers": {
            # Application loggers
            "app": {
                "level": settings.LOG_LEVEL,
                "handlers": ["console", "file"],
                "propagate": False,
            },
            # Uvicorn loggers
            "uvicorn": {
                "level": "INFO",
                "handlers": ["uvicorn_console", "file"],
                "propagate": False,
            },
            "uvicorn.error": {
                "level": "INFO",
                "handlers": ["uvicorn_console", "file"],
                "propagate": False,
            },
            "uvicorn.access": {
                "level": "INFO",
                "handlers": ["uvicorn_console", "file"],
                "propagate": False,
            },
        },
        "root": {
            "level": settings.LOG_LEVEL,
            "handlers": ["console", "file"],
        },
    }

    return config


def setup_logging() -> None:
    """
    Initialize application logging using the configuration from get_logging_config.
    Should be called once at application startup.
    """
    config = get_logging_config()
    logging.config.dictConfig(config)

    # Log startup message
    logger = logging.getLogger("app.core.logging_config")
    logger.info("Logging configured successfully")
    logger.debug(f"Log level: {get_settings().LOG_LEVEL}")
    logger.debug(f"Log file: {get_settings().LOG_PATH}")


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for the given name.

    Args:
        name: Logger name, typically __name__ of the calling module

    Returns:
        Configured logger instance
    """
    return logging.getLogger(f"app.{name}")
