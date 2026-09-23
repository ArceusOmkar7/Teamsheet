import React, { useState, useEffect } from 'react';
import { Navbar } from './components/Navbar';
import type { NavTab } from './components/Navbar';
import { PredictorView } from './components/PredictorView';
import { FixturesView } from './components/FixturesView';
import { BenchmarksView } from './components/BenchmarksView';
import type { Team, SystemOverview, PredictionResult } from './types';
import { fetchHealth, fetchTeams, fetchSystemOverview } from './api';
import { AlertCircle, RefreshCw, Loader2 } from 'lucide-react';

import { DataExplorerView } from './components/DataExplorerView';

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
    <div className="min-h-screen bg-[#10201C] text-[#FAFAF7] flex flex-col font-sans">
      {/* Top Navigation */}
      <Navbar
        activeTab={activeTab}
        onTabChange={setActiveTab}
        isBackendOnline={isBackendOnline}
      />

      {/* Main Container */}
      <main className="flex-1 mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {initError ? (
          <div className="mb-6 flex items-center justify-between rounded-lg bg-rose-500/10 p-4 border border-rose-500/30 text-rose-300 text-xs">
            <div className="flex items-center gap-2.5">
              <AlertCircle className="h-4 w-4 text-rose-400 shrink-0" />
              <span>{initError}</span>
            </div>
            <button
              type="button"
              onClick={initData}
              className="flex items-center gap-1 rounded bg-rose-500/20 px-2.5 py-1 text-xs font-bold text-rose-200 hover:bg-rose-500/30 transition-colors"
            >
              <RefreshCw className="h-3 w-3" />
              <span>Retry</span>
            </button>
          </div>
        ) : null}

        {/* Loading Spinner or Tab Views */}
        {initialLoading && teams.length === 0 ? (
          <div className="flex flex-col items-center justify-center p-20 rounded-xl border border-[#FAFAF7]/10 bg-[#142723] text-[#FAFAF7]/70 space-y-3">
            <Loader2 className="h-6 w-6 animate-spin text-[#FAFAF7]" />
            <p className="text-xs">Connecting to prediction engine...</p>
          </div>
        ) : activeTab === 'predict' ? (
          <PredictorView
            teams={teams}
            initialPrediction={selectedPrediction}
          />
        ) : activeTab === 'fixtures' ? (
          <FixturesView
            teams={teams}
            seasons={systemOverview?.seasons || ['2026-2027', '2025-2026', '2024-2025', '2023-2024']}
            onSelectFixtureForAnalysis={handleSelectFixture}
          />
        ) : activeTab === 'explorer' ? (
          <DataExplorerView teams={teams} />
        ) : (
          <BenchmarksView overview={systemOverview} />
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-[#FAFAF7]/10 bg-[#0b1714] py-5 text-xs text-[#FAFAF7]/50">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-3">
          <div>
            Premier intelligence, English Premier League match predictions and tactical graphics
          </div>
          <div className="text-[11px] tabular-nums">
            2,320 matches indexed across 7 campaigns with 67 spatial-tactical features
          </div>
        </div>
      </footer>
    </div>
  );
};

export default App;
