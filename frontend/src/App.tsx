import { Dashboard } from './components/panels/Dashboard';
import { SelectionProvider } from './contexts/SelectionContext';
import { CalibrationProvider } from './contexts/CalibrationContext';
import { PlayerApp } from './apps/PlayerDashboard/PlayerApp';

function App() {
  const isPlayerDashboard = window.location.pathname === '/player';

  if (isPlayerDashboard) {
    return <PlayerApp />;
  }

  return (
    <CalibrationProvider>
      <SelectionProvider>
        <Dashboard />
      </SelectionProvider>
    </CalibrationProvider>
  );
}

export default App;
