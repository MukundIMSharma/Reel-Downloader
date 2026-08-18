import logging
import shutil
from pathlib import Path

logger = logging.getLogger(__name__)


def remove_temporary_directory(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)
    logger.info("Temporary files cleaned")

