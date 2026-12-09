"""Trava de configuracao: o docker-compose.yml nao pode ter usuario/senha fixos.

As credenciais da stack vem do .env (modelo em .env.exemplo). Estes testes leem
os dois arquivos como texto, sem subir container nenhum.
"""

import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[4]
COMPOSE = RAIZ / "docker-compose.yml"
ENV_EXEMPLO = RAIZ / ".env.exemplo"

# Dentro da imagem Docker so existe a pasta do core-service; ai nao ha o que conferir.
pytestmark = pytest.mark.skipif(
    not COMPOSE.exists(), reason="docker-compose.yml fora do alcance (imagem Docker)"
)

LINHA_ENV = re.compile(r"^\s*-\s*([A-Z_]+)=(.*)$")
CHAVE_SENSIVEL = re.compile(r"USER|PASS|SECRET|_URL$")
REFERENCIA = re.compile(r"(?<!\$)\$\{([A-Z_]+)([^}]*)\}")


def _variaveis_do_compose() -> list[tuple[str, str]]:
    pares = []
    for linha in COMPOSE.read_text(encoding="utf-8").splitlines():
        achado = LINHA_ENV.match(linha)
        if achado:
            pares.append((achado.group(1), achado.group(2).strip()))
    return pares


def _chaves_do_env_exemplo() -> set[str]:
    chaves = set()
    for linha in ENV_EXEMPLO.read_text(encoding="utf-8").splitlines():
        if linha.strip() and not linha.lstrip().startswith("#") and "=" in linha:
            chaves.add(linha.split("=", 1)[0].strip())
    return chaves


def test_compose_declara_credenciais():
    """Garante que o parser enxerga as linhas; sem isso os outros testes passariam vazios."""
    sensiveis = [c for c, _ in _variaveis_do_compose() if CHAVE_SENSIVEL.search(c)]
    assert len(sensiveis) >= 10


def test_credenciais_do_compose_vem_de_variavel_sem_valor_padrao():
    for chave, valor in _variaveis_do_compose():
        if not CHAVE_SENSIVEL.search(chave):
            continue
        referencias = REFERENCIA.findall(valor)
        assert referencias, f"{chave} tem valor fixo no docker-compose.yml: {valor}"
        for nome, sufixo in referencias:
            assert not sufixo.startswith(":-"), (
                f"{chave} usa ${{{nome}}} com valor padrao embutido; a credencial "
                "voltaria a ficar escrita no arquivo"
            )


def test_urls_do_compose_nao_trazem_usuario_e_senha_literais():
    for chave, valor in _variaveis_do_compose():
        if chave.endswith("_URL"):
            sem_referencias = REFERENCIA.sub("", valor)
            assert not re.search(r"//[^:@/]+:[^@/]+@", sem_referencias), (
                f"{chave} traz usuario:senha literal: {valor}"
            )


def test_toda_variavel_exigida_pelo_compose_esta_no_env_exemplo():
    texto = COMPOSE.read_text(encoding="utf-8")
    exigidas = {nome for nome, sufixo in REFERENCIA.findall(texto) if sufixo.startswith(":?")}
    faltando = exigidas - _chaves_do_env_exemplo()
    assert not faltando, f"faltam no .env.exemplo: {sorted(faltando)}"
