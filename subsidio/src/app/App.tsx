import { useState } from 'react';
import DashboardHome from './components/DashboardHome';
import NewTransaction from './components/NewTransaction';
import Invoices from './components/Invoices';
import BottomNav from './components/BottomNav';
import FAB from './components/FAB';

export default function App() {
  const [activeTab, setActiveTab] = useState('home');

  const renderContent = () => {
    switch (activeTab) {
      case 'home':
        return <DashboardHome />;
      case 'transactions':
        return <NewTransaction />;
      case 'invoices':
        return <Invoices />;
      case 'settings':
        return (
          <div className="flex flex-col items-center justify-center h-full pb-20 px-6 text-center">
            <h2 className="text-xl mb-2">Ajustes</h2>
            <p className="text-muted-foreground">Configurações em desenvolvimento</p>
          </div>
        );
      default:
        return <DashboardHome />;
    }
  };

  return (
    <div className="size-full bg-background relative overflow-hidden">
      {/* Main Content */}
      <main className="h-full overflow-hidden">
        {renderContent()}
      </main>

      {/* FAB - Only show on home screen */}
      {activeTab === 'home' && (
        <FAB onClick={() => setActiveTab('transactions')} />
      )}

      {/* Bottom Navigation */}
      <BottomNav activeTab={activeTab} onTabChange={setActiveTab} />
    </div>
  );
}