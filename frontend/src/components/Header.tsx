import React from 'react';
import { Dna } from 'lucide-react';
import { HealthResponse } from '../types';

interface HeaderProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  health: HealthResponse | null;
}

export const Header: React.FC<HeaderProps> = ({ activeTab, setActiveTab, health }) => {
  const navItems = [
    { id: 'dashboard', label: 'Overview' },
    { id: 'predict', label: 'Variant Analysis' },
    { id: 'performance', label: 'Model Performance' },
    { id: 'dataset', label: 'Dataset' },
    { id: 'about', label: 'Methodology' },
  ];

  return (
    <header className="sticky top-0 z-50 bg-white border-b border-line">
      <div className="max-w-7xl mx-auto px-5 sm:px-8 h-16 flex items-center justify-between gap-4">
        <button
          type="button"
          onClick={() => setActiveTab('dashboard')}
          className="flex items-center gap-3 text-left flex-shrink-0"
        >
          <div className="w-9 h-9 rounded-lg bg-mist flex items-center justify-center border border-line">
            <Dna className="w-5 h-5 text-teal" strokeWidth={2} />
          </div>
          <div>
            <div className="font-sans font-bold text-base text-ink leading-none">
              Mutation Impact AI
            </div>
            <div className="text-[11px] text-ink-muted mt-0.5 hidden sm:block">
              Scientific Learning &amp; Research Platform
            </div>
          </div>
        </button>

        <div className="relative flex-1 min-w-0 lg:flex-none">
          <nav aria-label="Primary navigation" className="flex items-center gap-1 overflow-x-auto pr-6 lg:pr-0">
            {navItems.map((item) => {
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setActiveTab(item.id)}
                  className={`px-3 py-1.5 rounded-md text-sm whitespace-nowrap transition-colors ${
                    isActive
                      ? 'bg-mist text-teal font-semibold'
                      : 'text-ink-muted hover:text-ink hover:bg-canvas font-medium'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
          </nav>
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-y-0 right-0 w-8 bg-gradient-to-l from-white to-transparent lg:hidden"
          />
        </div>

        <div className="hidden lg:flex items-center gap-3 text-xs font-mono text-ink-muted flex-shrink-0">
          {health?.selected_model && (
            <span className="bg-canvas border border-line px-2.5 py-1 rounded text-ink">
              {health.selected_model}
            </span>
          )}
          <span className="inline-flex items-center gap-1.5">
            <span
              className={`w-2 h-2 rounded-full ${
                health?.status === 'healthy' ? 'bg-teal' : 'bg-coral'
              }`}
            />
            {health?.status === 'healthy' ? 'Online' : 'Offline'}
          </span>
        </div>
      </div>
    </header>
  );
};
