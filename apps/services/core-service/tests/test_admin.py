"""Testes das rotas administrativas (/api/v1/admin) e do detalhe publico de hotel.

Cobre:
- Protecao do router: 401 sem token e 403 para usuario cliente
- CRUD de cidades e os 404 lancados para recursos inexistentes
- Sanitizacao de referencias no corpo (400) em hoteis, quartos e tarifas
- Caminho feliz dos CRUDs de quartos, comodidades, servicos e tarifas
- Validacao (422) de preco, multiplicador e periodo que distorceriam o valor da reserva
- Presenca dos status de erro documentados no schema OpenAPI (Swagger)
- Consulta de logs de auditoria: validacao do limite e fallback sem MongoDB
"""

import pytest

from app.core.config import settings
from app.models.cidade import Cidade
from app.models.comodidade import Comodidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto

ADMIN = f"{settings.API_V1_STR}/admin"
HOTEIS = f"{settings.API_V1_STR}/hoteis"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(admin_user):
    _, token = admin_user
    return _auth(token)


@pytest.fixture
def cidade(db_session):
    entidade = Cidade(nome="Fortaleza", estado="CE")
    db_session.add(entidade)
    db_session.commit()
    db_session.refresh(entidade)
    return entidade


@pytest.fixture
def comodidade(db_session):
    entidade = Comodidade(nome="Wi-Fi", icone="wifi")
    db_session.add(entidade)
    db_session.commit()
    db_session.refresh(entidade)
    return entidade


@pytest.fixture
def hotel(db_session, cidade):
    entidade = Hotel(nome="Hotel Teste", estrelas=4, cidade_id=cidade.id)
    db_session.add(entidade)
    db_session.commit()
    db_session.refresh(entidade)
    return entidade


# ──── PROTECAO DO ROUTER ────────────────────────────────────────────────────


def test_rotas_admin_exigem_token(client):
    response = client.get(f"{ADMIN}/hoteis")
    assert response.status_code == 401


def test_rotas_admin_bloqueiam_cliente(client, client_user):
    _, token = client_user
    response = client.get(f"{ADMIN}/hoteis", headers=_auth(token))
    assert response.status_code == 403


# ──── CIDADES ───────────────────────────────────────────────────────────────


def test_crud_cidade(client, admin_headers):
    criada = client.post(
        f"{ADMIN}/cidades",
        json={"nome": "Sobral", "estado": "CE"},
        headers=admin_headers,
    )
    assert criada.status_code == 201
    cidade_id = criada.json()["id"]

    atualizada = client.put(
        f"{ADMIN}/cidades/{cidade_id}",
        json={"nome": "Sobral-CE"},
        headers=admin_headers,
    )
    assert atualizada.status_code == 200
    assert atualizada.json() == {"id": cidade_id, "nome": "Sobral-CE", "estado": "CE"}

    listagem = client.get(f"{ADMIN}/cidades", headers=admin_headers)
    assert [c["id"] for c in listagem.json()] == [cidade_id]

    excluida = client.delete(f"{ADMIN}/cidades/{cidade_id}", headers=admin_headers)
    assert excluida.status_code == 204
    assert client.get(f"{ADMIN}/cidades", headers=admin_headers).json() == []


def test_atualizar_cidade_inexistente_retorna_404(client, admin_headers):
    response = client.put(
        f"{ADMIN}/cidades/9999", json={"nome": "Nada"}, headers=admin_headers
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Cidade nao encontrada"


@pytest.mark.parametrize(
    ("recurso", "mensagem"),
    [
        ("cidades", "Cidade nao encontrada"),
        ("comodidades", "Comodidade nao encontrada"),
        ("hoteis", "Hotel nao encontrado"),
        ("quartos", "Quarto nao encontrado"),
        ("servicos", "Servico nao encontrado"),
        ("tarifas", "Tarifa nao encontrada"),
    ],
)
def test_excluir_recurso_inexistente_retorna_404(
    client, admin_headers, recurso, mensagem
):
    response = client.delete(f"{ADMIN}/{recurso}/9999", headers=admin_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == mensagem


# ──── HOTEIS (sanitizacao de referencias) ──────────────────────────────────


def test_criar_hotel_com_comodidades(
    client, admin_headers, db_session, cidade, comodidade
):
    payload = {
        "nome": "Hotel Praia",
        "estrelas": 5,
        "cidade_id": cidade.id,
        "comodidade_ids": [comodidade.id],
    }
    response = client.post(f"{ADMIN}/hoteis", json=payload, headers=admin_headers)
    assert response.status_code == 201

    hotel_criado = db_session.get(Hotel, response.json()["id"])
    assert [c.id for c in hotel_criado.comodidades] == [comodidade.id]


def test_criar_hotel_com_cidade_inexistente_retorna_400(client, admin_headers):
    payload = {"nome": "Hotel Fantasma", "estrelas": 3, "cidade_id": 9999}
    response = client.post(f"{ADMIN}/hoteis", json=payload, headers=admin_headers)
    assert response.status_code == 400
    assert "cidade_id" in response.json()["detail"]


def test_criar_hotel_com_comodidade_inexistente_retorna_400(
    client, admin_headers, cidade
):
    payload = {
        "nome": "Hotel Fantasma",
        "estrelas": 3,
        "cidade_id": cidade.id,
        "comodidade_ids": [9999],
    }
    response = client.post(f"{ADMIN}/hoteis", json=payload, headers=admin_headers)
    assert response.status_code == 400
    assert "comodidade_ids" in response.json()["detail"]


def test_atualizar_hotel_substitui_comodidades(
    client, admin_headers, db_session, hotel, comodidade
):
    hotel.comodidades = [comodidade]
    db_session.commit()

    response = client.put(
        f"{ADMIN}/hoteis/{hotel.id}",
        json={"nome": "Hotel Renomeado", "comodidade_ids": []},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["nome"] == "Hotel Renomeado"

    db_session.refresh(hotel)
    assert hotel.comodidades == []


def test_atualizar_hotel_sem_comodidade_ids_preserva_comodidades(
    client, admin_headers, db_session, hotel, comodidade
):
    hotel.comodidades = [comodidade]
    db_session.commit()

    response = client.put(
        f"{ADMIN}/hoteis/{hotel.id}", json={"estrelas": 2}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["estrelas"] == 2

    db_session.refresh(hotel)
    assert [c.id for c in hotel.comodidades] == [comodidade.id]


# ──── QUARTOS E TARIFAS (sanitizacao de referencias) ───────────────────────


def test_criar_quarto_com_hotel_inexistente_retorna_400(client, admin_headers):
    payload = {"hotel_id": 9999, "tipo": "Simples", "preco_diaria": 150.0}
    response = client.post(f"{ADMIN}/quartos", json=payload, headers=admin_headers)
    assert response.status_code == 400
    assert "hotel_id" in response.json()["detail"]


def test_criar_quarto_valido(client, admin_headers, hotel):
    payload = {"hotel_id": hotel.id, "tipo": "Casal Luxo", "preco_diaria": 320.0}
    response = client.post(f"{ADMIN}/quartos", json=payload, headers=admin_headers)
    assert response.status_code == 201
    assert response.json()["hotel_id"] == hotel.id


def test_criar_tarifa_sem_hotel_vale_para_toda_rede(client, admin_headers):
    payload = {
        "nome": "Alta Temporada",
        "data_inicio": "2026-12-20",
        "data_fim": "2027-01-10",
        "multiplicador": 1.3,
    }
    response = client.post(f"{ADMIN}/tarifas", json=payload, headers=admin_headers)
    assert response.status_code == 201
    assert response.json()["hotel_id"] is None


def test_criar_tarifa_com_hotel_inexistente_retorna_400(client, admin_headers):
    payload = {
        "nome": "Carnaval",
        "data_inicio": "2027-02-13",
        "data_fim": "2027-02-18",
        "multiplicador": 1.5,
        "hotel_id": 9999,
    }
    response = client.post(f"{ADMIN}/tarifas", json=payload, headers=admin_headers)
    assert response.status_code == 400


# ──── QUARTOS (atualizar, listar e excluir) ────────────────────────────────


@pytest.fixture
def quarto(db_session, hotel):
    entidade = Quarto(
        hotel_id=hotel.id,
        tipo="Casal",
        capacidade_adultos=2,
        capacidade_criancas=1,
        preco_diaria=200.0,
    )
    db_session.add(entidade)
    db_session.commit()
    db_session.refresh(entidade)
    return entidade


def test_atualizar_quarto_altera_apenas_os_campos_enviados(
    client, admin_headers, quarto
):
    response = client.put(
        f"{ADMIN}/quartos/{quarto.id}",
        json={"preco_diaria": 260.0},
        headers=admin_headers,
    )

    assert response.status_code == 200
    corpo = response.json()
    assert corpo["preco_diaria"] == 260.0
    assert corpo["tipo"] == "Casal"
    assert corpo["capacidade_criancas"] == 1


def test_atualizar_quarto_inexistente_retorna_404(client, admin_headers):
    response = client.put(
        f"{ADMIN}/quartos/9999", json={"tipo": "Nada"}, headers=admin_headers
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Quarto nao encontrado"


def test_listar_quartos_filtra_por_hotel(
    client, admin_headers, db_session, cidade, quarto
):
    outro_hotel = Hotel(nome="Outro Hotel", estrelas=3, cidade_id=cidade.id)
    db_session.add(outro_hotel)
    db_session.commit()
    db_session.add(Quarto(hotel_id=outro_hotel.id, tipo="Solteiro", preco_diaria=90.0))
    db_session.commit()

    todos = client.get(f"{ADMIN}/quartos", headers=admin_headers)
    filtrados = client.get(
        f"{ADMIN}/quartos", params={"hotel_id": quarto.hotel_id}, headers=admin_headers
    )

    assert len(todos.json()) == 2
    assert [q["id"] for q in filtrados.json()] == [quarto.id]


def test_excluir_quarto_remove_da_listagem(client, admin_headers, quarto):
    excluido = client.delete(f"{ADMIN}/quartos/{quarto.id}", headers=admin_headers)

    assert excluido.status_code == 204
    assert client.get(f"{ADMIN}/quartos", headers=admin_headers).json() == []


# ──── COMODIDADES, SERVICOS E TARIFAS (caminho feliz) ──────────────────────


def test_crud_comodidade_usa_icone_padrao_e_lista_por_nome(client, admin_headers):
    piscina = client.post(
        f"{ADMIN}/comodidades", json={"nome": "Piscina"}, headers=admin_headers
    )
    client.post(
        f"{ADMIN}/comodidades",
        json={"nome": "Academia", "icone": "dumbbell"},
        headers=admin_headers,
    )
    assert piscina.status_code == 201
    assert piscina.json()["icone"] == "star"

    listagem = client.get(f"{ADMIN}/comodidades", headers=admin_headers)
    assert [c["nome"] for c in listagem.json()] == ["Academia", "Piscina"]

    excluida = client.delete(
        f"{ADMIN}/comodidades/{piscina.json()['id']}", headers=admin_headers
    )
    assert excluida.status_code == 204
    restantes = client.get(f"{ADMIN}/comodidades", headers=admin_headers).json()
    assert [c["nome"] for c in restantes] == ["Academia"]


def test_crud_servico_adicional(client, admin_headers):
    criado = client.post(
        f"{ADMIN}/servicos",
        json={"nome": "Cafe da manha", "preco": 35.0},
        headers=admin_headers,
    )
    assert criado.status_code == 201
    assert criado.json()["descricao"] is None
    servico_id = criado.json()["id"]

    listagem = client.get(f"{ADMIN}/servicos", headers=admin_headers)
    assert [s["id"] for s in listagem.json()] == [servico_id]

    excluido = client.delete(f"{ADMIN}/servicos/{servico_id}", headers=admin_headers)
    assert excluido.status_code == 204
    assert client.get(f"{ADMIN}/servicos", headers=admin_headers).json() == []


def test_listar_tarifas_ordena_por_inicio_e_excluir_remove(client, admin_headers):
    def criar(nome: str, inicio: str, fim: str) -> int:
        payload = {
            "nome": nome,
            "data_inicio": inicio,
            "data_fim": fim,
            "multiplicador": 1.2,
        }
        resposta = client.post(f"{ADMIN}/tarifas", json=payload, headers=admin_headers)
        assert resposta.status_code == 201
        return resposta.json()["id"]

    carnaval = criar("Carnaval", "2027-02-13", "2027-02-18")
    reveillon = criar("Reveillon", "2026-12-28", "2027-01-02")

    listagem = client.get(f"{ADMIN}/tarifas", headers=admin_headers)
    assert [t["id"] for t in listagem.json()] == [reveillon, carnaval]

    excluida = client.delete(f"{ADMIN}/tarifas/{carnaval}", headers=admin_headers)
    assert excluida.status_code == 204
    restantes = client.get(f"{ADMIN}/tarifas", headers=admin_headers).json()
    assert [t["id"] for t in restantes] == [reveillon]


# ──── VALORES QUE DISTORCERIAM O PRECO DA RESERVA ───────────────────────────


@pytest.mark.parametrize("multiplicador", [0, -1.5])
def test_criar_tarifa_com_multiplicador_nao_positivo_retorna_422(
    client, admin_headers, multiplicador
):
    payload = {
        "nome": "Promocao Invalida",
        "data_inicio": "2027-03-01",
        "data_fim": "2027-03-10",
        "multiplicador": multiplicador,
    }
    response = client.post(f"{ADMIN}/tarifas", json=payload, headers=admin_headers)
    assert response.status_code == 422
    assert client.get(f"{ADMIN}/tarifas", headers=admin_headers).json() == []


def test_criar_tarifa_com_fim_antes_do_inicio_retorna_422(client, admin_headers):
    payload = {
        "nome": "Periodo Invertido",
        "data_inicio": "2027-03-10",
        "data_fim": "2027-03-01",
        "multiplicador": 1.2,
    }
    response = client.post(f"{ADMIN}/tarifas", json=payload, headers=admin_headers)
    assert response.status_code == 422
    assert "data_fim" in response.text
    assert client.get(f"{ADMIN}/tarifas", headers=admin_headers).json() == []


def test_criar_tarifa_de_um_unico_dia_e_aceita(client, admin_headers):
    payload = {
        "nome": "Feriado",
        "data_inicio": "2027-04-21",
        "data_fim": "2027-04-21",
        "multiplicador": 1.1,
    }
    response = client.post(f"{ADMIN}/tarifas", json=payload, headers=admin_headers)
    assert response.status_code == 201


@pytest.mark.parametrize("preco", [0, -150.0])
def test_criar_quarto_com_preco_nao_positivo_retorna_422(
    client, admin_headers, hotel, preco
):
    payload = {"hotel_id": hotel.id, "tipo": "Simples", "preco_diaria": preco}
    response = client.post(f"{ADMIN}/quartos", json=payload, headers=admin_headers)
    assert response.status_code == 422
    assert client.get(f"{ADMIN}/quartos", headers=admin_headers).json() == []


def test_atualizar_quarto_com_preco_nao_positivo_preserva_o_preco(
    client, admin_headers, quarto
):
    response = client.put(
        f"{ADMIN}/quartos/{quarto.id}",
        json={"preco_diaria": -10.0},
        headers=admin_headers,
    )
    assert response.status_code == 422
    listagem = client.get(f"{ADMIN}/quartos", headers=admin_headers).json()
    assert listagem[0]["preco_diaria"] == 200.0


def test_criar_servico_com_preco_negativo_retorna_422(client, admin_headers):
    response = client.post(
        f"{ADMIN}/servicos",
        json={"nome": "Desconto disfarcado", "preco": -50.0},
        headers=admin_headers,
    )
    assert response.status_code == 422


def test_criar_servico_gratuito_e_aceito(client, admin_headers):
    response = client.post(
        f"{ADMIN}/servicos",
        json={"nome": "Estacionamento cortesia", "preco": 0},
        headers=admin_headers,
    )
    assert response.status_code == 201


# ──── ROTA PUBLICA DE HOTEIS ────────────────────────────────────────────────


def test_detalhe_hotel_inexistente_retorna_404(client):
    response = client.get(f"{HOTEIS}/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Hotel nao encontrado"


# ──── DOCUMENTACAO OPENAPI (SWAGGER) ───────────────────────────────────────


def test_openapi_documenta_erros_das_rotas_admin(client):
    paths = client.get(f"{settings.API_V1_STR}/openapi.json").json()["paths"]

    # 401/403 herdados do router em qualquer rota admin
    listar_hoteis = paths[f"{ADMIN}/hoteis"]["get"]["responses"]
    assert {"401", "403"} <= set(listar_hoteis)

    # 404 nas rotas que recebem id na URL
    for recurso, chave in [
        ("cidades", "cidade_id"),
        ("comodidades", "comodidade_id"),
        ("hoteis", "hotel_id"),
        ("quartos", "quarto_id"),
        ("servicos", "servico_id"),
        ("tarifas", "tarifa_id"),
    ]:
        excluir = paths[f"{ADMIN}/{recurso}/{{{chave}}}"]["delete"]["responses"]
        assert "404" in excluir, f"DELETE /{recurso} sem 404 documentado"

    # 400 nas rotas que validam referencias no corpo
    assert "400" in paths[f"{ADMIN}/hoteis"]["post"]["responses"]
    assert "400" in paths[f"{ADMIN}/quartos"]["post"]["responses"]
    assert "400" in paths[f"{ADMIN}/tarifas"]["post"]["responses"]
    atualizar_hotel = paths[f"{ADMIN}/hoteis/{{hotel_id}}"]["put"]["responses"]
    assert {"400", "404"} <= set(atualizar_hotel)


def test_openapi_documenta_404_do_detalhe_publico_de_hotel(client):
    paths = client.get(f"{settings.API_V1_STR}/openapi.json").json()["paths"]
    assert "404" in paths[f"{HOTEIS}/{{hotel_id}}"]["get"]["responses"]


# ──── LOGS DE AUDITORIA (MONGODB) ──────────────────────────────────────────


class _MongoFalso:
    """Substitui o AsyncIOMotorClient: guarda o limite pedido e devolve eventos fixos."""

    limite_recebido: int | None = None

    def __init__(self, *args, **kwargs):
        self.eventos = [
            {"evento": "reserva.criada", "timestamp": "2026-12-01T10:00:00"}
        ]

    def __getitem__(self, nome):
        return self

    def find(self, *args, **kwargs):
        return self

    def sort(self, *args, **kwargs):
        return self

    def limit(self, limite):
        type(self).limite_recebido = limite
        return self

    async def to_list(self, length):
        return self.eventos[:length]


class _MongoIndisponivel:
    def __init__(self, *args, **kwargs):
        raise ConnectionError("mongodb fora do ar")


@pytest.mark.parametrize("limite", [0, -1, 201])
def test_logs_com_limite_fora_do_intervalo_retorna_422(client, admin_headers, limite):
    response = client.get(
        f"{ADMIN}/logs", params={"limite": limite}, headers=admin_headers
    )
    assert response.status_code == 422


def test_logs_repassa_o_limite_ao_mongodb(client, admin_headers, monkeypatch):
    monkeypatch.setattr("motor.motor_asyncio.AsyncIOMotorClient", _MongoFalso)

    response = client.get(
        f"{ADMIN}/logs", params={"limite": 200}, headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()[0]["evento"] == "reserva.criada"
    assert _MongoFalso.limite_recebido == 200


def test_logs_sem_limite_informado_usa_o_padrao(client, admin_headers, monkeypatch):
    monkeypatch.setattr("motor.motor_asyncio.AsyncIOMotorClient", _MongoFalso)

    response = client.get(f"{ADMIN}/logs", headers=admin_headers)

    assert response.status_code == 200
    assert _MongoFalso.limite_recebido == 50


def test_logs_com_mongodb_indisponivel_retorna_aviso(
    client, admin_headers, monkeypatch
):
    monkeypatch.setattr("motor.motor_asyncio.AsyncIOMotorClient", _MongoIndisponivel)

    response = client.get(f"{ADMIN}/logs", headers=admin_headers)

    assert response.status_code == 200
    assert response.json()[0]["evento"] == "aviso.mongodb_offline"
