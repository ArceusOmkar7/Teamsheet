import React from 'react';
import { AlertCircle, Loader2 } from 'lucide-react';
import { getClubBranding } from '../utils/teamUtils';
import { ClubBadge } from './Identity';

/** Source-linked badge, with the club's kit colours when the image is unavailable. */
export const KitStrip: React.FC<{ club?: string; className?: string }> = ({ club, className = '' }) => {
  const b = getClubBranding(club);
  return (
    <ClubBadge club={club} className={className} fallback={<span
      aria-hidden="true"
      className="inline-flex h-3.5 w-2.5 shrink-0 overflow-hidden rounded-[3px] ring-1 ring-inset ring-black/10"
    >
      <span className="h-full w-1/2" style={{ backgroundColor: b.primaryColor }} />
      <span className="h-full w-1/2" style={{ backgroundColor: b.secondaryColor }} />
    </span>} />
  );
};

export const PageHeader: React.FC<{ title: string; children?: React.ReactNode; aside?: React.ReactNode }> = ({
  title,
  children,
  aside,
}) => (
  <header className="flex flex-col gap-4 pb-8 md:flex-row md:items-end md:justify-between">
    <div className="max-w-2xl">
      <h1 className="text-[2rem] font-semibold leading-[1.1] tracking-display text-ink sm:text-[2.5rem]">{title}</h1>
      {children ? <p className="mt-3 text-[15px] leading-relaxed text-ink-3">{children}</p> : null}
    </div>
    {aside}
  </header>
);

export const SectionTitle: React.FC<{ title: string; children?: React.ReactNode; aside?: React.ReactNode }> = ({
  title,
  children,
  aside,
}) => (
  <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
    <div>
      <h2 className="text-xl font-semibold tracking-heading text-ink">{title}</h2>
      {children ? <p className="mt-1 max-w-2xl text-sm text-ink-3">{children}</p> : null}
    </div>
    {aside}
  </div>
);

export const Section: React.FC<{ children: React.ReactNode; className?: string }> = ({ children, className = '' }) => (
  <section className={`border-t border-line pt-10 pb-14 ${className}`}>{children}</section>
);

export const ErrorNote: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div role="alert" className="flex items-center justify-between gap-4 rounded-lg border border-neg/25 bg-paper px-4 py-3 text-sm text-neg">
    <span className="flex items-center gap-2.5">
      <AlertCircle className="h-4 w-4 shrink-0" strokeWidth={1.75} />
      {message}
    </span>
    {onRetry ? (
      <button type="button" onClick={onRetry} className="btn-secondary py-1.5 text-xs">
        Try again
      </button>
    ) : null}
  </div>
);

export const LoadingNote: React.FC<{ message: string }> = ({ message }) => (
  <div className="flex items-center gap-3 py-16 text-sm text-ink-3" role="status">
    <Loader2 className="h-4 w-4 animate-spin" strokeWidth={1.75} />
    {message}
  </div>
);

