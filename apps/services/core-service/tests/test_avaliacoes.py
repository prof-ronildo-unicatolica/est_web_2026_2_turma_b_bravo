"""Testes de integracao do modulo de avaliacoes (/api/v1/avaliacoes).

Cobrem:
- Criar avaliacao de uma reserva concluida
- Regras de negocio: reserva inexistente, de outro usuario, cancelada,
  nota fora de 1 a 5 e reserva ja avaliada
- Listagem publica das avaliacoes de um hotel, com o nome de quem avaliou
"""

from datetime import date, timedelta
from uuid import uuid4

import pytest

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.models.avaliacao import Avaliacao
from app.models.cidade import Cidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.usuario import Usuario

AVALIACOES = f"{settings.API_V1_STR}/avaliacoes"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _salvar(db_session, entidade):
    db_session.add(entidade)
    db_session.commit()
    db_session.refresh(entidade)
    return entidade


@pytest.fixture
def quarto(db_session):
    cidade = _salvar(db_session, Cidade(nome="Jericoacoara", estado="CE"))
    hotel = _salvar(
        db_session, Hotel(nome="Pousada Vila Jeri", estrelas=5, cidade_id=cidade.id)
    )
    return _salvar(
        db_session,
        Quarto(
            hotel_id=hotel.id,
            tipo="Suite Master",
            capacidade_adultos=2,
            capacidade_criancas=1,
            preco_diaria=450.0,
        ),
    )


@pytest.fixture
def outro_usuario(db_session):
    usuario = _salvar(
        db_session,
        Usuario(
            nome="Outro Cliente",
            email="outro@test.com",
            senha_hash=get_password_hash("outro123"),
            is_admin=False,
        ),
    )
    return usuario, create_access_token(subject=usuario.email)


def _criar_reserva(db_session, usuario, quarto, status="CONCLUIDA"):
    """Cria direto no banco uma reserva ja finalizada, pronta para ser avaliada."""
    checkin = date.today() - timedelta(days=10)
    return _salvar(
        db_session,
        Reserva(
            usuario_id=usuario.id,
            quarto_id=quarto.id,
            checkin=checkin,
            checkout=checkin + timedelta(days=3),
            num_adultos=2,
            status=status,
            valor_total=1350.0,
        ),
    )


def _payload(reserva_id, nota: int = 5, **extras) -> dict:
    return {"reserva_id": str(reserva_id), "nota": nota, **extras}


# ──── CRIAR AVALIACAO ───────────────────────────────────────────────────────


def test_criar_avaliacao_com_sucesso(client, db_session, client_user, quarto):
    usuario, token = client_user
    reserva = _criar_reserva(db_session, usuario, quarto)

    response = client.post(
        AVALIACOES,
        json=_payload(reserva.id, nota=5, comentario="Estadia perfeita"),
        headers=_auth(token),
    )

    assert response.status_code == 201
    corpo = response.json()
    assert corpo["nota"] == 5
    assert corpo["comentario"] == "Estadia perfeita"
    assert corpo["hotel_id"] == quarto.hotel_id
    assert corpo["reserva_id"] == str(reserva.id)
    assert corpo["nome_usuario"] == usuario.nome


def test_criar_avaliacao_reserva_inexistente_retorna_404(client, client_user):
    _, token = client_user

    response = client.post(AVALIACOES, json=_payload(uuid4()), headers=_auth(token))

    assert response.status_code == 404


def test_criar_avaliacao_de_reserva_de_outro_usuario_retorna_403(
    client, db_session, client_user, outro_usuario, quarto
):
    _, token = client_user
    dono, _ = outro_usuario
    reserva_do_outro = _criar_reserva(db_session, dono, quarto)

    response = client.post(
        AVALIACOES, json=_payload(reserva_do_outro.id), headers=_auth(token)
    )

    assert response.status_code == 403


def test_criar_avaliacao_de_reserva_cancelada_retorna_400(
    client, db_session, client_user, quarto
):
    usuario, token = client_user
    reserva = _criar_reserva(db_session, usuario, quarto, status="CANCELADA")

    response = client.post(AVALIACOES, json=_payload(reserva.id), headers=_auth(token))

    assert response.status_code == 400


@pytest.mark.parametrize("nota_invalida", [0, 6])
def test_criar_avaliacao_com_nota_fora_do_limite_retorna_400(
    client, db_session, client_user, quarto, nota_invalida
):
    usuario, token = client_user
    reserva = _criar_reserva(db_session, usuario, quarto)

    response = client.post(
        AVALIACOES,
        json=_payload(reserva.id, nota=nota_invalida),
        headers=_auth(token),
    )

    assert response.status_code == 400


def test_criar_avaliacao_duas_vezes_na_mesma_reserva_retorna_409(
    client, db_session, client_user, quarto
):
    usuario, token = client_user
    reserva = _criar_reserva(db_session, usuario, quarto)
    payload = _payload(reserva.id, nota=4)

    primeira = client.post(AVALIACOES, json=payload, headers=_auth(token))
    segunda = client.post(AVALIACOES, json=payload, headers=_auth(token))

    assert primeira.status_code == 201
    assert segunda.status_code == 409


# ──── LISTAR AVALIACOES DO HOTEL ────────────────────────────────────────────


def test_listar_avaliacoes_do_hotel_traz_nome_de_cada_usuario(
    client, db_session, client_user, outro_usuario, quarto
):
    usuario, _ = client_user
    outro, _ = outro_usuario
    for autor, nota in ((usuario, 5), (outro, 3)):
        reserva = _criar_reserva(db_session, autor, quarto)
        _salvar(
            db_session,
            Avaliacao(
                usuario_id=autor.id,
                hotel_id=quarto.hotel_id,
                reserva_id=reserva.id,
                nota=nota,
            ),
        )

    response = client.get(f"{AVALIACOES}/hotel/{quarto.hotel_id}")

    assert response.status_code == 200
    avaliacoes = response.json()
    assert len(avaliacoes) == 2
    assert {a["nome_usuario"] for a in avaliacoes} == {usuario.nome, outro.nome}


def test_listar_avaliacoes_de_hotel_sem_avaliacoes_retorna_lista_vazia(client, quarto):
    response = client.get(f"{AVALIACOES}/hotel/{quarto.hotel_id}")

    assert response.status_code == 200
    assert response.json() == []
