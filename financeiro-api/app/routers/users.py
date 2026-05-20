"""
Router: Usuários (/api/v1/users)

Endpoints disponíveis:
  POST   /users          - Criar novo usuário
  GET    /users          - Listar todos os usuários
  GET    /users/{id}     - Buscar usuário por ID
  DELETE /users/{id}     - Desativar usuário (soft delete)
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import User
from app.schemas.schemas import UserCreate, UserResponse, MensagemResponse

# Prefixo e tag para organizar o Swagger UI
router = APIRouter(
    prefix="/users",
    tags=["👤 Usuários"],
)


@router.post(
    "/",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Criar novo usuário",
    description="Cria um novo usuário no sistema. O e-mail deve ser único.",
)
def criar_usuario(usuario: UserCreate, db: Session = Depends(get_db)):
    """Cria um novo usuário, verificando duplicidade de e-mail."""
    # Verifica se já existe usuário com este e-mail
    existente = db.query(User).filter(User.email == usuario.email).first()
    if existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Já existe um usuário cadastrado com o e-mail '{usuario.email}'."
        )

    novo_usuario = User(**usuario.model_dump())
    db.add(novo_usuario)
    db.commit()
    db.refresh(novo_usuario)
    return novo_usuario


@router.get(
    "/",
    response_model=List[UserResponse],
    summary="Listar usuários",
    description="Retorna todos os usuários ativos do sistema.",
)
def listar_usuarios(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Lista usuários com suporte a paginação simples (skip/limit)."""
    usuarios = db.query(User).filter(User.ativo == True).offset(skip).limit(limit).all()
    return usuarios


@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Buscar usuário por ID",
)
def buscar_usuario(user_id: int, db: Session = Depends(get_db)):
    """Retorna um usuário específico pelo ID."""
    usuario = db.query(User).filter(User.id == user_id).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuário com ID {user_id} não encontrado."
        )
    return usuario


@router.delete(
    "/{user_id}",
    response_model=MensagemResponse,
    summary="Desativar usuário",
    description="Realiza um soft delete: o usuário é marcado como inativo, mas não é removido do banco.",
)
def desativar_usuario(user_id: int, db: Session = Depends(get_db)):
    """Desativa um usuário (soft delete) — não apaga os dados históricos."""
    usuario = db.query(User).filter(User.id == user_id).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuário com ID {user_id} não encontrado."
        )
    usuario.ativo = False
    db.commit()
    return {"mensagem": f"Usuário '{usuario.nome}' desativado com sucesso.", "sucesso": True}
