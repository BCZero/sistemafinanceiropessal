"""
Ponto de entrada da aplicação — Sistema de Gestão Financeira.

Este arquivo:
  1. Cria a instância do FastAPI com metadados (título, descrição, versão)
  2. Registra todos os routers (users, accounts, transactions, installments)
  3. Cria as tabelas no banco de dados na inicialização (se não existirem)
  4. Define os endpoints de saúde da aplicação (health check)
  5. Configura CORS para permitir requisições do front-end

Como rodar:
  uvicorn app.main:app --reload
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.database import engine, Base

# Importa todos os models para que o SQLAlchemy os registre antes de criar as tabelas
# IMPORTANTE: não remova estes imports mesmo que pareçam não utilizados diretamente
from app.models import models  # noqa: F401

# Importa os routers
from app.routers import users, accounts, transactions, installments, dashboard

# Carrega configurações
settings = get_settings()


# ─────────────────────────────────────────────────────────────────
# Lifespan: executa código no início e fim da aplicação
# ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gerencia o ciclo de vida da aplicação.
    
    Código ANTES do yield: executa na inicialização (startup)
    Código APÓS o yield: executa no encerramento (shutdown)
    """
    # ── Startup ──────────────────────────────────────────────────
    print("[START] Iniciando aplicacao...")
    print(f"   App: {settings.app_name} v{settings.app_version}")
    print(f"   Banco de dados: {settings.database_url}")
    print(f"   Modo debug: {settings.debug}")

    # Cria todas as tabelas no banco de dados (se não existirem)
    # Em producao, substitua por Alembic para migracoes controladas
    Base.metadata.create_all(bind=engine)
    print("[OK] Tabelas verificadas/criadas no banco de dados.")

    yield  # A aplicação roda aqui

    # ── Shutdown ──────────────────────────────────────────────────
    print("[STOP] Encerrando aplicacao...")


# ─────────────────────────────────────────────────────────────────
# Instância do FastAPI
# ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.app_name,
    description="""
## Sistema de Gestão Financeira Pessoal e Familiar

API para controle de gastos pessoais e familiares, substituindo planilhas complexas.

### Funcionalidades
- 👤 **Usuários**: Cadastro de membros da família
- 🏦 **Contas**: Gerenciamento de contas correntes e cartões de crédito
- 💸 **Transações**: Lançamentos via PIX, débito, crédito e despesas fixas/variáveis
- 📅 **Parcelas**: Controle automático de parcelas de compras no cartão

### Tipos de Transação
| Tipo | Descrição |
|------|-----------|
| `pix` | Pagamento via PIX |
| `debito` | Débito em conta corrente |
| `credito` | Compra no cartão (com parcelamento automático) |
| `despesa_fixa` | Despesa recorrente fixa (ex: aluguel, streaming) |
| `despesa_variavel` | Despesa eventual ou variável |
| `receita` | Entrada de dinheiro (salário, freelance) |
    """,
    version=settings.app_version,
    docs_url="/docs",          # Swagger UI
    redoc_url="/redoc",        # ReDoc (alternativo)
    lifespan=lifespan,
)


# ─────────────────────────────────────────────────────────────────
# Middlewares
# ─────────────────────────────────────────────────────────────────

# CORS: permite que o front-end (rodando em outra porta) acesse a API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # Em produção, substitua por domínios específicos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────────────────────────
# Registro dos Routers (prefixo /api/v1)
# ─────────────────────────────────────────────────────────────────

API_PREFIX = "/api/v1"

app.include_router(users.router, prefix=API_PREFIX)
app.include_router(accounts.router, prefix=API_PREFIX)
app.include_router(transactions.router, prefix=API_PREFIX)
app.include_router(installments.router, prefix=API_PREFIX)
app.include_router(dashboard.router, prefix=API_PREFIX)


# ─────────────────────────────────────────────────────────────────
# Endpoints Raiz
# ─────────────────────────────────────────────────────────────────

@app.get("/", tags=["🏠 Raiz"], summary="Bem-vindo")
def raiz():
    """Endpoint raiz — confirma que a API está online."""
    return {
        "mensagem": f"Bem-vindo ao {settings.app_name}!",
        "versao": settings.app_version,
        "documentacao": "/docs",
        "status": "online",
    }


@app.get("/health", tags=["🏠 Raiz"], summary="Health Check")
def health_check():
    """
    Verifica se a aplicação está saudável.
    Útil para monitoramento e deploy em containers (Docker, Kubernetes).
    """
    return {
        "status": "healthy",
        "app": settings.app_name,
        "versao": settings.app_version,
    }
