import { TrendingUp, TrendingDown, ShoppingCart, Dumbbell, Car, Dog, Tv, ChevronRight } from 'lucide-react';
import * as Progress from '@radix-ui/react-progress';

interface Transaction {
  id: string;
  description: string;
  category: string;
  amount: number;
  date: string;
  type: 'income' | 'expense';
  icon: React.ComponentType<{ className?: string }>;
}

const mockTransactions: Transaction[] = [
  {
    id: '1',
    description: 'Supermercado Pão de Açúcar',
    category: 'Supermercado e Feira',
    amount: -287.43,
    date: '2026-05-18',
    type: 'expense',
    icon: ShoppingCart
  },
  {
    id: '2',
    description: 'Smart Fit - Mensalidade',
    category: 'Academia e Suplementos',
    amount: -129.90,
    date: '2026-05-17',
    type: 'expense',
    icon: Dumbbell
  },
  {
    id: '3',
    description: 'Salário Ana Flávia',
    category: 'Receita',
    amount: 8500.00,
    date: '2026-05-15',
    type: 'income',
    icon: TrendingUp
  },
  {
    id: '4',
    description: 'Posto Ipiranga - Gasolina',
    category: 'Custos com Veículo',
    amount: -310.00,
    date: '2026-05-14',
    type: 'expense',
    icon: Car
  },
  {
    id: '5',
    description: 'Banho e Tosa - Lilika',
    category: 'Banho Lilika',
    amount: -85.00,
    date: '2026-05-12',
    type: 'expense',
    icon: Dog
  },
  {
    id: '6',
    description: 'Netflix Premium',
    category: 'Assinaturas de Serviços',
    amount: -55.90,
    date: '2026-05-10',
    type: 'expense',
    icon: Tv
  }
];

export default function DashboardHome() {
  const totalIncome = 8500.00;
  const totalExpenses = 868.23;
  const balance = totalIncome - totalExpenses;
  const totalInvoices = 2847.50;
  const progressValue = (totalExpenses / totalIncome) * 100;

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL'
    }).format(Math.abs(value));
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('pt-BR', {
      day: '2-digit',
      month: 'short'
    }).format(date);
  };

  return (
    <div className="flex flex-col h-full bg-background overflow-y-auto pb-20">
      {/* Header */}
      <div className="sticky top-0 bg-primary text-primary-foreground px-6 py-6 rounded-b-3xl shadow-lg z-10">
        <div className="flex justify-between items-start mb-6">
          <div>
            <p className="text-sm opacity-90">Olá,</p>
            <h1 className="text-2xl">Bruno & Ana</h1>
          </div>
          <select className="bg-primary-foreground/10 text-primary-foreground px-3 py-2 rounded-lg backdrop-blur-sm border-0 outline-none">
            <option>Mai 2026</option>
            <option>Abr 2026</option>
            <option>Mar 2026</option>
          </select>
        </div>

        {/* Summary Cards */}
        <div className="grid grid-cols-2 gap-3 mb-4">
          <div className="bg-primary-foreground/10 backdrop-blur-sm rounded-xl p-4">
            <p className="text-xs opacity-75 mb-1">Saldo Geral</p>
            <p className="text-xl">{formatCurrency(balance)}</p>
          </div>
          <div className="bg-primary-foreground/10 backdrop-blur-sm rounded-xl p-4">
            <p className="text-xs opacity-75 mb-1">Faturas do Mês</p>
            <p className="text-xl">{formatCurrency(totalInvoices)}</p>
          </div>
        </div>

        {/* Progress Bar */}
        <div className="bg-primary-foreground/10 backdrop-blur-sm rounded-xl p-4">
          <div className="flex justify-between text-xs mb-2">
            <span className="opacity-75">Receitas vs Despesas</span>
            <span>{progressValue.toFixed(0)}%</span>
          </div>
          <Progress.Root
            className="relative overflow-hidden bg-primary-foreground/20 rounded-full h-2"
            value={progressValue}
          >
            <Progress.Indicator
              className="bg-primary-foreground h-full transition-transform duration-300 ease-out"
              style={{ transform: `translateX(-${100 - progressValue}%)` }}
            />
          </Progress.Root>
          <div className="flex justify-between text-xs mt-2">
            <div className="flex items-center gap-1">
              <TrendingUp className="w-3 h-3" />
              <span>{formatCurrency(totalIncome)}</span>
            </div>
            <div className="flex items-center gap-1">
              <TrendingDown className="w-3 h-3" />
              <span>{formatCurrency(totalExpenses)}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Recent Transactions */}
      <div className="px-6 py-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-lg">Transações Recentes</h2>
          <button className="text-sm text-muted-foreground flex items-center gap-1">
            Ver todas
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>

        <div className="space-y-2">
          {mockTransactions.map((transaction) => {
            const Icon = transaction.icon;
            return (
              <div
                key={transaction.id}
                className="flex items-center gap-4 bg-card rounded-2xl p-4 active:bg-accent transition-colors"
              >
                <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                  transaction.type === 'income'
                    ? 'bg-green-500/10 text-green-600 dark:bg-green-500/20 dark:text-green-400'
                    : 'bg-muted text-muted-foreground'
                }`}>
                  <Icon className="w-5 h-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="truncate">{transaction.description}</p>
                  <p className="text-xs text-muted-foreground">{formatDate(transaction.date)}</p>
                </div>
                <div className={`text-right ${
                  transaction.type === 'income'
                    ? 'text-green-600 dark:text-green-400'
                    : 'text-foreground'
                }`}>
                  <p className="whitespace-nowrap">
                    {transaction.type === 'income' ? '+' : '-'}{formatCurrency(transaction.amount)}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
