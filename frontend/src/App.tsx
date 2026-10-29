import React, { useState, useEffect, useCallback, startTransition, lazy, Suspense } from 'react';
import { Navbar } from './components/Navbar';
import type { NavTab } from './components/Navbar';
import { PredictorView } from './components/PredictorView';
import { FixturesView } from './components/FixturesView';
import { BenchmarksView } from './components/BenchmarksView';
import { HomeView } from './components/HomeView';
import { Splash } from './components/Splash';
import type { Team, SystemOverview, PredictionResult, DataCoverage } from './types';
import { StatusButton } from './components/DataStatus';
import { fetchHealth, fetchTeams, fetchSystemOverview } from './api';
import { readExplorerTab } from './components/explorer/tabs';
import type { ExplorerTab } from './components/explorer/tabs';

// The explorer carries the chart library; load it only when someone opens it.
const ExplorerView = lazy(() => import('./components/explorer/ExplorerView'));
import { ErrorNote, LoadingNote } from './components/ui';

const VIEWS: NavTab[] = ['home', 'predict', 'fixtures', 'explorer', 'benchmarks'];
const TITLES: Record<NavTab, string> = {
  home: 'Teamsheet · Premier League match predictions',
  predict: 'Predictor · Teamsheet',
  fixtures: 'Fixtures · Teamsheet',
  explorer: 'Data explorer · Teamsheet',
  benchmarks: 'Benchmarks · Teamsheet',
};

function readView(): NavTab {
  const p = new URLSearchParams(location.search);
  const view = p.get('view') as NavTab | null;
  if (view && VIEWS.includes(view)) return view;
  return p.has('explorer') ? 'explorer' : 'home';
}

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavTab>(readView);
  const [explorerTab, setExplorerTab] = useState<ExplorerTab>(readExplorerTab);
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

  // Back and forward move between views like pages.
  useEffect(() => {
    const onPop = () => startTransition(() => { setActiveTab(readView()); setExplorerTab(readExplorerTab()); });
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  useEffect(() => {
    document.title = TITLES[activeTab];
  }, [activeTab]);

  const navigate = useCallback((tab: NavTab, sub?: ExplorerTab) => {
    const u = new URL(location.href);
    if (tab !== activeTab || sub) u.search = '';
    if (tab !== 'home') u.searchParams.set('view', tab);
    if (tab === 'explorer') u.searchParams.set('tab', sub ?? explorerTab);
    if (u.href !== location.href) history.pushState(null, '', u);
    startTransition(() => {
      setActiveTab(tab);
      if (sub) setExplorerTab(sub);
    });
    window.scrollTo({ top: 0 });
  }, [activeTab, explorerTab]);

  const handleExplorerTab = (sub: ExplorerTab) => {
    const u = new URL(location.href);
    u.searchParams.set('tab', sub);
    history.pushState(null, '', u);
    startTransition(() => setExplorerTab(sub));
  };

  const handleSelectFixture = (pred: PredictionResult) => {
    setSelectedPrediction(pred);
    navigate('predict');
  };

  return (
    <div className="flex min-h-screen flex-col">
      <Splash ready={!initialLoading} />
      <Navbar
        activeTab={activeTab}
        onTabChange={(tab) => navigate(tab)}
        status={
          <StatusButton online={isBackendOnline} checking={initialLoading} coverage={dataQuality} error={coverageError}
            refreshing={refreshingCoverage} onRefresh={refreshCoverage} onOpenSources={() => navigate('explorer', 'sources')} />
        }
      />

      <main className="mx-auto w-full max-w-[1200px] flex-1 px-4 pt-10 sm:px-6 sm:pt-14">
        {initError ? (
          <div className="mb-8">
            <ErrorNote message={initError} onRetry={initData} />
          </div>
        ) : null}

        <div key={activeTab} className="view-in">
          {initialLoading && teams.length === 0 ? (
            <LoadingNote message="Connecting to the prediction service…" />
          ) : activeTab === 'home' ? (
            <HomeView overview={systemOverview} onNavigate={(tab) => navigate(tab)} onOpenPrediction={handleSelectFixture} />
          ) : activeTab === 'predict' ? (
            <PredictorView teams={teams} initialPrediction={selectedPrediction} />
          ) : activeTab === 'fixtures' ? (
            <FixturesView
              teams={teams}
              seasons={systemOverview?.seasons ?? []}
              onSelectFixtureForAnalysis={handleSelectFixture}
            />
          ) : activeTab === 'explorer' ? (
            <Suspense fallback={<LoadingNote message="Opening the data explorer…" />}>
              <ExplorerView tab={explorerTab} onTab={handleExplorerTab} coverage={dataQuality} coverageError={coverageError}
                refreshing={refreshingCoverage} onRefresh={refreshCoverage} />
            </Suspense>
          ) : (
            <BenchmarksView overview={systemOverview} />
          )}
        </div>
      </main>

      <footer className="mt-16 border-t border-line">
        <div className="mx-auto flex max-w-[1200px] flex-col gap-2 px-4 py-6 text-xs text-ink-3 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <span className="font-medium text-ink-2">Teamsheet</span>
          {systemOverview ? (
            <span className="num">
              {systemOverview.total_matches.toLocaleString()} Premier League matches · {systemOverview.seasons.length} seasons
              {dataQuality?.latest_result_date ? ` · results to ${dataQuality.latest_result_date}` : ''}
            </span>
          ) : null}
        </div>
      </footer>
    </div>
  );
};

export default App;
