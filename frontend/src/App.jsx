import React from 'react';
import { Provider } from 'react-redux';
import { store } from './redux/store';
import InteractionForm from './components/InteractionForm';
import AIAssistant from './components/AIAssistant';
import { Shield } from 'lucide-react';

export default function App() {
  return (
    <Provider store={store}>
      <div className="app-container">
        {/* Header bar */}
        <header className="app-header">
          <div className="header-title-container">
            <div className="header-logo">
              <Shield size={18} />
            </div>
            <div>
              <h1 className="header-title">Log HCP Interaction</h1>
              <span className="header-subtitle">Life Sciences Sales CRM Module</span>
            </div>
          </div>
          <div style={{ fontSize: '0.8rem', color: '#64748b', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
            <span>Status:</span>
            <span style={{ display: 'inline-block', width: '8px', height: '8px', borderRadius: '50%', backgroundColor: '#10b981' }}></span>
            <span>Online</span>
          </div>
        </header>

        {/* Grid panel space */}
        <div className="app-workspace">
          <InteractionForm />
          <AIAssistant />
        </div>
      </div>
    </Provider>
  );
}
