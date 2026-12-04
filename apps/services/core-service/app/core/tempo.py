"""Utilitarios de data/hora usados pelos modelos."""

from datetime import datetime, timezone


def utc_agora() -> datetime:
    """Momento atual em UTC, sem tzinfo.

    Substitui `datetime.utcnow()` (obsoleto no Python 3.12) mantendo o mesmo
    formato gravado hoje nas colunas `DateTime` (naive, em UTC), o que evita
    migracao de banco.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)
