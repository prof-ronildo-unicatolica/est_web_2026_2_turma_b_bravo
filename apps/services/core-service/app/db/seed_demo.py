"""Script de Carga de Dados Realista para Demonstração da Banca Avaliadora (Seed Demo).

Projeto: StayFlow (Equipe Bravo - Estágio II 2026.2)
Executar via:
    python -m app.db.seed_demo
ou
    docker compose run --rm core-service poetry run python -m app.db.seed_demo
"""

import logging
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.cidade import Cidade
from app.models.comodidade import Comodidade
from app.models.hotel import Hotel
from app.models.quarto import Quarto
from app.models.reserva import Reserva
from app.models.servico_adicional import ServicoAdicional
from app.models.tarifa_temporada import TarifaTemporada
from app.models.usuario import Usuario

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("seed_demo")


def _salvar(db: Session, registro):
    """Persiste o registro e devolve a instancia atualizada pelo banco."""
    db.add(registro)
    db.commit()
    db.refresh(registro)
    return registro


def _seed_usuarios(db: Session) -> dict[str, Usuario]:
    usuarios_data = [
        {
            "nome": "Prof. Ronildo (Avaliador)",
            "email": "ronildo@unicatolica.edu.br",
            "senha": "banca2026",
            "admin": True,
        },
        {
            "nome": "Kelvin Barros (Líder)",
            "email": "kelvin@hotel.com",
            "senha": "kelvin123",
            "admin": True,
        },
        {
            "nome": "Paula Mendes (Cliente)",
            "email": "paula@hotel.com",
            "senha": "paula123",
            "admin": False,
        },
        {
            "nome": "Lucas Silveira (Hóspede)",
            "email": "lucas@cliente.com",
            "senha": "cliente123",
            "admin": False,
        },
    ]

    usuarios_criados = {}
    for u in usuarios_data:
        usr = db.query(Usuario).filter(Usuario.email == u["email"]).first()
        if not usr:
            usr = _salvar(
                db,
                Usuario(
                    nome=u["nome"],
                    email=u["email"],
                    senha_hash=get_password_hash(u["senha"]),
                    is_admin=u["admin"],
                ),
            )
            logger.info("Usuário criado: %s (Admin: %s)", u["email"], u["admin"])
        usuarios_criados[u["email"]] = usr
    return usuarios_criados


def _seed_cidades(db: Session) -> dict[str, Cidade]:
    # Cidades do Ceará (foco acadêmico Unicatólica)
    cidades_data = [
        ("Quixadá", "CE"),
        ("Fortaleza", "CE"),
        ("Jericoacoara", "CE"),
        ("Guaramiranga", "CE"),
        ("Canoa Quebrada", "CE"),
    ]

    cidades_criadas = {}
    for nome, estado in cidades_data:
        cid = db.query(Cidade).filter(Cidade.nome == nome, Cidade.estado == estado).first()
        if not cid:
            cid = _salvar(db, Cidade(nome=nome, estado=estado))
            logger.info("Cidade criada: %s/%s", nome, estado)
        cidades_criadas[nome] = cid
    return cidades_criadas


def _seed_comodidades(db: Session) -> list[Comodidade]:
    comodidades_nomes = [
        "Wi-Fi de Alta Velocidade",
        "Piscina com Borda Infinita",
        "Café da Manhã Incluso",
        "Estacionamento Gratuito",
        "Spa & Massagem",
        "Vista Panorâmica para o Mar",
        "Ar-Condicionado Split",
        "Restaurante Internacional",
    ]
    comodidades_objs = []
    for nome_comod in comodidades_nomes:
        comod = db.query(Comodidade).filter(Comodidade.nome == nome_comod).first()
        if not comod:
            comod = _salvar(db, Comodidade(nome=nome_comod, icone="check-circle"))
        comodidades_objs.append(comod)
    return comodidades_objs


def _seed_servicos(db: Session) -> None:
    servicos_dados = [
        {
            "nome": "Café da Manhã Colonial",
            "preco": 45.0,
            "descricao": "Buffet completo com frutas regionais e tapiocas feitas na hora.",
        },
        {
            "nome": "Transfer Aeroporto / Hotel",
            "preco": 120.0,
            "descricao": "Transporte executivo com ar-condicionado direto para o hotel.",
        },
        {
            "nome": "Massagem Relaxante no Spa (50min)",
            "preco": 180.0,
            "descricao": "Sessão individual com óleos essenciais e aromaterapia.",
        },
    ]
    for s_data in servicos_dados:
        serv = db.query(ServicoAdicional).filter(ServicoAdicional.nome == s_data["nome"]).first()
        if not serv:
            serv = _salvar(
                db,
                ServicoAdicional(
                    nome=s_data["nome"],
                    preco=s_data["preco"],
                    descricao=s_data["descricao"],
                ),
            )
            logger.info(
                "Serviço adicional criado: %s (R$ %s)", serv.nome, serv.preco
            )


def _seed_tarifa_alta_temporada(db: Session) -> None:
    # Tarifa de Temporada (Precificação Dinâmica)
    nome = "Alta Temporada Verão"
    if db.query(TarifaTemporada).filter(TarifaTemporada.nome == nome).first():
        return
    _salvar(
        db,
        TarifaTemporada(
            nome=nome,
            data_inicio=date(2027, 1, 1),
            data_fim=date(2027, 2, 28),
            multiplicador=1.25,
            hotel_id=None,
        ),
    )
    logger.info("Tarifa de temporada criada: %s (+25%%)", nome)


def _obter_ou_criar_hotel(
    db: Session, h_data: dict, cidade: Cidade, comodidades: list[Comodidade]
) -> Hotel:
    hotel = db.query(Hotel).filter(Hotel.nome == h_data["nome"]).first()
    if hotel:
        return hotel
    hotel = Hotel(
        nome=h_data["nome"],
        descricao=h_data["descricao"],
        cidade_id=cidade.id,
        estrelas=h_data["estrelas"],
        imagem_url=h_data["capa"],
    )
    hotel.comodidades = comodidades[:5]
    _salvar(db, hotel)
    logger.info("Hotel criado: %s em %s", hotel.nome, cidade.nome)
    return hotel


def _obter_ou_criar_quarto(db: Session, hotel: Hotel, q_data: dict) -> Quarto:
    quarto = (
        db.query(Quarto)
        .filter(Quarto.hotel_id == hotel.id, Quarto.tipo == q_data["tipo"])
        .first()
    )
    if quarto:
        return quarto
    quarto = _salvar(
        db,
        Quarto(
            hotel_id=hotel.id,
            tipo=q_data["tipo"],
            capacidade_adultos=q_data["adultos"],
            capacidade_criancas=q_data["criancas"],
            preco_diaria=q_data["preco"],
        ),
    )
    logger.info("Quarto criado: %s (R$ %s/dia)", quarto.tipo, quarto.preco_diaria)
    return quarto


def _seed_hoteis_e_quartos(
    db: Session, cidades: dict[str, Cidade], comodidades: list[Comodidade]
) -> list[Quarto]:
    # Hotéis com Imagens Realistas
    hoteis_dados = [
        {
            "nome": "Monólitos Resort & Spa",
            "cidade": "Quixadá",
            "estrelas": 5,
            "endereco": "Estrada dos Monólitos, Km 4 - Quixadá/CE",
            "descricao": "Resort integrado à paisagem mágica dos monólitos de Quixadá. Experiência de descanso, astronomia e alta gastronomia regional.",
            "capa": "https://images.unsplash.com/photo-1542314831-068cd1dbfeeb?auto=format&fit=crop&w=1200&q=80",
            "quartos": [
                {
                    "tipo": "SUITE_MASTER",
                    "desc": "Suíte Imperial com Vista para a Pedra da Galinha Choca",
                    "adultos": 2,
                    "criancas": 2,
                    "preco": 550.0,
                },
                {
                    "tipo": "LUXO",
                    "desc": "Apartamento Luxo com Varanda e Banheira de Hidromassagem",
                    "adultos": 2,
                    "criancas": 1,
                    "preco": 380.0,
                },
            ],
        },
        {
            "nome": "Gran Mareiro Iracema Hotel",
            "cidade": "Fortaleza",
            "estrelas": 5,
            "endereco": "Av. Beira Mar, 2500 - Meireles, Fortaleza/CE",
            "descricao": "Hotel de luxo em frente à orla de Fortaleza, com piscina de borda infinita, restaurante de frutos do mar e acesso direto à praia.",
            "capa": "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=1200&q=80",
            "quartos": [
                {
                    "tipo": "SUITE_PRESIDENCIAL",
                    "desc": "Suíte Frente Mar com Jacuzzi Panorâmica",
                    "adultos": 2,
                    "criancas": 2,
                    "preco": 850.0,
                },
                {
                    "tipo": "STANDARD",
                    "desc": "Quarto Standard Executivo com Cama King",
                    "adultos": 2,
                    "criancas": 0,
                    "preco": 320.0,
                },
            ],
        },
        {
            "nome": "Pousada Vila das Dunas Jeri",
            "cidade": "Jericoacoara",
            "estrelas": 4,
            "endereco": "Rua do Forró, s/n - Jericoacoara/CE",
            "descricao": "Charme rústico pé na areia com pôr do sol inesquecível na Duna, café da manhã tropical e passeios de buggy.",
            "capa": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=1200&q=80",
            "quartos": [
                {
                    "tipo": "BUNGALOW_DELUXE",
                    "desc": "Bangalô Tropical com Rede na Varanda",
                    "adultos": 2,
                    "criancas": 1,
                    "preco": 490.0,
                },
            ],
        },
        {
            "nome": "Hotel Serra da Neblina",
            "cidade": "Guaramiranga",
            "estrelas": 4,
            "endereco": "Sítio Floresta, Guaramiranga/CE",
            "descricao": "Clima ameno da serra cearense, fondue à noite, lareira ecológica e trilhas pela mata atlântica nativa.",
            "capa": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1200&q=80",
            "quartos": [
                {
                    "tipo": "CHALE_ROMANTICO",
                    "desc": "Chalé Suíço com Lareira e Vista para a Serra",
                    "adultos": 2,
                    "criancas": 0,
                    "preco": 420.0,
                },
            ],
        },
    ]

    quartos_criados = []
    for h_data in hoteis_dados:
        hotel = _obter_ou_criar_hotel(db, h_data, cidades[h_data["cidade"]], comodidades)
        for q_data in h_data["quartos"]:
            quartos_criados.append(_obter_ou_criar_quarto(db, hotel, q_data))
    return quartos_criados


def _seed_reserva_demo(db: Session, cliente: Usuario, quarto: Quarto) -> None:
    # Reserva fictícia demonstrativa (uma só por cliente)
    if db.query(Reserva).filter(Reserva.usuario_id == cliente.id).first():
        return
    reserva_demo = _salvar(
        db,
        Reserva(
            usuario_id=cliente.id,
            quarto_id=quarto.id,
            checkin=date.today() + timedelta(days=15),
            checkout=date.today() + timedelta(days=18),
            num_adultos=2,
            status="CONFIRMADA",
            valor_total=float(quarto.preco_diaria) * 3,
            tipo_tarifa="REEMBOLSAVEL",
        ),
    )
    logger.info(
        "Reserva demonstrativa criada para %s (ID: %s)", cliente.nome, reserva_demo.id
    )


def seed_demo_data(db: Session):
    logger.info("Iniciando carga de dados realista para a banca avaliadora...")

    usuarios = _seed_usuarios(db)
    cidades = _seed_cidades(db)
    comodidades = _seed_comodidades(db)
    _seed_servicos(db)
    _seed_tarifa_alta_temporada(db)
    quartos = _seed_hoteis_e_quartos(db, cidades, comodidades)
    if quartos:
        _seed_reserva_demo(db, usuarios["paula@hotel.com"], quartos[0])

    logger.info("✅ Carga de dados realista finalizada com 100% de sucesso!")


def main():
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
