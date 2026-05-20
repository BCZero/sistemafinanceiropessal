"""
Router: Transações Financeiras (/api/v1/transactions)

Este é o router mais importante do sistema. Gerencia todos os lançamentos.

Endpoints disponíveis:
  POST   /transactions           - Criar nova transação (com geração automática de parcelas)
  GET    /transactions           - Listar transações com filtros
  GET    /transactions/{id}      - Buscar transação com parcelas
  DELETE /transactions/{id}      - Cancelar transação
"""

from datetime import date
from dateutil.relativedelta import relativedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Account, Transaction, Installment, TipoTransacao, StatusPagamento
from app.schemas.schemas import TransactionCreate, TransactionResponse, MensagemResponse

router = APIRouter(
    prefix="/transactions",
    tags=["💸 Transações"],
)


def _gerar_parcelas(transaction: Transaction, data_primeira_parcela: date) -> List[Installment]:
    """
    Gera automaticamente os registros de parcelas para uma compra parcelada.
    
    Args:
        transaction: O objeto Transaction recém-criado.
        data_primeira_parcela: Data de vencimento da 1ª parcela.
    
    Returns:
        Lista de objetos Installment prontos para ser inseridos no banco.
    
    Exemplo:
        Compra de R$ 900 em 3x com primeira parcela em 10/02/2024:
        - Parcela 1: R$ 300 — vencimento 10/02/2024
        - Parcela 2: R$ 300 — vencimento 10/03/2024
        - Parcela 3: R$ 300 — vencimento 10/04/2024
    """
    valor_por_parcela = round(transaction.valor / transaction.total_parcelas, 2)
    parcelas = []

    for i in range(transaction.total_parcelas):
        # Adiciona i meses à data da primeira parcela
        data_vencimento = data_primeira_parcela + relativedelta(months=i)

        parcela = Installment(
            transaction_id=transaction.id,
            numero_parcela=i + 1,
            valor_parcela=valor_por_parcela,
            data_vencimento=data_vencimento,
            status_pagamento=StatusPagamento.PENDENTE,
        )
        parcelas.append(parcela)

    return parcelas


@router.post(
    "/",
    response_model=TransactionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nova transação",
    description="""
    Registra uma nova transação financeira. 
    
    **Para compras à vista (PIX, Débito):** informe total_parcelas=1.
    
    **Para compras no cartão parcelado:** 
    - tipo_transacao = "credito"
    - total_parcelas = número de parcelas (ex: 3)
    - data_primeira_parcela = data de vencimento da 1ª fatura
    
    As parcelas são geradas automaticamente.
    """,
)
def criar_transacao(transacao: TransactionCreate, db: Session = Depends(get_db)):
    """
    Cria uma transação e, se for crédito parcelado, gera as parcelas automaticamente.
    """
    # 1. Valida que a conta existe e pertence ao usuário
    conta = db.query(Account).filter(
        Account.id == transacao.account_id,
        Account.user_id == transacao.user_id,
        Account.ativo == True
    ).first()

    if not conta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conta ID {transacao.account_id} não encontrada ou não pertence ao usuário {transacao.user_id}."
        )

    # 2. Valida regras de negócio para compras parceladas
    if transacao.tipo_transacao == TipoTransacao.CREDITO and transacao.total_parcelas > 1:
        if not transacao.data_primeira_parcela:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Para compras parceladas no crédito, 'data_primeira_parcela' é obrigatório."
            )

    # 3. Cria o objeto Transaction
    dados_transacao = transacao.model_dump()
    nova_transacao = Transaction(**dados_transacao)
    db.add(nova_transacao)
    db.flush()  # flush para obter o ID sem fechar a transação de banco

    # 4. Gera parcelas automaticamente para compras no crédito
    if (
        nova_transacao.tipo_transacao == TipoTransacao.CREDITO
        and nova_transacao.total_parcelas >= 1
        and nova_transacao.data_primeira_parcela
    ):
        parcelas = _gerar_parcelas(nova_transacao, nova_transacao.data_primeira_parcela)
        db.add_all(parcelas)

    db.commit()
    db.refresh(nova_transacao)
    return nova_transacao


@router.get(
    "/",
    response_model=List[TransactionResponse],
    summary="Listar transações",
    description="Lista transações com filtros opcionais por usuário, conta, tipo e período.",
)
def listar_transacoes(
    user_id: Optional[int] = Query(None, description="Filtrar por usuário"),
    account_id: Optional[int] = Query(None, description="Filtrar por conta"),
    tipo: Optional[TipoTransacao] = Query(None, description="Filtrar por tipo de transação"),
    categoria: Optional[str] = Query(None, description="Filtrar por categoria"),
    data_inicio: Optional[date] = Query(None, description="Data inicial do período (YYYY-MM-DD)"),
    data_fim: Optional[date] = Query(None, description="Data final do período (YYYY-MM-DD)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """Retorna lista de transações com múltiplos filtros opcionais."""
    query = db.query(Transaction)

    if user_id:
        query = query.filter(Transaction.user_id == user_id)
    if account_id:
        query = query.filter(Transaction.account_id == account_id)
    if tipo:
        query = query.filter(Transaction.tipo_transacao == tipo)
    if categoria:
        query = query.filter(Transaction.categoria.ilike(f"%{categoria}%"))
    if data_inicio:
        query = query.filter(Transaction.data >= data_inicio)
    if data_fim:
        query = query.filter(Transaction.data <= data_fim)

    return query.order_by(Transaction.data.desc()).offset(skip).limit(limit).all()


@router.get(
    "/{transaction_id}",
    response_model=TransactionResponse,
    summary="Buscar transação por ID",
    description="Retorna a transação com todas as suas parcelas.",
)
def buscar_transacao(transaction_id: int, db: Session = Depends(get_db)):
    """Retorna uma transação específica com suas parcelas."""
    transacao = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transacao:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transação com ID {transaction_id} não encontrada."
        )
    return transacao


@router.delete(
    "/{transaction_id}",
    response_model=MensagemResponse,
    summary="Excluir transação",
    description="Remove a transação e todas as suas parcelas associadas (cascade delete).",
)
def excluir_transacao(transaction_id: int, db: Session = Depends(get_db)):
    """Remove a transação e suas parcelas (cascade configurado no model)."""
    transacao = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transacao:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Transação com ID {transaction_id} não encontrada."
        )
    descricao = transacao.descricao
    db.delete(transacao)
    db.commit()
    return {"mensagem": f"Transação '{descricao}' removida com sucesso.", "sucesso": True}
