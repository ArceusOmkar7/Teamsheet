import React from 'react';

export type NavTab = 'predict' | 'fixtures' | 'explorer' | 'benchmarks';

interface NavbarProps {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  isBackendOnline: boolean;
  isChecking: boolean;
}

const TABS: { id: NavTab; label: string }[] = [
  { id: 'predict', label: 'Predictor' },
  { id: 'fixtures', label: 'Fixtures' },
  { id: 'explorer', label: 'Data explorer' },
  { id: 'benchmarks', label: 'Benchmarks' },
];

export const Navbar: React.FC<NavbarProps> = ({ activeTab, onTabChange, isBackendOnline, isChecking }) => {
  return (
    <header className="sticky top-0 z-40 border-b border-line bg-canvas/90 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-[1200px] items-center gap-8 px-4 sm:px-6">
        <button
          type="button"
          onClick={() => onTabChange('predict')}
          className="flex shrink-0 items-center gap-2.5"
          aria-label="Teamsheet home"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-[7px] bg-ink">
            <span className="h-3 w-3 rounded-full border-[2.5px] border-lime" />
          </span>
          <span className="text-[17px] font-semibold tracking-heading">Teamsheet</span>
        </button>

        <nav aria-label="Main" className="-mb-px hidden h-16 items-stretch gap-1 md:flex">
          {TABS.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => onTabChange(tab.id)}
                aria-current={isActive ? 'page' : undefined}
                className={`relative px-3 text-sm transition-colors duration-150 ${
                  isActive ? 'font-medium text-ink' : 'text-ink-3 hover:text-ink'
                }`}
              >
                {tab.label}
                <span
                  className={`absolute inset-x-3 bottom-0 h-[2px] rounded-full bg-ink transition-opacity duration-200 ${
                    isActive ? 'opacity-100' : 'opacity-0'
                  }`}
                />
              </button>
            );
          })}
        </nav>

        <div className="ml-auto flex items-center gap-2 text-xs text-ink-3" role="status">
          <span
            className={`h-2 w-2 rounded-full ${
              isChecking ? 'bg-ink-4' : isBackendOnline ? 'bg-pos' : 'bg-neg'
            }`}
          />
          <span className="sm:hidden">{isChecking ? 'Connecting' : isBackendOnline ? 'Online' : 'Offline'}</span>
          <span className="hidden sm:inline">
            {isChecking ? 'Connecting' : isBackendOnline ? 'Model online' : 'Model offline'}
          </span>
        </div>
      </div>

      {/* Phone: tabs scroll on their own row */}
      <nav aria-label="Main" className="flex gap-1 overflow-x-auto px-2 md:hidden">
        {TABS.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onTabChange(tab.id)}
              aria-current={isActive ? 'page' : undefined}
              className={`relative shrink-0 px-3 py-3 text-sm ${isActive ? 'font-medium text-ink' : 'text-ink-3'}`}
            >
              {tab.label}
              {isActive ? <span className="absolute inset-x-3 bottom-0 h-[2px] rounded-full bg-ink" /> : null}
            </button>
          );
        })}
      </nav>
    </header>
  );
};
