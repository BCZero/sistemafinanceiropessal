"""
Router: Parcelas (/api/v1/installments)

Gerencia o ciclo de vida das parcelas de compras no cartão.

Endpoints disponíveis:
  GET    /installments               - Listar parcelas (com filtros)
  GET    /installments/{id}          - Buscar parcela por ID
  PATCH  /installments/{id}/pagar    - Marcar parcela como paga
"""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Installment, StatusPagamento
from app.schemas.schemas import InstallmentResponse, InstallmentUpdate, MensagemResponse

router = APIRouter(
    prefix="/installments",
    tags=["📅 Parcelas"],
)


@router.get(
    "/",
    response_model=List[InstallmentResponse],
    summary="Listar parcelas",
    description="Lista parcelas com filtros por status e período de vencimento.",
)
def listar_parcelas(
    transaction_id: Optional[int] = Query(None, description="Filtrar por transação"),
    status_pagamento: Optional[StatusPagamento] = Query(None, description="Filtrar por status"),
    data_inicio: Optional[date] = Query(None, description="Vencimento a partir de (YYYY-MM-DD)"),
    data_fim: Optional[date] = Query(None, description="Vencimento até (YYYY-MM-DD)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    """Retorna parcelas com filtros opcionais por status e período."""
    query = db.query(Installment)

    if transaction_id:
        query = query.filter(Installment.transaction_id == transaction_id)
    if status_pagamento:
        query = query.filter(Installment.status_pagamento == status_pagamento)
    if data_inicio:
        query = query.filter(Installment.data_vencimento >= data_inicio)
    if data_fim:
        query = query.filter(Installment.data_vencimento <= data_fim)

    return query.order_by(Installment.data_vencimento.asc()).offset(skip).limit(limit).all()


@router.get(
    "/{installment_id}",
    response_model=InstallmentResponse,
    summary="Buscar parcela por ID",
)
def buscar_parcela(installment_id: int, db: Session = Depends(get_db)):
    """Retorna uma parcela específica pelo ID."""
    parcela = db.query(Installment).filter(Installment.id == installment_id).first()
    if not parcela:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Parcela com ID {installment_id} não encontrada."
        )
    return parcela


@router.patch(
    "/{installment_id}/pagar",
    response_model=InstallmentResponse,
    summary="Registrar pagamento de parcela",
    description="Atualiza o status de uma parcela para 'pago' e registra a data de pagamento.",
)
def pagar_parcela(
    installment_id: int,
    dados: InstallmentUpdate,
    db: Session = Depends(get_db)
):
    """
    Registra o pagamento de uma parcela.
    
    Se data_pagamento não for fornecida, usa a data de hoje.
    """
    parcela = db.query(Installment).filter(Installment.id == installment_id).first()
    if not parcela:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Parcela com ID {installment_id} não encontrada."
        )

    if parcela.status_pagamento == StatusPagamento.PAGO:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esta parcela já foi marcada como paga."
        )

    parcela.status_pagamento = dados.status_pagamento
    parcela.data_pagamento = dados.data_pagamento or date.today()
    if dados.observacao:
        parcela.observacao = dados.observacao

    db.commit()
    db.refresh(parcela)
    return parcela
