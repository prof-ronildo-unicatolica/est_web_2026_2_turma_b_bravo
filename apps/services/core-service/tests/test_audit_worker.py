"""Testes do worker de auditoria: a senha do RabbitMQ nao pode ir para o log."""

import asyncio
import logging

import pytest

from app.workers import audit_worker
from app.workers.audit_worker import url_sem_senha

SENHA = "s3nh4-secreta"
URL_COM_SENHA = f"amqp://stayflow:{SENHA}@rabbitmq:5672/"


@pytest.mark.parametrize(
    ("url", "esperado"),
    [
        (URL_COM_SENHA, "amqp://stayflow:***@rabbitmq:5672/"),
        ("amqp://stayflow:abc@rabbitmq/", "amqp://stayflow:***@rabbitmq/"),
        ("mongodb://admin:x@mongodb:27017", "mongodb://admin:***@mongodb:27017"),
    ],
)
def test_url_sem_senha_troca_a_senha_por_asteriscos(url, esperado):
    assert url_sem_senha(url) == esperado


@pytest.mark.parametrize(
    "url", ["amqp://rabbitmq:5672/", "amqp://stayflow@rabbitmq:5672/", "mongodb://localhost:27017"]
)
def test_url_sem_senha_nao_altera_url_sem_senha(url):
    assert url_sem_senha(url) == url


def test_worker_nao_escreve_a_senha_do_rabbitmq_no_log(monkeypatch, caplog):
    async def conexao_cancelada(url):
        raise asyncio.CancelledError

    monkeypatch.setattr(audit_worker.settings, "RABBITMQ_URL", URL_COM_SENHA)
    monkeypatch.setattr(audit_worker.aio_pika, "connect_robust", conexao_cancelada)
    caplog.set_level(logging.INFO, logger="audit_worker")

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(audit_worker.main())

    assert "Conectando ao RabbitMQ" in caplog.text
    assert "stayflow:***@rabbitmq:5672" in caplog.text
    assert SENHA not in caplog.text
