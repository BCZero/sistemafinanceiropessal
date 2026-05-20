"""
Models do banco de dados — Sistema de Gestão Financeira.

NOTA: Usando a sintaxe clássica de Column() do SQLAlchemy (sem Mapped[]).
Isso garante compatibilidade total com Python 3.14, pois a API Mapped[]
usa internamente Union.__getitem__ que mudou no Python 3.14.

Organização:
  - User: usuário do sistema
  - Account: conta financeira (corrente, cartão, etc.)
  - Transaction: lançamento financeiro
  - Installment: parcela de uma compra no cartão
"""

import enum
from sqlalchemy import (
    Column, Integer, String, Float, Date, DateTime,
    Boolean, ForeignKey, Enum as SAEnum, Text
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


# ─────────────────────────────────────────────────────────────────
# Enumerações — valores controlados para campos de tipo e status
# ─────────────────────────────────────────────────────────────────

class TipoConta(str, enum.Enum):
    """
    Tipos de conta suportados pelo sistema.
    Herda de str para serialização automática pelo Pydantic/FastAPI.
    """
    CORRENTE = "corrente"
    POUPANCA = "poupanca"
    CARTAO_CREDITO = "cartao_credito"
    INVESTIMENTO = "investimento"


class TipoTransacao(str, enum.Enum):
    """
    Tipos de transação financeira suportados.

    - PIX: transferência instantânea
    - DEBITO: pagamento via débito em conta
    - CREDITO: compra no cartão de crédito (gera parcelas)
    - DESPESA_FIXA: despesa recorrente com valor fixo (ex: aluguel)
    - DESPESA_VARIAVEL: despesa eventual ou com valor variável
    - RECEITA: entrada de dinheiro (ex: salário, freelance)
    """
    PIX = "pix"
    DEBITO = "debito"
    CREDITO = "credito"
    DESPESA_FIXA = "despesa_fixa"
    DESPESA_VARIAVEL = "despesa_variavel"
    RECEITA = "receita"


class StatusPagamento(str, enum.Enum):
    """Status de pagamento de uma parcela."""
    PENDENTE = "pendente"
    PAGO = "pago"
    ATRASADO = "atrasado"
    CANCELADO = "cancelado"


# ─────────────────────────────────────────────────────────────────
# Model: User (Usuário)
# ─────────────────────────────────────────────────────────────────

class User(Base):
    """
    Representa um usuário do sistema.

    Um usuário pode ter múltiplas contas e lançar diversas transações.
    Preparado para suporte familiar: cada membro da família é um User.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, comment="Identificador único do usuário")
    nome = Column(String(150), nullable=False, comment="Nome completo do usuário")
    email = Column(String(255), unique=True, index=True, nullable=False, comment="E-mail único para login")
    ativo = Column(Boolean, default=True, comment="Indica se o usuário está ativo no sistema")

    # Timestamps automáticos
    criado_em = Column(DateTime(timezone=True), server_default=func.now(), comment="Data e hora de criação")
    atualizado_em = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="Data e hora da última atualização")

    # ── Relacionamentos ──────────────────────────────────────────
    # Um usuário possui várias contas
    contas = relationship("Account", back_populates="usuario", cascade="all, delete-orphan")

    # Um usuário registra várias transações
    transacoes = relationship("Transaction", back_populates="usuario", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User id={self.id} nome='{self.nome}' email='{self.email}'>"


# ─────────────────────────────────────────────────────────────────
# Model: Account (Conta Financeira)
# ─────────────────────────────────────────────────────────────────

class Account(Base):
    """
    Representa uma conta financeira do usuário.

    Exemplos: Nubank (corrente), Porto Bank (cartão de crédito),
    Banco do Brasil (corrente), XP (investimento).

    Para cartões de crédito, 'dia_fechamento' e 'dia_vencimento'
    são importantes para calcular quando as faturas fecham/vencem.
    """
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    nome_conta = Column(String(100), nullable=False, comment="Nome identificador da conta (ex: Nubank, BB)")
    tipo = Column(
        SAEnum(TipoConta, name="tipo_conta_enum"),
        nullable=False,
        comment="Tipo da conta: corrente, poupanca, cartao_credito, investimento"
    )
    ativo = Column(Boolean, default=True, comment="Se a conta está ativa")

    # Campos específicos para cartão de crédito
    limite_credito = Column(Float, nullable=True, comment="Limite do cartão de crédito")
    dia_fechamento = Column(Integer, nullable=True, comment="Dia do mês em que a fatura fecha")
    dia_vencimento = Column(Integer, nullable=True, comment="Dia do mês em que a fatura vence")

    # Timestamps automáticos
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizado_em = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # ── Chave Estrangeira ────────────────────────────────────────
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
        comment="ID do usuário dono desta conta"
    )

    # ── Relacionamentos ──────────────────────────────────────────
    usuario = relationship("User", back_populates="contas")
    transacoes = relationship("Transaction", back_populates="conta", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Account id={self.id} nome='{self.nome_conta}' tipo='{self.tipo}'>"


# ─────────────────────────────────────────────────────────────────
# Model: Transaction (Transação Financeira)
# ─────────────────────────────────────────────────────────────────

class Transaction(Base):
    """
    Representa um lançamento financeiro no sistema.

    Este é o model central do sistema. Cada despesa ou receita é
    uma Transaction. Para compras no cartão de crédito, a transaction
    pai armazena o valor total e as parcelas ficam em Installment.

    Fluxo para compra parcelada:
      1. Cria uma Transaction com tipo=CREDITO e total_parcelas > 1
      2. O sistema gera automaticamente os registros em Installment,
         um para cada parcela, com suas respectivas datas de vencimento.
    """
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    descricao = Column(String(255), nullable=False, comment="Descrição do lançamento")
    valor = Column(Float, nullable=False, comment="Valor total da transação em reais")
    data = Column(Date, nullable=False, index=True, comment="Data em que a transação ocorreu")

    tipo_transacao = Column(
        SAEnum(TipoTransacao, name="tipo_transacao_enum"),
        nullable=False,
        comment="Tipo: pix, debito, credito, despesa_fixa, despesa_variavel, receita"
    )

    categoria = Column(String(100), nullable=True, index=True, comment="Categoria do gasto")
    observacao = Column(Text, nullable=True, comment="Observações adicionais")

    # ── Campos para compras parceladas no cartão ─────────────────
    total_parcelas = Column(Integer, default=1, comment="Total de parcelas. 1 = à vista")
    data_primeira_parcela = Column(Date, nullable=True, comment="Data de vencimento da 1ª parcela")

    # ── Campos para despesas fixas recorrentes ───────────────────
    recorrente = Column(Boolean, default=False, comment="Se verdadeiro, despesa se repete mensalmente")

    # Timestamps automáticos
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizado_em = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # ── Chaves Estrangeiras ──────────────────────────────────────
    account_id = Column(
        Integer, ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False, index=True,
        comment="ID da conta/cartão usado nesta transação"
    )
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False, index=True,
        comment="ID do usuário que registrou a transação"
    )

    # ── Relacionamentos ──────────────────────────────────────────
    conta = relationship("Account", back_populates="transacoes")
    usuario = relationship("User", back_populates="transacoes")

    # Uma transação pode ter várias parcelas (compras no cartão)
    parcelas = relationship(
        "Installment",
        back_populates="transacao",
        cascade="all, delete-orphan",
        order_by="Installment.numero_parcela"
    )

    def __repr__(self):
        return f"<Transaction id={self.id} descricao='{self.descricao}' valor={self.valor}>"


# ─────────────────────────────────────────────────────────────────
# Model: Installment (Parcela de Compra no Cartão)
# ─────────────────────────────────────────────────────────────────

class Installment(Base):
    """
    Representa uma parcela individual de uma compra parcelada no cartão.

    Exemplo:
      - Compra de R$ 1.200,00 em 3x no cartão
      - Transaction: valor=1200.00, total_parcelas=3
      - Installment 1: numero_parcela=1, valor_parcela=400.00, data_vencimento=2024-02-10
      - Installment 2: numero_parcela=2, valor_parcela=400.00, data_vencimento=2024-03-10
      - Installment 3: numero_parcela=3, valor_parcela=400.00, data_vencimento=2024-04-10

    O campo 'status_pagamento' permite rastrear quais parcelas já foram pagas.
    """
    __tablename__ = "installments"

    id = Column(Integer, primary_key=True, index=True)
    numero_parcela = Column(Integer, nullable=False, comment="Número da parcela (1, 2, 3, ...)")
    valor_parcela = Column(Float, nullable=False, comment="Valor desta parcela em reais")
    data_vencimento = Column(Date, nullable=False, index=True, comment="Data de vencimento desta parcela na fatura")

    status_pagamento = Column(
        SAEnum(StatusPagamento, name="status_pagamento_enum"),
        default=StatusPagamento.PENDENTE,
        nullable=False,
        comment="Status: pendente, pago, atrasado, cancelado"
    )

    data_pagamento = Column(Date, nullable=True, comment="Data em que a parcela foi efetivamente paga")
    observacao = Column(Text, nullable=True, comment="Observações sobre esta parcela")

    # Timestamps automáticos
    criado_em = Column(DateTime(timezone=True), server_default=func.now())
    atualizado_em = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # ── Chave Estrangeira ────────────────────────────────────────
    transaction_id = Column(
        Integer, ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False, index=True,
        comment="ID da transação (compra) à qual esta parcela pertence"
    )

    # ── Relacionamentos ──────────────────────────────────────────
    transacao = relationship("Transaction", back_populates="parcelas")

    def __repr__(self):
        return (
            f"<Installment id={self.id} "
            f"parcela={self.numero_parcela} "
            f"valor={self.valor_parcela} "
            f"vencimento={self.data_vencimento} "
            f"status='{self.status_pagamento}'>"
        )
