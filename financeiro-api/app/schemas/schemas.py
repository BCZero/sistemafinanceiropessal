"""
Schemas Pydantic v2 — Validação e Serialização de Dados.

Os schemas definem o "contrato" da API: quais campos são aceitos
nas requisições (Request) e quais são retornados nas respostas (Response).

Separamos em 3 variações por entidade:
  - Base: campos comuns
  - Create: campos para criação (POST)
  - Response: campos retornados pela API (inclui id e timestamps)
"""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.models import TipoConta, TipoTransacao, StatusPagamento


# ─────────────────────────────────────────────────────────────────
# Schemas: User (Usuário)
# ─────────────────────────────────────────────────────────────────

class UserBase(BaseModel):
    """Campos base do usuário, compartilhados entre Create e Response."""
    nome: str = Field(..., min_length=2, max_length=150, examples=["Bruno Silva"])
    email: EmailStr = Field(..., examples=["bruno@email.com"])


class UserCreate(UserBase):
    """Schema para criação de um novo usuário (POST /users)."""
    pass


class UserResponse(UserBase):
    """Schema de resposta com todos os dados do usuário."""
    id: int
    ativo: bool
    criado_em: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────────────────────────
# Schemas: Account (Conta Financeira)
# ─────────────────────────────────────────────────────────────────

class AccountBase(BaseModel):
    """Campos base da conta financeira."""
    nome_conta: str = Field(..., min_length=2, max_length=100, examples=["Nubank"])
    tipo: TipoConta = Field(..., examples=[TipoConta.CORRENTE])
    limite_credito: Optional[float] = Field(None, ge=0, examples=[5000.00])
    dia_fechamento: Optional[int] = Field(None, ge=1, le=31, examples=[25])
    dia_vencimento: Optional[int] = Field(None, ge=1, le=31, examples=[5])


class AccountCreate(AccountBase):
    """Schema para criação de uma nova conta (POST /accounts)."""
    user_id: int = Field(..., examples=[1])


class AccountResponse(AccountBase):
    """Schema de resposta com todos os dados da conta."""
    id: int
    user_id: int
    ativo: bool
    criado_em: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────────────────────────
# Schemas: Installment (Parcela)
# ─────────────────────────────────────────────────────────────────

class InstallmentBase(BaseModel):
    """Campos base de uma parcela."""
    numero_parcela: int = Field(..., ge=1, examples=[1])
    valor_parcela: float = Field(..., gt=0, examples=[400.00])
    data_vencimento: date = Field(..., examples=["2024-03-10"])
    status_pagamento: StatusPagamento = Field(default=StatusPagamento.PENDENTE)
    data_pagamento: Optional[date] = Field(None, examples=["2024-03-08"])
    observacao: Optional[str] = Field(None, max_length=500)


class InstallmentCreate(InstallmentBase):
    """Schema para criação manual de parcela."""
    transaction_id: int


class InstallmentUpdate(BaseModel):
    """Schema para atualização de status de uma parcela (PATCH /installments/{id})."""
    status_pagamento: StatusPagamento
    data_pagamento: Optional[date] = None
    observacao: Optional[str] = None


class InstallmentResponse(InstallmentBase):
    """Schema de resposta de uma parcela."""
    id: int
    transaction_id: int
    criado_em: datetime

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────────────────────────
# Schemas: Transaction (Transação Financeira)
# ─────────────────────────────────────────────────────────────────

class TransactionBase(BaseModel):
    """Campos base de uma transação financeira."""
    descricao: str = Field(..., min_length=2, max_length=255, examples=["Supermercado Pão de Açúcar"])
    valor: float = Field(..., gt=0, examples=[250.75])
    data: date = Field(..., examples=["2024-01-15"])
    tipo_transacao: TipoTransacao = Field(..., examples=[TipoTransacao.PIX])
    categoria: Optional[str] = Field(None, max_length=100, examples=["Supermercado"])
    observacao: Optional[str] = Field(None, max_length=1000)
    total_parcelas: int = Field(default=1, ge=1, le=120, examples=[3])
    data_primeira_parcela: Optional[date] = Field(None, examples=["2024-02-10"])
    recorrente: bool = Field(default=False)


class TransactionCreate(TransactionBase):
    """
    Schema para criação de uma nova transação (POST /transactions).

    Para compras parceladas no cartão:
      - tipo_transacao = "credito"
      - total_parcelas = número de parcelas (ex: 3)
      - data_primeira_parcela = data de vencimento da 1ª fatura

    As parcelas são geradas automaticamente.
    """
    account_id: int = Field(..., examples=[1])
    user_id: int = Field(..., examples=[1])


class TransactionResponse(TransactionBase):
    """Schema de resposta de uma transação, incluindo suas parcelas."""
    id: int
    account_id: int
    user_id: int
    criado_em: datetime
    parcelas: List[InstallmentResponse] = []

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────────────────────────
# Schemas Genéricos de Resposta
# ─────────────────────────────────────────────────────────────────

class MensagemResponse(BaseModel):
    """Schema genérico para respostas de mensagem simples."""
    mensagem: str
    sucesso: bool = True
