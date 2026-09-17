import React from 'react';
import { Activity, Sparkles, Calendar, BarChart3 } from 'lucide-react';

export type NavTab = 'predict' | 'fixtures' | 'benchmarks';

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
    <header className="sticky top-0 z-40 w-full border-b border-slate-800 bg-[#0b0f17]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        {/* Left: Brand / Title */}
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-tr from-brand-600 to-indigo-500 shadow-glow">
            <span className="text-xl font-black text-white tracking-tighter">PL</span>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold tracking-tight text-white m-0">
                PREMIER INTELLIGENCE
              </h1>
              <span className="inline-flex items-center rounded-full bg-brand-500/10 px-2 py-0.5 text-xs font-medium text-brand-400 border border-brand-500/20">
                SOTA v5d
              </span>
            </div>
            <p className="text-xs text-slate-400 hidden sm:block">
              Premier League Probabilistic Inference & Tactical Engine
            </p>
          </div>
        </div>

        {/* Center: Navigation Tabs */}
        <nav className="flex items-center space-x-1 rounded-xl bg-slate-900/80 p-1 border border-slate-800" aria-label="Main Navigation">
          <button
            type="button"
            onClick={() => onTabChange('predict')}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all duration-150 ${
              activeTab === 'predict'
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
            }`}
          >
            <div className="flex items-center">
              <Sparkles className="h-4 w-4" />
            </div>
            <span>Match Predictor</span>
          </button>

          <button
            type="button"
            onClick={() => onTabChange('fixtures')}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all duration-150 ${
              activeTab === 'fixtures'
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
            }`}
          >
            <div className="flex items-center">
              <Calendar className="h-4 w-4" />
            </div>
            <span>Fixtures Explorer</span>
          </button>

          <button
            type="button"
            onClick={() => onTabChange('benchmarks')}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all duration-150 ${
              activeTab === 'benchmarks'
                ? 'bg-brand-600 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
            }`}
          >
            <div className="flex items-center">
              <BarChart3 className="h-4 w-4" />
            </div>
            <span>Model Benchmarks</span>
          </button>
        </nav>

        {/* Right: API status */}
        <div className="hidden md:flex items-center gap-3">
          <div className="flex items-center gap-2 rounded-full bg-slate-900 px-3 py-1 text-xs border border-slate-800 text-slate-300">
            <span
              className={`h-2 w-2 rounded-full ${
                isBackendOnline ? 'bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)]' : 'bg-rose-500'
              }`}
            />
            <span className="font-mono text-[11px]">
              {isBackendOnline ? 'API :8000 LIVE' : 'CONNECTING...'}
            </span>
            <Activity className="h-3.5 w-3.5 text-slate-500" />
          </div>
        </div>
      </div>
    </header>
  );
};
