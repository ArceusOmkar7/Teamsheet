/** The FotMob tabs of the explorer share one options request. */
import { useQuery } from '../data';
import { ErrorNote } from '../../ui';
import type { FmOptions } from './types';
import type { Open } from './MatchCentre';
import { MatchCentre } from './MatchCentre';
import { ShotsPanel } from './ShotsPanel';
import { Profiles } from './Profiles';

export function FotmobTab({ tab, open }: { tab: 'match' | 'shots' | 'profiles'; open: Open }) {
  const { data, error } = useQuery<FmOptions>('/api/explorer/fotmob/options');
  if (error) return <ErrorNote message={`${error} The visual match archive is unavailable right now. The club, player and match archive remains available in the main Explorer views.`} />;
  if (!data) {
    return (
      <div className="space-y-4" aria-busy="true" aria-label="Loading FotMob data">
        <div className="skeleton h-10 w-full rounded-lg" />
        <div className="skeleton h-[420px] w-full rounded-xl" />
      </div>
    );
  }
  return tab === 'match' ? <MatchCentre options={data} open={open} />
    : tab === 'shots' ? <ShotsPanel options={data} open={open} />
      : <Profiles options={data} open={open} />;
}
