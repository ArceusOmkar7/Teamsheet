import React, { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import type { NavTab } from './components/Navbar';
import { PredictorView } from './components/PredictorView';
import { FixturesView } from './components/FixturesView';
import { BenchmarksView } from './components/BenchmarksView';
import type { Team, SystemOverview, PredictionResult } from './types';
import { fetchHealth, fetchTeams, fetchSystemOverview } from './api';
import { AlertCircle, RefreshCw, Loader2 } from 'lucide-react';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>('predict');
  const [isBackendOnline, setIsBackendOnline] = useState<boolean>(false);
  const [teams, setTeams] = useState<Team[]>([]);
  const [systemOverview, setSystemOverview] = useState<SystemOverview | null>(null);
  const [selectedPrediction, setSelectedPrediction] = useState<PredictionResult | null>(null);
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [initError, setInitError] = useState<string | null>(null);

  const initData = async () => {
    setInitialLoading(true);
    setInitError(null);
    try {
      // Parallelize initial requests to eliminate waterfalls (Vercel best practice)
      const [health, teamsData, overviewData] = await Promise.all([
        fetchHealth().catch(() => ({ status: 'offline', predictor_initialized: false })),
        fetchTeams().catch(() => []),
        fetchSystemOverview().catch(() => null),
      ]);

      setIsBackendOnline(health.status === 'online' && health.predictor_initialized);
      setTeams(teamsData);
      setSystemOverview(overviewData);
    } catch (err: any) {
      setInitError(err.message || 'Failed to initialize system state');
    } finally {
      setInitialLoading(false);
    }
  };

  useEffect(() => {
    initData();
  }, []);

  const handleSelectFixture = (pred: PredictionResult) => {
    setSelectedPrediction(pred);
    setActiveTab('predict');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="min-h-screen bg-[#0b0f17] text-slate-100 flex flex-col font-sans selection:bg-brand-500/20">
      {/* Top Navigation */}
      <Navbar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        isBackendOnline={isBackendOnline}
      />

      {/* Main Container */}
      <main className="flex-1 mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {initError ? (
          <div className="mb-6 flex items-center justify-between rounded-xl bg-rose-500/10 p-4 border border-rose-500/20 text-rose-300 text-sm">
            <div className="flex items-center gap-3">
              <AlertCircle className="h-5 w-5 text-rose-400" />
              <span>{initError}</span>
            </div>
            <button
              type="button"
              onClick={initData}
              className="flex items-center gap-1.5 rounded-lg bg-rose-500/20 px-3 py-1.5 text-xs font-semibold text-rose-200 hover:bg-rose-500/30 transition-colors"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              <span>Retry</span>
            </button>
          </div>
        ) : null}

        {/* Loading Spinner or Tab Views */}
        {initialLoading && teams.length === 0 ? (
          <div className="flex flex-col items-center justify-center p-20 rounded-2xl border border-slate-800 bg-slate-900/30 text-slate-400 space-y-4">
            <Loader2 className="h-8 w-8 animate-spin text-brand-500" />
            <p className="text-sm font-medium">Connecting to Premier Intelligence Inference Server...</p>
          </div>
        ) : activeTab === 'predict' ? (
          <PredictorView
            teams={teams}
            initialPrediction={selectedPrediction}
          />
        ) : activeTab === 'fixtures' ? (
          <FixturesView
            teams={teams}
            seasons={systemOverview?.seasons || ['2024-2025', '2023-2024']}
            onSelectFixtureForAnalysis={handleSelectFixture}
          />
        ) : (
          <BenchmarksView overview={systemOverview} />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 bg-slate-950/60 py-6 text-xs text-slate-500">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-3 font-mono">
          <div className="flex items-center gap-2">
            <span>PREMIER INTELLIGENCE ENGINE</span>
            <span>•</span>
            <span className="text-slate-400">FastAPI + PyTorch + React + TypeScript + Tailwind</span>
          </div>
          <div className="flex items-center gap-4 text-[11px]">
            <span>Calibrated GBDT + Neural Ensemble v5d</span>
            <span>•</span>
            <span>1,900 Matches Indexed</span>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default App;
