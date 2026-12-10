"""Testes da carga de demonstracao (seed_demo) contra os modelos atuais."""

import logging

from app.db.seed_demo import seed_demo_data
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.usuario import Usuario


def _contagens(db_session):
    return {
        modelo.__name__: db_session.query(modelo).count()
        for modelo in (Usuario, Cidade, Hotel, Quarto, Reserva)
    }


def test_seed_demo_popula_catalogo_e_reserva(db_session):
    seed_demo_data(db_session)

    assert _contagens(db_session) == {
        "Usuario": 4,
        "Cidade": 5,
        "Hotel": 4,
        "Quarto": 6,
        "Reserva": 1,
    }

    hotel = db_session.query(Hotel).filter(Hotel.nome == "Monólitos Resort & Spa").one()
    assert hotel.cidade.nome == "Quixadá"
    assert hotel.imagem_url.startswith("https://")
    assert len(hotel.comodidades) == 5

    reserva = db_session.query(Reserva).one()
    assert reserva.status == "CONFIRMADA"
    assert reserva.valor_total == reserva.quarto.preco_diaria * 3


def test_seed_demo_e_idempotente(db_session):
    seed_demo_data(db_session)
    antes = _contagens(db_session)

    seed_demo_data(db_session)

    assert _contagens(db_session) == antes


def test_seed_demo_completa_banco_parcial_sem_sobrescrever(db_session):
    cidade = Cidade(nome="Quixadá", estado="CE")
    paula = Usuario(
        nome="Paula Antiga",
        email="paula@hotel.com",
        senha_hash="hash-ja-existente",
        is_admin=False,
    )
    db_session.add_all([cidade, paula])
    db_session.commit()
    hotel = Hotel(nome="Monólitos Resort & Spa", estrelas=3, cidade_id=cidade.id)
    db_session.add(hotel)
    db_session.commit()

    seed_demo_data(db_session)

    # O que ja existia nao e duplicado nem sobrescrito...
    assert _contagens(db_session)["Hotel"] == 4
    assert _contagens(db_session)["Cidade"] == 5
    db_session.refresh(hotel)
    db_session.refresh(paula)
    assert hotel.estrelas == 3
    assert paula.senha_hash == "hash-ja-existente"
    # ...mas o que faltava (quartos do hotel e a reserva) e criado.
    assert sorted(q.tipo for q in hotel.quartos) == ["LUXO", "SUITE_MASTER"]
    assert db_session.query(Reserva).one().usuario_id == paula.id


def test_seed_demo_registra_no_log_o_que_criou(db_session, caplog):
    with caplog.at_level(logging.INFO, logger="seed_demo"):
        seed_demo_data(db_session)

    mensagens = [registro.getMessage() for registro in caplog.records]
    assert "Usuário criado: paula@hotel.com (Admin: False)" in mensagens
    assert "Cidade criada: Quixadá/CE" in mensagens
    assert "Tarifa de temporada criada: Alta Temporada Verão (+25%)" in mensagens
    assert "Quarto criado: SUITE_MASTER (R$ 550.0/dia)" in mensagens

    caplog.clear()
    with caplog.at_level(logging.INFO, logger="seed_demo"):
        seed_demo_data(db_session)

    # Na segunda carga nada e criado: so as mensagens de inicio e fim.
    assert len(caplog.records) == 2
