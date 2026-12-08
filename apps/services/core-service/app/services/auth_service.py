"""Servico de autenticacao — regras de negocio para registro e login.

Implementa:
- register_user: Cadastro de novo usuario com validacao de email unico
- authenticate_user: Validacao de credenciais e retorno do modelo
"""

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import get_password_hash, verify_password
from app.models.usuario import Usuario
from app.schemas.auth import UserCreate


def _buscar_por_email(db: Session, email: str) -> Usuario | None:
    """Busca o usuario pelo email sem diferenciar maiusculas de minusculas.

    A comparacao usa lower() dos dois lados para tambem encontrar contas
    gravadas com maiusculas antes de o registro normalizar o email.
    """
    return db.query(Usuario).filter(func.lower(Usuario.email) == email.lower()).first()


def register_user(db: Session, user_in: UserCreate) -> Usuario:
    """Cadastra um novo usuario no sistema.

    Verifica se o email ja existe (ignorando maiusculas) e retorna HTTP 409
    em caso positivo. O email e gravado em minusculas e a senha como hash
    bcrypt.
    """
    email = user_in.email.lower()
    if _buscar_por_email(db, email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email ja cadastrado no sistema",
        )

    usuario = Usuario(
        nome=user_in.nome,
        email=email,
        senha_hash=get_password_hash(user_in.senha),
        is_admin=False,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


def authenticate_user(db: Session, email: str, password: str) -> Usuario | None:
    """Valida credenciais de login.

    Busca o usuario pelo email (ignorando maiusculas) e verifica a senha
    com bcrypt.
    Retorna o modelo Usuario se valido, None caso contrario.
    """
    usuario = _buscar_por_email(db, email)
    if not usuario:
        return None
    if not verify_password(password, usuario.senha_hash):
        return None
    return usuario
