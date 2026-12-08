"""Testes da carga de demonstracao (seed_demo) contra os modelos atuais."""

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
