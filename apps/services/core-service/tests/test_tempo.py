"""Testes do utilitario de data/hora (utc_agora)."""

from datetime import datetime, timezone

from app.core.tempo import utc_agora


def test_utc_agora_retorna_datetime_sem_tzinfo():
    agora = utc_agora()

    assert isinstance(agora, datetime)
    assert agora.tzinfo is None


def test_utc_agora_esta_em_utc():
    antes = datetime.now(timezone.utc).replace(tzinfo=None)
    agora = utc_agora()
    depois = datetime.now(timezone.utc).replace(tzinfo=None)

    assert antes <= agora <= depois
