"""
Configuração da conexão com o banco de dados.

Este módulo é responsável por:
- Criar o engine de conexão com o banco (SQLite ou PostgreSQL)
- Fornecer a SessionLocal para uso nas rotas via Dependency Injection
- Expor a Base declarativa para que os models possam herdar dela

Padrão utilizado: Session-per-request (uma sessão por requisição HTTP),
garantindo isolamento e evitando problemas de concorrência.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from typing import Generator
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings

# Carrega as configurações do arquivo .env
settings = get_settings()

# ─────────────────────────────────────────────────────────────────
# Criação do Engine
# ─────────────────────────────────────────────────────────────────

# Argumentos extras dependem do banco utilizado
connect_args = {}

if settings.database_url.startswith("sqlite"):
    # SQLite precisa deste argumento para funcionar com múltiplas threads
    # (necessário porque o FastAPI pode processar requisições em paralelo)
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    # Para SQLite em memória ou testes: use StaticPool
    # poolclass=StaticPool,  # descomente apenas para testes
    echo=settings.debug,  # Exibe as queries SQL no console quando DEBUG=true
)


# Habilita suporte a chaves estrangeiras no SQLite (desabilitado por padrão)
if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        """
        Ativa o PRAGMA foreign_keys no SQLite.
        Garante que restrições de FK sejam respeitadas (ON DELETE CASCADE, etc.)
        """
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# ─────────────────────────────────────────────────────────────────
# Fábrica de Sessões
# ─────────────────────────────────────────────────────────────────

SessionLocal = sessionmaker(
    autocommit=False,   # Nunca comita automaticamente — controle manual
    autoflush=False,    # Não envia queries pendentes automaticamente
    bind=engine,
)


# ─────────────────────────────────────────────────────────────────
# Base Declarativa para os Models
# ─────────────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    """
    Classe base da qual todos os models do projeto herdam.
    
    O SQLAlchemy usa esta classe para registrar os models
    e criar as tabelas correspondentes no banco de dados.
    """
    pass


# ─────────────────────────────────────────────────────────────────
# Dependency para injeção nas rotas FastAPI
# ─────────────────────────────────────────────────────────────────

def get_db() -> Generator[Session, None, None]:
    """
    Dependency do FastAPI que fornece uma sessão de banco de dados.
    
    Uso nas rotas:
        from app.database import get_db
        from sqlalchemy.orm import Session
        from fastapi import Depends

        @router.get("/")
        def minha_rota(db: Session = Depends(get_db)):
            ...
    
    O bloco 'finally' garante que a sessão seja sempre fechada
    ao fim da requisição, mesmo em caso de erro.
    
    Yields:
        Session: Sessão ativa do banco de dados.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
