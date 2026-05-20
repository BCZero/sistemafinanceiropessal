"""
Router: Contas Financeiras (/api/v1/accounts)

Endpoints disponíveis:
  POST   /accounts              - Criar nova conta
  GET    /accounts              - Listar contas (com filtro por user_id)
  GET    /accounts/{id}         - Buscar conta por ID
  DELETE /accounts/{id}         - Desativar conta
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Account, User, TipoConta
from app.schemas.schemas import AccountCreate, AccountResponse, MensagemResponse

router = APIRouter(
    prefix="/accounts",
    tags=["🏦 Contas"],
)


@router.post(
    "/",
    response_model=AccountResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar nova conta financeira",
)
def criar_conta(conta: AccountCreate, db: Session = Depends(get_db)):
    """
    Cria uma nova conta financeira para um usuário.
    
    Para cartão de crédito, recomenda-se preencher:
    - limite_credito
    - dia_fechamento  
    - dia_vencimento
    """
    # Verifica se o usuário existe
    usuario = db.query(User).filter(User.id == conta.user_id, User.ativo == True).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuário com ID {conta.user_id} não encontrado ou inativo."
        )

    # Valida campos específicos de cartão de crédito
    if conta.tipo != TipoConta.CARTAO_CREDITO:
        if conta.limite_credito or conta.dia_fechamento or conta.dia_vencimento:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Limite de crédito, dia de fechamento e vencimento são exclusivos para contas do tipo 'cartao_credito'."
            )

    nova_conta = Account(**conta.model_dump())
    db.add(nova_conta)
    db.commit()
    db.refresh(nova_conta)
    return nova_conta


@router.get(
    "/",
    response_model=List[AccountResponse],
    summary="Listar contas financeiras",
)
def listar_contas(
    user_id: Optional[int] = Query(None, description="Filtrar por ID do usuário"),
    tipo: Optional[TipoConta] = Query(None, description="Filtrar por tipo de conta"),
    db: Session = Depends(get_db)
):
    """Lista contas com filtros opcionais por usuário e tipo."""
    query = db.query(Account).filter(Account.ativo == True)

    if user_id:
        query = query.filter(Account.user_id == user_id)
    if tipo:
        query = query.filter(Account.tipo == tipo)

    return query.all()


@router.get(
    "/{account_id}",
    response_model=AccountResponse,
    summary="Buscar conta por ID",
)
def buscar_conta(account_id: int, db: Session = Depends(get_db)):
    """Retorna uma conta específica pelo ID."""
    conta = db.query(Account).filter(Account.id == account_id).first()
    if not conta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conta com ID {account_id} não encontrada."
        )
    return conta


@router.delete(
    "/{account_id}",
    response_model=MensagemResponse,
    summary="Desativar conta",
)
def desativar_conta(account_id: int, db: Session = Depends(get_db)):
    """Desativa uma conta (soft delete)."""
    conta = db.query(Account).filter(Account.id == account_id).first()
    if not conta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Conta com ID {account_id} não encontrada."
        )
    conta.ativo = False
    db.commit()
    return {"mensagem": f"Conta '{conta.nome_conta}' desativada com sucesso.", "sucesso": True}
