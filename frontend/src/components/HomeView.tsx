import { useEffect, useMemo, useRef, useState } from 'react';
import { ArrowRight, ArrowUpRight } from 'lucide-react';
import type { PredictionResult, SystemOverview, ScheduledPredictionSlate } from '../types';
import type { NavTab } from './Navbar';
import { fetchUpcomingPredictions } from '../api';
import { KitStrip } from './ui';
import { pairColours } from '../utils/teamUtils';

const reduced = () => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Counts a number up from zero once, with an exponential ease-out. */
function useCountUp(target: number, duration = 1100, delay = 0) {
  const [value, setValue] = useState(reduced() ? target : 0);
  useEffect(() => {
    if (reduced()) return;
    let raf = 0;
    const t0 = performance.now() + delay;
    const tick = (now: number) => {
      const p = Math.min(1, Math.max(0, (now - t0) / duration));
      setValue(target * (1 - Math.pow(2, -10 * p)));
      if (p < 1) raf = requestAnimationFrame(tick);
      else setValue(target);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration, delay]);
  return value;
}

/** True after the first paint, so widths can animate from zero. */
function useArrived(delay = 80) {
  const [on, setOn] = useState(false);
  useEffect(() => { const t = window.setTimeout(() => setOn(true), delay); return () => window.clearTimeout(t); }, [delay]);
  return on;
}

const kickoff = (iso?: string | null, opts: Intl.DateTimeFormatOptions = { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) => {
  const t = iso ? Date.parse(iso) : NaN;
  return Number.isNaN(t) ? null : new Intl.DateTimeFormat(undefined, opts).format(t);
};
const dayKey = (iso?: string | null) => kickoff(iso, { weekday: 'long', day: 'numeric', month: 'long' }) ?? 'Date to be confirmed';

function Strip({ p, home, away, arrived, height = 'h-2.5' }: { p: [number, number, number]; home: string; away: string; arrived: boolean; height?: string }) {
  const { first, second } = pairColours(home, away);
  return (
    <div className={`flex ${height} w-full gap-[3px]`} role="img" aria-label={`Home win ${p[0].toFixed(1)}%, draw ${p[1].toFixed(1)}%, away win ${p[2].toFixed(1)}%`}>
      {[first, '#D3D3CF', second].map((c, i) => (
        <div key={i} className="h-full rounded-full transition-[flex-grow] duration-[900ms] ease-out" style={{ flexGrow: arrived ? p[i] : 33.3, flexBasis: 0, backgroundColor: c, transitionDelay: `${i * 90}ms` }} />
      ))}
    </div>
  );
}

function FeaturedFixture({ pred, onOpen }: { pred: PredictionResult; onOpen: () => void }) {
  const f = pred.fixture, pr = pred.probabilities;
  const arrived = useArrived(250);
  const h = useCountUp(pr.home_win_pct, 1200, 250), d = useCountUp(pr.draw_pct, 1200, 330), a = useCountUp(pr.away_win_pct, 1200, 410);
  const likeliest = [pr.home_win_pct, pr.draw_pct, pr.away_win_pct].indexOf(Math.max(pr.home_win_pct, pr.draw_pct, pr.away_win_pct));
  const gap = pred.tactical_context.odds_elo_diff;
  const cells = [{ label: f.home_team_name, code: f.home_team_code, v: h }, { label: 'Draw', code: null, v: d }, { label: f.away_team_name, code: f.away_team_code, v: a }];
  return (
    <article className="panel p-5 sm:p-7">
      <div className="flex items-center justify-between gap-3 text-sm">
        <span className="text-ink-3">Next kick-off</span>
        <span className="num font-medium text-ink">{kickoff(f.kickoff_utc) ?? 'Time to be confirmed'}</span>
      </div>
      <h2 className="mt-5 text-[26px] font-semibold leading-tight tracking-heading text-ink sm:text-[30px]">
        {f.home_team_name} <span className="font-medium text-ink-4">v</span> {f.away_team_name}
      </h2>
      <div className="mt-6 grid grid-cols-3 gap-3">
        {cells.map((c, i) => (
          <div key={i} className="min-w-0">
            <div className="flex min-w-0 items-center gap-1.5 text-xs text-ink-3">
              {c.code ? <KitStrip club={c.code} /> : <span className="h-3.5 w-2.5 shrink-0 rounded-[3px] bg-line-strong" />}
              <span className="truncate">{c.label}</span>
            </div>
            <div className="mt-1.5 flex items-center gap-1.5">
              <span className="num text-[2rem] font-semibold leading-none tracking-heading text-ink sm:text-[2.4rem]">{c.v.toFixed(1)}<span className="text-[0.55em] font-medium text-ink-3">%</span></span>
              {i === likeliest ? <span className="h-3 w-3 shrink-0 rounded-full border-2 border-lime" title="Likeliest outcome" /> : null}
            </div>
          </div>
        ))}
      </div>
      <div className="mt-5"><Strip p={[pr.home_win_pct, pr.draw_pct, pr.away_win_pct]} home={f.home_team_code} away={f.away_team_code} arrived={arrived} /></div>
      <dl className="mt-6 divide-y divide-line border-t border-line text-sm">
        {gap != null ? <div className="flex justify-between gap-4 py-2.5"><dt className="text-ink-2">Odds-Elo gap</dt><dd className="num font-medium text-ink">{Math.abs(gap) < 0.5 ? 'Level' : `${gap > 0 ? f.home_team_name : f.away_team_name} +${Math.abs(gap).toFixed(0)}`}</dd></div> : null}
        <div className="flex justify-between gap-4 py-2.5"><dt className="text-ink-2">Expected goal difference</dt><dd className="num font-medium text-ink">{pr.expected_goal_diff > 0 ? '+' : ''}{pr.expected_goal_diff.toFixed(2)}</dd></div>
        <div className="flex justify-between gap-4 py-2.5"><dt className="text-ink-2">Over 2.5 goals</dt><dd className="num font-medium text-ink">{pr.over_2_5_pct.toFixed(1)}%</dd></div>
      </dl>
      <button type="button" onClick={onOpen} className="group mt-5 inline-flex items-center gap-2 text-sm font-medium text-ink">
        See the full forecast and players <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" strokeWidth={1.75} />
      </button>
    </article>
  );
}

function RoundRow({ pred, onOpen }: { pred: PredictionResult; onOpen: () => void }) {
  const f = pred.fixture, pr = pred.probabilities;
  const ref = useRef<HTMLButtonElement>(null);
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); io.disconnect(); } }, { threshold: 0.4 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  const p: [number, number, number] = [pr.home_win_pct, pr.draw_pct, pr.away_win_pct];
  const lead = p.indexOf(Math.max(...p));
  return (
    <button ref={ref} type="button" onClick={onOpen}
      className="group flex w-full flex-col gap-3 border-t border-line/70 py-4 text-left transition-colors hover:bg-wash/60 sm:grid sm:grid-cols-[84px_minmax(0,1fr)_minmax(0,1.1fr)_minmax(0,1fr)_24px] sm:items-center sm:gap-6 sm:px-2">
      <span className="flex items-center gap-4 sm:contents">
        <span className="num w-16 shrink-0 whitespace-nowrap text-sm text-ink-3 sm:w-auto">{kickoff(f.kickoff_utc, { hour: '2-digit', minute: '2-digit' }) ?? '–'}</span>
        <span className="flex min-w-0 items-center gap-2.5 sm:justify-end">
          <KitStrip club={f.home_team_code} className="sm:order-2" />
          <span className={`truncate ${lead === 0 ? 'font-semibold text-ink' : 'text-ink-2'}`}>{f.home_team_name}</span>
        </span>
        <span className="text-ink-4 sm:hidden">v</span>
        <span className="flex min-w-0 items-center gap-2.5 sm:order-4">
          <KitStrip club={f.away_team_code} />
          <span className={`truncate ${lead === 2 ? 'font-semibold text-ink' : 'text-ink-2'}`}>{f.away_team_name}</span>
        </span>
        <ArrowUpRight className="ml-auto h-4 w-4 shrink-0 text-ink-4 transition-colors group-hover:text-ink sm:order-5 sm:ml-0" strokeWidth={1.75} />
      </span>
      <span className="block sm:order-3">
        <Strip p={p} home={f.home_team_code} away={f.away_team_code} arrived={seen} height="h-2" />
        <span className="num mt-1.5 flex justify-between text-[11px] text-ink-3"><span>{p[0].toFixed(0)}%</span><span>Draw {p[1].toFixed(0)}%</span><span>{p[2].toFixed(0)}%</span></span>
      </span>
    </button>
  );
}

function Evidence({ overview, onBenchmarks }: { overview: SystemOverview; onBenchmarks: () => void }) {
  const find = (id: string) => overview.model_benchmarks.find((b) => b.model_name === id);
  const model = find('odds_elo_score_model'), market = find('bet365_market_odds'), previous = find('calibrated_ensemble');
  const ref = useRef<HTMLDivElement>(null);
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); io.disconnect(); } }, { threshold: 0.3 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  if (!model?.log_loss || !market?.log_loss) return null;
  // Log loss of a forecast that gives every outcome one third: ln 3.
  const uniform = Math.log(3);
  const rows = [
    { label: 'Teamsheet (odds-Elo score model)', v: model.log_loss, ours: true },
    { label: 'Market benchmark pre-closing odds', v: market.log_loss },
    ...(previous?.log_loss ? [{ label: 'Previous Teamsheet ensemble', v: previous.log_loss }] : []),
    { label: 'One third for every outcome', v: uniform },
  ];
  const lo = 1.0, hi = 1.11;
  const x = (v: number) => `${((v - lo) / (hi - lo)) * 100}%`;
  const gap = model.log_loss - market.log_loss;
  return (
    <div ref={ref} className="grid gap-10 lg:grid-cols-12 lg:gap-16">
      <div className="lg:col-span-5">
        <h2 className="text-[2rem] font-semibold leading-[1.1] tracking-display text-ink sm:text-[2.5rem]">Measured against the bookmaker, on matches it never saw.</h2>
        <p className="mt-4 text-[15px] leading-relaxed text-ink-2">
          Every 2025/26 match was held back from training, then forecast. Log loss scores each forecast by the probability it gave the result that happened; lower is better.
          Teamsheet scores <span className="num font-medium text-ink">{model.log_loss.toFixed(4)}</span>, {gap > 0 ? <><span className="num font-medium text-ink">{gap.toFixed(4)}</span> behind</> : <><span className="num font-medium text-ink">{Math.abs(gap).toFixed(4)}</span> ahead of</>} the market benchmark's pre-closing odds.
        </p>
        <button type="button" onClick={onBenchmarks} className="group mt-6 inline-flex items-center gap-2 text-sm font-medium text-ink">
          Every model and metric <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" strokeWidth={1.75} />
        </button>
      </div>
      <div className="lg:col-span-7">
        <div className="relative pt-2">
          {rows.map((r, i) => (
            <div key={r.label} className="border-t border-line py-4 first:border-t-0">
              <div className="flex items-baseline justify-between gap-4 text-sm">
                <span className={`flex items-center gap-2 ${r.ours ? 'font-medium text-ink' : 'text-ink-2'}`}>{r.ours ? <span className="h-3 w-3 rounded-full border-2 border-lime" /> : null}{r.label}</span>
                <span className="num font-medium text-ink">{r.v.toFixed(4)}</span>
              </div>
              <div className="relative mt-3 h-3">
                <div className="absolute inset-x-0 top-1/2 h-px -translate-y-1/2 bg-line-strong" />
                <div className="absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-paper transition-[left] duration-[1100ms] ease-out" style={{ left: seen ? x(r.v) : '0%', backgroundColor: r.ours ? '#0C0D0E' : '#A2A5A8', transitionDelay: `${i * 120}ms` }} />
              </div>
            </div>
          ))}
          <p className="mt-2 text-xs text-ink-3">Scale runs from a log loss of 1.00 (left) to 1.11; further left is better. 2025/26 Premier League, 380 matches.</p>
        </div>
      </div>
    </div>
  );
}

const VIEWS: { tab: NavTab; title: string; body: string }[] = [
  { tab: 'predict', title: 'Predictor', body: 'Any two clubs, home or away: win, draw and loss chances, fair odds, expected margin and the players who matter.' },
  { tab: 'fixtures', title: 'Fixtures', body: 'Every archived match, score beside xG. Open any of them in the predictor.' },
  { tab: 'explorer', title: 'Data explorer', body: 'League tables, title races, finishing against xG, upsets and the pre-match numbers behind them.' },
  { tab: 'benchmarks', title: 'Benchmarks', body: 'Every model scored on the held-back season, beside the bookmaker and simple baselines.' },
];

export function HomeView({ overview, onNavigate, onOpenPrediction }: {
  overview: SystemOverview | null;
  onNavigate: (tab: NavTab) => void;
  onOpenPrediction: (p: PredictionResult) => void;
}) {
  const [slate, setSlate] = useState<ScheduledPredictionSlate | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => { fetchUpcomingPredictions().then(setSlate).catch(() => setFailed(true)); }, []);
  const preds = useMemo(() => [...(slate?.predictions ?? [])].sort((a, b) => String(a.fixture.kickoff_utc ?? '').localeCompare(String(b.fixture.kickoff_utc ?? ''))), [slate]);
  const days = useMemo(() => {
    const out = new Map<string, PredictionResult[]>();
    for (const p of preds) out.set(dayKey(p.fixture.kickoff_utc), [...(out.get(dayKey(p.fixture.kickoff_utc)) ?? []), p]);
    return [...out];
  }, [preds]);
  const featured = preds[0];

  return (
    <div className="-mt-4 sm:-mt-6">
      {/* Hero: the claim, then its proof */}
      <section className="grid items-center gap-12 pb-16 lg:grid-cols-12 lg:gap-16 lg:pb-24">
        <div className="lg:col-span-7">
          <h1 className="view-in max-w-[13ch] text-[2.75rem] font-semibold leading-[1.02] tracking-display text-ink sm:text-[4.25rem]">
            Premier League forecasts that show their working.
          </h1>
          <p className="view-in mt-6 max-w-xl text-[17px] leading-relaxed text-ink-2" style={{ animationDelay: '90ms' }}>
            Win, draw and loss chances for every fixture, each one set beside the ratings, form and odds that produced it. Built on {overview ? <span className="num">{overview.total_matches.toLocaleString()}</span> : 'thousands of'} recent matches and an archive back to 2005.
          </p>
          <div className="view-in mt-9 flex flex-wrap items-center gap-3" style={{ animationDelay: '180ms' }}>
            <button type="button" onClick={() => onNavigate('predict')} className="btn-primary h-11 px-5 text-[15px]">
              <span className="h-3 w-3 rounded-full border-2 border-lime" aria-hidden="true" /> Predict a match
            </button>
            <button type="button" onClick={() => onNavigate('explorer')} className="btn-secondary group h-11 px-4 text-[15px]">
              Explore the data <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" strokeWidth={1.75} />
            </button>
          </div>
        </div>
        <div className="view-in lg:col-span-5" style={{ animationDelay: '220ms' }}>
          {featured ? <FeaturedFixture pred={featured} onOpen={() => onOpenPrediction(featured)} />
            : slate || failed ? (
              <div className="panel p-7 text-sm text-ink-2">
                <p className="font-medium text-ink">No upcoming fixtures to show yet.</p>
                <p className="mt-2 text-ink-3">{slate?.warning ?? (failed ? 'The upcoming slate could not be loaded.' : '')} You can still forecast any pairing in the predictor.</p>
              </div>
            ) : <div className="skeleton h-[420px] rounded-xl" />}
        </div>
      </section>

      {days.length ? (
        <section className="border-t border-line pb-16 pt-10">
          <div className="mb-6 flex flex-col gap-2 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <h2 className="text-xl font-semibold tracking-heading text-ink">The next round</h2>
              <p className="mt-1 text-sm text-ink-3">Fixtures and kick-off times from the latest Fantasy Premier League snapshot, in your local time. Select one for the full forecast.</p>
            </div>
          </div>
          {days.map(([day, list]) => (
            <div key={day} className="mb-6">
              <h3 className="label mb-1">{day}</h3>
              {list.map((p) => <RoundRow key={p.fixture.match_id} pred={p} onOpen={() => onOpenPrediction(p)} />)}
            </div>
          ))}
        </section>
      ) : null}

      {overview ? <section className="border-t border-line pb-16 pt-12"><Evidence overview={overview} onBenchmarks={() => onNavigate('benchmarks')} /></section> : null}

      <section className="border-t border-line pb-6 pt-12">
        <h2 className="text-xl font-semibold tracking-heading text-ink">Four ways in</h2>
        <div className="mt-6">
          {VIEWS.map((v) => (
            <button key={v.tab} type="button" onClick={() => onNavigate(v.tab)}
              className="group grid w-full grid-cols-[1fr_24px] items-baseline gap-4 border-t border-line py-5 text-left transition-colors hover:bg-wash/60 sm:grid-cols-[220px_1fr_24px] sm:px-2">
              <span className="text-[19px] font-semibold tracking-heading text-ink">{v.title}</span>
              <span className="col-span-2 row-start-2 text-[15px] text-ink-2 sm:col-span-1 sm:row-start-auto">{v.body}</span>
              <ArrowRight className="col-start-2 row-start-1 h-5 w-5 text-ink-4 transition-all duration-200 group-hover:translate-x-1 group-hover:text-ink sm:col-start-auto sm:row-start-auto" strokeWidth={1.75} />
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
