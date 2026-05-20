from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from typing import List, Optional
from datetime import date, datetime
import calendar

from app.database import get_db
from app.models.models import Transaction, Installment, Account, TipoTransacao, TipoConta, StatusPagamento

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

def get_month_range(year: int, month: int):
    """Retorna o primeiro e o último dia do mês especificado."""
    start_date = date(year, month, 1)
    _, last_day = calendar.monthrange(year, month)
    end_date = date(year, month, last_day)
    return start_date, end_date

@router.get("/summary")
def get_dashboard_summary(
    year: int = Query(default_factory=lambda: datetime.now().year),
    month: int = Query(default_factory=lambda: datetime.now().month),
    db: Session = Depends(get_db)
):
    start_date, end_date = get_month_range(year, month)

    # 1. Obter Receitas e Despesas (à vista/pix) no mês
    # Tipos que afetam o saldo imediatamente
    transacoes = db.query(Transaction).filter(
        Transaction.data >= start_date,
        Transaction.data <= end_date
    ).all()

    total_income = sum(t.valor for t in transacoes if t.tipo_transacao == TipoTransacao.RECEITA)
    
    # Despesas: debito, pix, despesa_fixa, despesa_variavel (Crédito entra na fatura)
    tipos_despesa = [
        TipoTransacao.DEBITO, 
        TipoTransacao.PIX, 
        TipoTransacao.DESPESA_FIXA, 
        TipoTransacao.DESPESA_VARIAVEL
    ]
    total_expenses = sum(t.valor for t in transacoes if t.tipo_transacao in tipos_despesa)

    # 2. Obter total das faturas do mês (parcelas que vencem neste mês)
    parcelas = db.query(Installment).filter(
        Installment.data_vencimento >= start_date,
        Installment.data_vencimento <= end_date
    ).all()
    
    total_invoices = sum(p.valor_parcela for p in parcelas)

    # O Balance do usuário na visão geral pode ser Receita - Despesa À vista - Faturas
    # Aqui, dependendo da regra de negócio, você pode ajustar.
    balance = total_income - total_expenses - total_invoices

    # 3. Formatar as transações recentes para a UI
    recent_transactions = []
    
    # Adicionando transações à vista
    for t in sorted(transacoes, key=lambda x: x.data, reverse=True)[:5]:
        ttype = "income" if t.tipo_transacao == TipoTransacao.RECEITA else "expense"
        amount = t.valor if t.tipo_transacao == TipoTransacao.RECEITA else -t.valor
        recent_transactions.append({
            "id": f"t_{t.id}",
            "description": t.descricao,
            "category": t.categoria or "Outros",
            "amount": amount,
            "date": t.data.isoformat(),
            "type": ttype
        })
        
    # Podemos também adicionar o pagamento da fatura como uma transação, mas por enquanto vamos manter simples

    return {
        "totalIncome": total_income,
        "totalExpenses": total_expenses,
        "balance": balance,
        "totalInvoices": total_invoices,
        "recentTransactions": recent_transactions[:10] # Top 10
    }

@router.get("/invoices")
def get_dashboard_invoices(
    year: int = Query(default_factory=lambda: datetime.now().year),
    month: int = Query(default_factory=lambda: datetime.now().month),
    db: Session = Depends(get_db)
):
    start_date, end_date = get_month_range(year, month)

    # Buscar todas as parcelas que vencem neste mês, junto com a transação e a conta
    parcelas = db.query(Installment).join(Transaction).join(Account).filter(
        Installment.data_vencimento >= start_date,
        Installment.data_vencimento <= end_date,
        Account.tipo == TipoConta.CARTAO_CREDITO
    ).all()

    # Agrupar por conta (Cartão)
    invoices_dict = {}
    
    colors = ['bg-purple-600', 'bg-blue-600', 'bg-sky-500', 'bg-yellow-500', 'bg-green-600', 'bg-orange-500']

    for p in parcelas:
        conta = p.transacao.conta
        if conta.id not in invoices_dict:
            # Pega uma cor determinística baseada no ID para não ficar mudando
            color = colors[conta.id % len(colors)]
            
            invoices_dict[conta.id] = {
                "id": str(conta.id),
                "cardName": conta.nome_conta,
                "cardColor": color,
                "owner": conta.usuario.nome,  # Assumindo que o relacionamento usuario tá carregado
                "total": 0,
                # Usa o dia de vencimento do cartão para aquele mês
                "dueDate": date(year, month, conta.dia_vencimento or 10).isoformat(),
                "status": "pending", # Pode ser calculado depois
                "items": []
            }
        
        # Adiciona a parcela nos itens
        invoices_dict[conta.id]["items"].append({
            "description": p.transacao.descricao,
            "installment": f"{p.numero_parcela}/{p.transacao.total_parcelas}",
            "amount": p.valor_parcela
        })
        
        invoices_dict[conta.id]["total"] += p.valor_parcela

    # Define o status geral da fatura (simplificado)
    # Se todas as parcelas estão pagas = paid
    # Se alguma tá atrasada = overdue
    for account_id, inv in invoices_dict.items():
        parcelas_conta = [p for p in parcelas if p.transacao.conta.id == account_id]
        if all(p.status_pagamento == StatusPagamento.PAGO for p in parcelas_conta):
            inv["status"] = "paid"
        elif any(p.status_pagamento == StatusPagamento.ATRASADO for p in parcelas_conta):
            inv["status"] = "overdue"
        elif any(p.data_vencimento < date.today() and p.status_pagamento == StatusPagamento.PENDENTE for p in parcelas_conta):
            inv["status"] = "overdue"

    return list(invoices_dict.values())
