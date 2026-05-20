import { useState, useEffect } from 'react';
import { CreditCard, ChevronDown, ChevronRight, Calendar, AlertCircle } from 'lucide-react';
import * as Collapsible from '@radix-ui/react-collapsible';
import { api } from '../../services/api';

interface InvoiceItem {
  description: string;
  installment: string;
  amount: number;
}

interface Invoice {
  id: string;
  cardName: string;
  cardColor: string;
  owner: string;
  total: number;
  dueDate: string;
  status: 'pending' | 'paid' | 'overdue';
  items: InvoiceItem[];
}

export default function Invoices() {
  const [expandedInvoice, setExpandedInvoice] = useState<string | null>(null);
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadInvoices() {
      try {
        const data = await api.get('/dashboard/invoices');
        setInvoices(data);
      } catch (error) {
        console.error("Failed to load invoices");
      } finally {
        setLoading(false);
      }
    }
    loadInvoices();
  }, []);

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL'
    }).format(value);
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('pt-BR', {
      day: '2-digit',
      month: 'short'
    }).format(date);
  };

  const getStatusConfig = (status: Invoice['status']) => {
    switch (status) {
      case 'paid':
        return {
          label: 'Pago',
          bg: 'bg-green-500/10 dark:bg-green-500/20',
          text: 'text-green-700 dark:text-green-400',
          border: 'border-green-500/20'
        };
      case 'overdue':
        return {
          label: 'Atrasado',
          bg: 'bg-red-500/10 dark:bg-red-500/20',
          text: 'text-red-700 dark:text-red-400',
          border: 'border-red-500/20'
        };
      default:
        return {
          label: 'Pendente',
          bg: 'bg-yellow-500/10 dark:bg-yellow-500/20',
          text: 'text-yellow-700 dark:text-yellow-400',
          border: 'border-yellow-500/20'
        };
    }
  };

  const totalInvoices = invoices.reduce((sum, inv) => sum + inv.total, 0);

  return (
    <div className="flex flex-col h-full bg-background overflow-y-auto pb-20">
      {/* Header */}
      <div className="bg-primary text-primary-foreground px-6 py-6 rounded-b-3xl">
        <div className="flex justify-between items-start mb-6">
          <div>
            <h1 className="text-2xl mb-1">Faturas</h1>
            <p className="text-sm opacity-75">Cartões de Crédito</p>
          </div>
          <select className="bg-primary-foreground/10 text-primary-foreground px-3 py-2 rounded-lg backdrop-blur-sm border-0 outline-none">
            <option>Mai 2026</option>
            <option>Abr 2026</option>
            <option>Mar 2026</option>
          </select>
        </div>

        {/* Total Summary */}
        <div className="bg-primary-foreground/10 backdrop-blur-sm rounded-xl p-4">
          <p className="text-xs opacity-75 mb-1">Total das Faturas</p>
          <p className="text-3xl">{formatCurrency(totalInvoices)}</p>
          <div className="flex gap-4 mt-3 text-xs">
            <div className="flex items-center gap-1">
              <div className="w-2 h-2 rounded-full bg-green-400" />
              <span>{invoices.filter(i => i.status === 'paid').length} pagas</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-2 h-2 rounded-full bg-yellow-400" />
              <span>{invoices.filter(i => i.status === 'pending').length} pendentes</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-2 h-2 rounded-full bg-red-400" />
              <span>{invoices.filter(i => i.status === 'overdue').length} atrasadas</span>
            </div>
          </div>
        </div>
      </div>

      {/* Invoices List */}
      <div className="px-6 py-6 space-y-4">
        {loading ? (
          <p className="text-center text-muted-foreground">Carregando faturas...</p>
        ) : invoices.length === 0 ? (
          <p className="text-center text-muted-foreground">Nenhuma fatura encontrada neste mês.</p>
        ) : invoices.map((invoice) => {
          const statusConfig = getStatusConfig(invoice.status);
          const isExpanded = expandedInvoice === invoice.id;

          return (
            <Collapsible.Root
              key={invoice.id}
              open={isExpanded}
              onOpenChange={() => setExpandedInvoice(isExpanded ? null : invoice.id)}
            >
              <div className={`bg-card rounded-2xl overflow-hidden border ${
                invoice.status === 'overdue' ? 'border-red-500/30' : 'border-transparent'
              }`}>
                <Collapsible.Trigger className="w-full p-4 active:bg-accent transition-colors">
                  <div className="flex items-start gap-4">
                    {/* Card Icon */}
                    <div className={`w-12 h-12 rounded-xl ${invoice.cardColor} flex items-center justify-center flex-shrink-0`}>
                      <CreditCard className="w-6 h-6 text-white" />
                    </div>

                    {/* Card Info */}
                    <div className="flex-1 text-left min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <h3>{invoice.cardName}</h3>
                        <span className="text-xs text-muted-foreground">• {invoice.owner}</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm text-muted-foreground mb-2">
                        <Calendar className="w-3 h-3" />
                        <span>Vence {formatDate(invoice.dueDate)}</span>
                      </div>
                      <div className={`inline-flex items-center gap-1 px-2 py-1 rounded-lg text-xs ${statusConfig.bg} ${statusConfig.text} border ${statusConfig.border}`}>
                        {invoice.status === 'overdue' && <AlertCircle className="w-3 h-3" />}
                        {statusConfig.label}
                      </div>
                    </div>

                    {/* Amount & Chevron */}
                    <div className="text-right flex flex-col items-end gap-2">
                      <p className="text-lg whitespace-nowrap">{formatCurrency(invoice.total)}</p>
                      {isExpanded ? (
                        <ChevronDown className="w-5 h-5 text-muted-foreground" />
                      ) : (
                        <ChevronRight className="w-5 h-5 text-muted-foreground" />
                      )}
                    </div>
                  </div>
                </Collapsible.Trigger>

                {/* Expanded Items */}
                <Collapsible.Content>
                  <div className="border-t border-border px-4 py-2">
                    <p className="text-xs text-muted-foreground mb-3 mt-2">Parcelas desta fatura:</p>
                    <div className="space-y-2">
                      {invoice.items.map((item, index) => (
                        <div
                          key={index}
                          className="flex items-center justify-between py-2 text-sm"
                        >
                          <div className="flex-1 min-w-0">
                            <p className="truncate">{item.description}</p>
                            <p className="text-xs text-muted-foreground">{item.installment}</p>
                          </div>
                          <p className="ml-4 whitespace-nowrap">{formatCurrency(item.amount)}</p>
                        </div>
                      ))}
                    </div>

                    {/* Pay Button */}
                    {invoice.status !== 'paid' && (
                      <button className="w-full mt-4 mb-2 bg-primary text-primary-foreground py-3 rounded-xl active:bg-primary/90 transition-colors">
                        Marcar como Pago
                      </button>
                    )}
                  </div>
                </Collapsible.Content>
              </div>
            </Collapsible.Root>
          );
        })}
      </div>
    </div>
  );
}
