import { useState, useEffect } from 'react';
import { CreditCard, Wallet, Repeat, ShoppingCart, Dumbbell, Car, Dog, Tv, Plus, Minus, Check, HelpCircle } from 'lucide-react';
import * as Tabs from '@radix-ui/react-tabs';
import * as Switch from '@radix-ui/react-switch';
import { api } from '../../services/api';

interface Card {
  id: string;
  name: string;
  color: string;
  owner: 'Bruno' | 'Ana Flávia' | 'Conjunto';
}

const cards: Card[] = []; // Will be loaded from API if needed, or keeping mock for now


const categories = [
  { id: '1', name: 'Supermercado e Feira', icon: ShoppingCart },
  { id: '2', name: 'Academia e Suplementos', icon: Dumbbell },
  { id: '3', name: 'Custos com Veículo', icon: Car },
  { id: '4', name: 'Banho Lilika', icon: Dog },
  { id: '5', name: 'Assinaturas de Serviços', icon: Tv }
];

export default function NewTransaction() {
  const [activeTab, setActiveTab] = useState('debit');
  const [amount, setAmount] = useState('');
  const [selectedCard, setSelectedCard] = useState('');
  const [installments, setInstallments] = useState(1);
  const [selectedCategory, setSelectedCategory] = useState('');
  const [customCategory, setCustomCategory] = useState('');
  const [isPaid, setIsPaid] = useState(false);
  const [description, setDescription] = useState('');
  const [firstInstallmentDate, setFirstInstallmentDate] = useState(new Date().toISOString().split('T')[0]);
  const [availableCards, setAvailableCards] = useState<Card[]>([]);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    // Load accounts (cards) from API
    async function loadAccounts() {
      try {
        const data = await api.get('/accounts');
        const formattedCards = data
          .filter((acc: any) => acc.tipo === 'cartao_credito')
          .map((acc: any) => ({
            id: String(acc.id),
            name: acc.nome_conta,
            color: 'bg-purple-600', // Mocking color for now
            owner: 'Usuário' // Mocking owner
          }));
        setAvailableCards(formattedCards);
        if (formattedCards.length > 0) {
          setSelectedCard(formattedCards[0].id);
        }
      } catch (e) {
        console.error(e);
      }
    }
    loadAccounts();
  }, []);

  const handleAmountChange = (value: string) => {
    const numericValue = value.replace(/\D/g, '');
    setAmount(numericValue);
  };

  const formatDisplayAmount = () => {
    if (!amount) return 'R$ 0,00';
    const numValue = parseInt(amount) / 100;
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL'
    }).format(numValue);
  };

  const handleNumberPad = (num: string) => {
    if (num === 'clear') {
      setAmount('');
    } else if (num === 'backspace') {
      setAmount(amount.slice(0, -1));
    } else {
      if (amount.length < 10) {
        setAmount(amount + num);
      }
    }
  };

  return (
    <div className="flex flex-col h-full bg-background overflow-y-auto pb-20">
      {/* Header */}
      <div className="bg-primary text-primary-foreground px-6 py-6 rounded-b-3xl">
        <h1 className="text-xl mb-6">Nova Transação</h1>

        {/* Amount Display */}
        <div className="text-center mb-6">
          <p className="text-4xl mb-2">{formatDisplayAmount()}</p>
          <div className="h-1 w-20 bg-primary-foreground/30 rounded-full mx-auto" />
        </div>

        {/* Number Pad */}
        <div className="grid grid-cols-3 gap-3 max-w-xs mx-auto">
          {['1', '2', '3', '4', '5', '6', '7', '8', '9', '.', '0', '←'].map((num) => (
            <button
              key={num}
              onClick={() => {
                if (num === '←') handleNumberPad('backspace');
                else if (num === '.') return;
                else handleNumberPad(num);
              }}
              className="bg-primary-foreground/10 backdrop-blur-sm rounded-xl h-14 text-lg active:bg-primary-foreground/20 transition-colors"
            >
              {num}
            </button>
          ))}
        </div>
      </div>

      {/* Transaction Type Tabs */}
      <Tabs.Root value={activeTab} onValueChange={setActiveTab} className="px-6 mt-6">
        <Tabs.List className="flex bg-muted rounded-xl p-1 mb-6">
          <Tabs.Trigger
            value="debit"
            className="flex-1 flex items-center justify-center gap-2 py-3 rounded-lg data-[state=active]:bg-background data-[state=active]:shadow-sm transition-all"
          >
            <Wallet className="w-4 h-4" />
            <span className="text-sm">À Vista</span>
          </Tabs.Trigger>
          <Tabs.Trigger
            value="credit"
            className="flex-1 flex items-center justify-center gap-2 py-3 rounded-lg data-[state=active]:bg-background data-[state=active]:shadow-sm transition-all"
          >
            <CreditCard className="w-4 h-4" />
            <span className="text-sm">Crédito</span>
          </Tabs.Trigger>
          <Tabs.Trigger
            value="recurring"
            className="flex-1 flex items-center justify-center gap-2 py-3 rounded-lg data-[state=active]:bg-background data-[state=active]:shadow-sm transition-all"
          >
            <Repeat className="w-4 h-4" />
            <span className="text-sm">Fixa</span>
          </Tabs.Trigger>
        </Tabs.List>

        {/* Credit Card Options */}
        <Tabs.Content value="credit" className="space-y-6">
          {/* Card Selector */}
          <div>
            <label className="block text-sm text-muted-foreground mb-3">Cartão</label>
            <div className="flex gap-3 overflow-x-auto pb-2 -mx-6 px-6 snap-x">
              {availableCards.map((card) => (
                <button
                  key={card.id}
                  onClick={() => setSelectedCard(card.id)}
                  className={`flex-shrink-0 snap-start ${card.color} text-white rounded-2xl p-4 w-40 text-left transition-all ${
                    selectedCard === card.id
                      ? 'ring-4 ring-primary ring-offset-2 ring-offset-background scale-105'
                      : 'opacity-60'
                  }`}
                >
                  <CreditCard className="w-6 h-6 mb-8" />
                  <p className="text-sm">{card.name}</p>
                  <p className="text-xs opacity-75">{card.owner}</p>
                </button>
              ))}
            </div>
          </div>

          {/* Installments */}
          <div>
            <label className="block text-sm text-muted-foreground mb-3">Parcelas</label>
            <div className="flex items-center justify-between bg-card rounded-2xl p-4">
              <button
                onClick={() => setInstallments(Math.max(1, installments - 1))}
                className="w-12 h-12 rounded-xl bg-muted flex items-center justify-center active:bg-accent transition-colors"
              >
                <Minus className="w-5 h-5" />
              </button>
              <div className="text-center flex-1">
                <p className="text-2xl">{installments}x</p>
                {amount && (
                  <p className="text-sm text-muted-foreground">
                    {new Intl.NumberFormat('pt-BR', {
                      style: 'currency',
                      currency: 'BRL'
                    }).format(parseInt(amount) / 100 / installments)}
                  </p>
                )}
              </div>
              <button
                onClick={() => setInstallments(Math.min(12, installments + 1))}
                className="w-12 h-12 rounded-xl bg-muted flex items-center justify-center active:bg-accent transition-colors"
              >
                <Plus className="w-5 h-5" />
              </button>
            </div>
          </div>

          {/* First Installment Date */}
          <div>
            <label className="block text-sm text-muted-foreground mb-3">Data da 1ª Parcela</label>
            <input
              type="date"
              value={firstInstallmentDate}
              onChange={(e) => setFirstInstallmentDate(e.target.value)}
              className="w-full bg-card rounded-2xl p-4 border-0 outline-none focus:ring-2 focus:ring-primary"
            />
          </div>
        </Tabs.Content>

        <Tabs.Content value="debit" className="space-y-6">
          <p className="text-center text-muted-foreground py-8">
            Pagamento via Pix ou Débito
          </p>
        </Tabs.Content>

        <Tabs.Content value="recurring" className="space-y-6">
          <p className="text-center text-muted-foreground py-8">
            Despesa recorrente mensal
          </p>
        </Tabs.Content>
      </Tabs.Root>

      {/* Common Fields */}
      <div className="px-6 space-y-6 mt-6">
        {/* Description */}
        <div>
          <label className="block text-sm text-muted-foreground mb-3">Descrição</label>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Ex: Compras no supermercado"
            className="w-full bg-card rounded-2xl p-4 border-0 outline-none focus:ring-2 focus:ring-primary"
          />
        </div>

        {/* Category */}
        <div>
          <label className="block text-sm text-muted-foreground mb-3">Categoria (Selecione ou Digite)</label>
          <input
            type="text"
            value={customCategory}
            onChange={(e) => {
              setCustomCategory(e.target.value);
              setSelectedCategory('');
            }}
            placeholder="Ex: Presentes, Viagem, Restaurante..."
            className="w-full bg-card rounded-2xl p-4 border-0 outline-none focus:ring-2 focus:ring-primary mb-3"
          />
          <div className="flex flex-wrap gap-2">
            {categories.map((category) => {
              const Icon = category.icon;
              return (
                <button
                  key={category.id}
                  onClick={() => {
                    setSelectedCategory(category.id);
                    setCustomCategory(category.name);
                  }}
                  className={`flex items-center gap-2 px-4 py-3 rounded-xl transition-all ${
                    selectedCategory === category.id
                      ? 'bg-primary text-primary-foreground'
                      : 'bg-card text-foreground'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span className="text-sm">{category.name}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Mark as Paid */}
        <div className="flex items-center justify-between bg-card rounded-2xl p-4">
          <label htmlFor="paid" className="cursor-pointer">Marcar como Pago</label>
          <Switch.Root
            id="paid"
            checked={isPaid}
            onCheckedChange={setIsPaid}
            className="w-12 h-7 bg-muted rounded-full relative data-[state=checked]:bg-primary transition-colors"
          >
            <Switch.Thumb className="block w-6 h-6 bg-white rounded-full transition-transform duration-200 translate-x-0.5 will-change-transform data-[state=checked]:translate-x-[22px] shadow-sm" />
          </Switch.Root>
        </div>

        {/* Save Button */}
        <button 
          onClick={async () => {
            if (!description || !amount || !customCategory) {
              alert("Preencha descrição, valor e categoria!");
              return;
            }
            try {
              setSaving(true);
              const isCredit = activeTab === 'credit';
              const payload = {
                descricao: description,
                valor: parseInt(amount) / 100,
                data: firstInstallmentDate, // Using the date selected
                tipo_transacao: isCredit ? 'credito' : (activeTab === 'recurring' ? 'despesa_fixa' : 'debito'),
                categoria: customCategory,
                account_id: isCredit ? parseInt(selectedCard) : 1, // Default to account 1 if not credit
                user_id: 1, // Mock user ID
                total_parcelas: isCredit ? installments : 1,
                data_primeira_parcela: isCredit ? firstInstallmentDate : null,
                recorrente: activeTab === 'recurring'
              };
              await api.post('/transactions/', payload);
              alert("Transação salva com sucesso!");
              // Reset form
              setAmount('');
              setDescription('');
              setCustomCategory('');
            } catch (e) {
              alert("Erro ao salvar");
            } finally {
              setSaving(false);
            }
          }}
          disabled={saving}
          className="w-full bg-primary text-primary-foreground py-4 rounded-2xl flex items-center justify-center gap-2 active:bg-primary/90 transition-colors mb-6 disabled:opacity-50"
        >
          <Check className="w-5 h-5" />
          {saving ? 'Salvando...' : 'Salvar Transação'}
        </button>
      </div>
    </div>
  );
}
