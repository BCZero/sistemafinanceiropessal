import { Plus } from 'lucide-react';

interface FABProps {
  onClick: () => void;
}

export default function FAB({ onClick }: FABProps) {
  return (
    <button
      onClick={onClick}
      className="fixed bottom-20 right-6 w-16 h-16 bg-primary text-primary-foreground rounded-full shadow-lg flex items-center justify-center z-40 active:scale-95 transition-transform hover:shadow-xl"
      aria-label="Nova Transação"
    >
      <Plus className="w-7 h-7" />
    </button>
  );
}
