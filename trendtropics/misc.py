from logging import getLogger
from pathlib import Path


WORKDIR = Path(__file__).parent.parent / 'workdir'
WORKDIR.mkdir(exist_ok=True)

REQUESTS_CACHE = WORKDIR / 'http_cache.sqlite'
WORD_FREQS_PARQUET = WORKDIR / 'word_freqs.parquet'

logger = getLogger(__name__)
logger.info(f"Work directory set at '{WORKDIR}'.")


class TrendTropicsException(Exception):
    pass

