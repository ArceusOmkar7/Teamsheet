import { useEffect, useState } from 'react';
import type { ReactNode } from 'react';
import { UserRound } from 'lucide-react';

interface Identities {
  clubs: Record<string, { id: number; name: string; badge: string }>;
  people: Record<string, { fotmob_id: number; fallback?: string | null }>;
}
let catalog: Identities | null = null;
let pending: Promise<Identities> | null = null;

function useIdentities() {
  const [data, setData] = useState(catalog);
  useEffect(() => {
    let active = true;
    pending ??= fetch('/api/presentation/identities').then((r) => {
      if (!r.ok) throw new Error('Identity data unavailable');
      return r.json() as Promise<Identities>;
    }).then((result) => { catalog = result; return result; }).catch((error) => { pending = null; throw error; });
    void pending.then((result) => { if (active) setData(result); }).catch(() => {});
    return () => { active = false; };
  }, []);
  return data;
}

function ImageWithFallback({ sources, className, fallback, fit = 'object-contain' }: {
  sources: string[]; className: string; fallback: ReactNode; fit?: string;
}) {
  const [index, setIndex] = useState(0);
  return <span aria-hidden="true" className={`inline-flex shrink-0 items-center justify-center overflow-hidden ${className}`}>
    {sources[index] ? <img src={sources[index]} alt="" width="64" height="64" loading="lazy" decoding="async"
      referrerPolicy="no-referrer" className={`h-full w-full ${fit}`} onError={() => setIndex((i) => i + 1)} /> : fallback}
  </span>;
}

export function ClubBadge({ club, fallback, className = '' }: { club?: string; fallback: ReactNode; className?: string }) {
  const data = useIdentities();
  const src = club ? data?.clubs[club]?.badge : undefined;
  return <ImageWithFallback key={src ?? club} sources={src ? [src] : []} className={`h-5 w-5 ${className}`} fallback={fallback} />;
}

/** Native FotMob IDs work independently of today's EPL/FPL roster. */
export function PersonPhoto({ id, className = 'h-10 w-10' }: { id: string | number | null | undefined; className?: string }) {
  const data = useIdentities();
  const key = String(id ?? '');
  const linked = data?.people[key];
  const native = /^FM_\d+$/.test(key) ? key.slice(3) : null;
  const pid = native ?? linked?.fotmob_id;
  const sources = [pid ? `https://images.fotmob.com/image_resources/playerimages/${pid}.png` : null, linked?.fallback]
    .filter((src): src is string => !!src);
  return <ImageWithFallback key={sources.join('|')} sources={sources} className={`rounded-full bg-wash ${className}`}
    fit="object-cover object-top" fallback={<UserRound className="h-1/2 w-1/2 text-ink-3" strokeWidth={1.5} />} />;
}

interface Manager { name: string; person_id: string | null; observed_at: string; scope: 'current_roster' | 'match_record' | 'last_recorded' }

export function Managers({ home, away, date }: { home: string; away: string; date: string }) {
  const identities = useIdentities();
  const url = `/api/presentation/managers?${new URLSearchParams({ home, away, on: date.slice(0, 10) })}`;
  const [result, setResult] = useState<{ url: string; data: Record<'home' | 'away', Manager | null> | null } | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    void fetch(url, { signal: controller.signal }).then((r) => {
      if (!r.ok) throw new Error('Managers unavailable');
      return r.json();
    }).then((data) => setResult({ url, data })).catch(() => {
      if (!controller.signal.aborted) setResult({ url, data: null });
    });
    return () => controller.abort();
  }, [url]);
  const ready = result?.url === url;
  return <div className="grid gap-5 border-y border-line py-4 sm:grid-cols-2" aria-label="Team managers">
    {(['home', 'away'] as const).map((side) => {
      const manager = ready ? result.data?.[side] : null;
      return <div key={side} className="flex min-w-0 items-center gap-3">
        <PersonPhoto id={manager?.person_id ? `FM_${manager.person_id}` : null} />
        <div className="min-w-0">
          <p className="text-xs text-ink-3">{identities?.clubs[side === 'home' ? home : away]?.name ?? (side === 'home' ? home : away)} · Manager</p>
          <p className="text-sm font-medium text-ink">{manager?.name ?? (ready ? 'Not recorded' : 'Loading manager…')}</p>
          {manager ? <p className="mt-0.5 text-xs text-ink-3">
            {manager.scope === 'current_roster' ? 'Squad checked' : manager.scope === 'match_record' ? 'At this match' : 'Last recorded'}{' '}
            <time dateTime={manager.observed_at}>{new Date(manager.observed_at).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })}</time>
          </p> : null}
        </div>
      </div>;
    })}
  </div>;
}
