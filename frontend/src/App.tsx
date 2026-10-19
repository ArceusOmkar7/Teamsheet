import React, { useState, useEffect, useCallback, startTransition } from 'react';
import { Navbar } from './components/Navbar';
import type { NavTab } from './components/Navbar';
import { PredictorView } from './components/PredictorView';
import { FixturesView } from './components/FixturesView';
import { BenchmarksView } from './components/BenchmarksView';
import type { Team, SystemOverview, PredictionResult, DataCoverage } from './types';
import { DataStatus } from './components/DataStatus';
import { fetchHealth, fetchTeams, fetchSystemOverview } from './api';
import { DataExplorerView } from './components/DataExplorerView';
import { ErrorNote, LoadingNote } from './components/ui';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>(new URLSearchParams(location.search).has('explorer') ? 'explorer' : 'predict');
  const [isBackendOnline, setIsBackendOnline] = useState<boolean>(false);
  const [teams, setTeams] = useState<Team[]>([]);
  const [systemOverview, setSystemOverview] = useState<SystemOverview | null>(null);
  const [selectedPrediction, setSelectedPrediction] = useState<PredictionResult | null>(null);
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [initError, setInitError] = useState<string | null>(null);
  const [dataQuality, setDataQuality] = useState<DataCoverage | null>(null);
  const [coverageError, setCoverageError] = useState<string | null>(null);
  const [refreshingCoverage, setRefreshingCoverage] = useState(false);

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

      const online = health.status === 'online' && health.predictor_initialized;
      setIsBackendOnline(online);
      setDataQuality('data_quality' in health ? health.data_quality ?? null : null);
      setTeams(teamsData);
      setSystemOverview(overviewData);
      if (!online && teamsData.length === 0) {
        setInitError('The prediction service is not responding. Start the API on port 8000, then try again.');
      }
    } catch (err: any) {
      setInitError(err.message || 'Failed to initialize system state');
    } finally {
      setInitialLoading(false);
    }
  };

  useEffect(() => {
    initData();
  }, []);

  const refreshCoverage = useCallback(async () => {
    setRefreshingCoverage(true);
    try {
      const health = await fetchHealth();
      setDataQuality(health.data_quality ?? null);
      setIsBackendOnline(health.status === 'online' && health.predictor_initialized);
      setCoverageError(null);
    } catch {
      setCoverageError('Could not refresh data status. Any values shown are from the previous check.');
      setIsBackendOnline(false);
    } finally {
      setRefreshingCoverage(false);
    }
  }, []);

  useEffect(() => {
    // Periodic status reconciliation picks up the background ingestion completion.
    const timer = window.setInterval(refreshCoverage, 30_000);
    return () => window.clearInterval(timer);
  }, [refreshCoverage]);

  const handleTabChange = (tab: NavTab) => {
    startTransition(() => {
      setActiveTab(tab);
    });
  };

  const handleSelectFixture = (pred: PredictionResult) => {
    startTransition(() => {
      setSelectedPrediction(pred);
      setActiveTab('predict');
    });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar
        activeTab={activeTab}
        onTabChange={handleTabChange}
        isBackendOnline={isBackendOnline}
        isChecking={initialLoading}
      />

      <main className="mx-auto w-full max-w-[1200px] flex-1 px-4 pt-10 sm:px-6 sm:pt-14">
        <DataStatus coverage={dataQuality} error={coverageError} refreshing={refreshingCoverage} onRefresh={refreshCoverage} />
        {initError ? (
          <div className="mb-8">
            <ErrorNote message={initError} onRetry={initData} />
          </div>
        ) : null}

        {initialLoading && teams.length === 0 ? (
          <LoadingNote message="Connecting to the prediction service…" />
        ) : activeTab === 'predict' ? (
          <PredictorView teams={teams} initialPrediction={selectedPrediction} />
        ) : activeTab === 'fixtures' ? (
          <FixturesView
            teams={teams}
            seasons={systemOverview?.seasons ?? []}
            onSelectFixtureForAnalysis={handleSelectFixture}
          />
        ) : activeTab === 'explorer' ? (
          <DataExplorerView teams={teams} seasons={systemOverview?.seasons ?? []} />
        ) : (
          <BenchmarksView overview={systemOverview} />
        )}
      </main>

      <footer className="mt-10 border-t border-line">
        <div className="mx-auto flex max-w-[1200px] flex-col gap-2 px-4 py-6 text-xs text-ink-3 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <span className="font-medium text-ink-2">Teamsheet</span>
          {systemOverview ? (
            <span className="num">
              {systemOverview.total_matches.toLocaleString()} Premier League matches · {systemOverview.seasons.length} seasons
            </span>
          ) : null}
        </div>
      </footer>
    </div>
  );
};

export default App;
