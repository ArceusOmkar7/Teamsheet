import React from 'react';

export type NavTab = 'predict' | 'fixtures' | 'explorer' | 'benchmarks';

interface NavbarProps {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  isBackendOnline: boolean;
}

export const Navbar: React.FC<NavbarProps> = ({
  activeTab,
  onTabChange,
  isBackendOnline,
}) => {
  return (
    <header className="sticky top-0 z-50 w-full border-b border-[#FAFAF7]/10 bg-[#10201C]/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        {/* Left: Brand Identity */}
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#1B4332] text-[#FAFAF7] font-bold text-sm border border-[#FAFAF7]/15 select-none">
            PI
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-bold tracking-tight text-[#FAFAF7]">
                Premier intelligence
              </span>
            </div>
            <div className="text-xs text-[#FAFAF7]/60">
              Match prediction and tactical graphics
            </div>
          </div>
        </div>

        {/* Center: Navigation */}
        <nav className="flex items-center gap-1 rounded-lg bg-[#142723] p-1 border border-[#FAFAF7]/10" aria-label="Main Navigation">
          <button
            type="button"
            onClick={() => onTabChange('predict')}
            className={`rounded-md px-3.5 py-1.5 text-xs font-bold transition-colors ${
              activeTab === 'predict'
                ? 'bg-[#1B4332] text-[#FAFAF7]'
                : 'text-[#FAFAF7]/70 hover:text-[#FAFAF7] hover:bg-[#19312c]'
            }`}
          >
            Match predictor
          </button>

          <button
            type="button"
            onClick={() => onTabChange('fixtures')}
            className={`rounded-md px-3.5 py-1.5 text-xs font-bold transition-colors ${
              activeTab === 'fixtures'
                ? 'bg-[#1B4332] text-[#FAFAF7]'
                : 'text-[#FAFAF7]/70 hover:text-[#FAFAF7] hover:bg-[#19312c]'
            }`}
          >
            Fixtures and expected goals
          </button>

          <button
            type="button"
            onClick={() => onTabChange('explorer')}
            className={`rounded-md px-3.5 py-1.5 text-xs font-bold transition-colors ${
              activeTab === 'explorer'
                ? 'bg-[#1B4332] text-[#FAFAF7]'
                : 'text-[#FAFAF7]/70 hover:text-[#FAFAF7] hover:bg-[#19312c]'
            }`}
          >
            Data explorer
          </button>

          <button
            type="button"
            onClick={() => onTabChange('benchmarks')}
            className={`rounded-md px-3.5 py-1.5 text-xs font-bold transition-colors ${
              activeTab === 'benchmarks'
                ? 'bg-[#1B4332] text-[#FAFAF7]'
                : 'text-[#FAFAF7]/70 hover:text-[#FAFAF7] hover:bg-[#19312c]'
            }`}
          >
            Model benchmarks
          </button>
        </nav>

        {/* Right: The single quiet status indicator */}
        <div className="hidden sm:flex items-center gap-2 text-xs text-[#FAFAF7]/70">
          <span
            className={`h-2 w-2 rounded-full ${
              isBackendOnline ? 'bg-emerald-400' : 'bg-rose-400'
            }`}
          />
          <span>{isBackendOnline ? 'System ready' : 'Offline'}</span>
        </div>
      </div>
    </header>
  );
};
