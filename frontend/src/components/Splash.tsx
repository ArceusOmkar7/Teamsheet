import { useEffect, useState } from 'react';

const SEEN_KEY = 'teamsheet-seen';

function firstVisit() {
  try { return !localStorage.getItem(SEEN_KEY); } catch { return false; }
}

/**
 * Boot screen while the first requests run. A first-ever visit holds it long enough for the
 * whole draw (the lime ring, then the 1X2 strip); later visits leave as soon as data arrives.
 */
export function Splash({ ready }: { ready: boolean }) {
  const [first] = useState(firstVisit);
  const [minDone, setMinDone] = useState(!first);
  const [leaving, setLeaving] = useState(false);
  const [gone, setGone] = useState(false);

  useEffect(() => {
    if (!first) return;
    // Minimum display on a first visit so the boot animation completes; not a wait for data.
    const t = window.setTimeout(() => setMinDone(true), 1500);
    return () => window.clearTimeout(t);
  }, [first]);

  useEffect(() => {
    if (!ready || !minDone) return;
    try { localStorage.setItem(SEEN_KEY, '1'); } catch { /* private mode: show it again next time */ }
    setLeaving(true);
  }, [ready, minDone]);

  if (gone) return null;
  return (
    <div
      className={`fixed inset-0 z-[100] flex items-center justify-center bg-canvas ${leaving ? 'splash-leave' : ''}`}
      onAnimationEnd={(e) => { if (e.animationName === 'splash-out') setGone(true); }}
      role="status"
      aria-label="Loading Teamsheet"
    >
      <div className="flex flex-col items-center">
        <div className="flex items-center gap-3.5">
          <span className="flex h-12 w-12 items-center justify-center rounded-[12px] bg-ink">
            <svg viewBox="0 0 28 28" className="h-7 w-7 -rotate-90" aria-hidden="true">
              <circle cx="14" cy="14" r="11" fill="none" stroke="#A3C43A" strokeWidth="4.5" className="splash-ring" strokeLinecap="round" />
            </svg>
          </span>
          <span className="view-in text-[28px] font-semibold tracking-display text-ink" style={{ animationDelay: '260ms' }}>Teamsheet</span>
        </div>
        <div className="mt-7 flex h-2 w-[220px] gap-[3px]" aria-hidden="true">
          {[{ w: 46, c: '#0C0D0E', d: 620 }, { w: 26, c: '#D3D3CF', d: 760 }, { w: 28, c: '#666A6E', d: 900 }].map((s, i) => (
            <span key={i} className="splash-seg h-full rounded-full" style={{ flexGrow: s.w, flexBasis: 0, backgroundColor: s.c, animationDelay: `${s.d}ms` }} />
          ))}
        </div>
        <p className="view-in mt-4 text-xs text-ink-3" style={{ animationDelay: '900ms' }}>Loading ratings, fixtures and odds</p>
      </div>
    </div>
  );
}
