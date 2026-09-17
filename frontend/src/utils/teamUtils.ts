export interface ClubBranding {
  code: string;
  name: string;
  bgGradient: string;
  badgeBg: string;
  textColor: string;
  borderColor: string;
}

export const CLUB_BRANDING: Record<string, ClubBranding> = {
  ARS: {
    code: 'ARS',
    name: 'Arsenal',
    bgGradient: 'from-red-950/40 via-red-900/20 to-slate-900/60',
    badgeBg: 'bg-red-600',
    textColor: 'text-red-400',
    borderColor: 'border-red-500/30',
  },
  AVL: {
    code: 'AVL',
    name: 'Aston Villa',
    bgGradient: 'from-sky-950/40 via-amber-950/20 to-slate-900/60',
    badgeBg: 'bg-sky-700',
    textColor: 'text-sky-300',
    borderColor: 'border-sky-500/30',
  },
  BOU: {
    code: 'BOU',
    name: 'Bournemouth',
    bgGradient: 'from-red-950/40 via-slate-900 to-slate-900/60',
    badgeBg: 'bg-red-700',
    textColor: 'text-red-400',
    borderColor: 'border-red-500/30',
  },
  BRE: {
    code: 'BRE',
    name: 'Brentford',
    bgGradient: 'from-red-950/30 via-slate-900 to-slate-900/60',
    badgeBg: 'bg-red-600',
    textColor: 'text-red-400',
    borderColor: 'border-red-500/30',
  },
  BHA: {
    code: 'BHA',
    name: 'Brighton & Hove Albion',
    bgGradient: 'from-blue-950/40 via-sky-950/20 to-slate-900/60',
    badgeBg: 'bg-blue-600',
    textColor: 'text-sky-400',
    borderColor: 'border-blue-500/30',
  },
  CHE: {
    code: 'CHE',
    name: 'Chelsea',
    bgGradient: 'from-blue-950/50 via-indigo-950/30 to-slate-900/60',
    badgeBg: 'bg-blue-600',
    textColor: 'text-blue-400',
    borderColor: 'border-blue-500/30',
  },
  CRY: {
    code: 'CRY',
    name: 'Crystal Palace',
    bgGradient: 'from-blue-950/40 via-red-950/20 to-slate-900/60',
    badgeBg: 'bg-blue-700',
    textColor: 'text-blue-300',
    borderColor: 'border-blue-500/30',
  },
  EVE: {
    code: 'EVE',
    name: 'Everton',
    bgGradient: 'from-blue-950/40 via-slate-900 to-slate-900/60',
    badgeBg: 'bg-blue-700',
    textColor: 'text-blue-300',
    borderColor: 'border-blue-500/30',
  },
  FUL: {
    code: 'FUL',
    name: 'Fulham',
    bgGradient: 'from-slate-800/40 via-slate-900 to-slate-900/60',
    badgeBg: 'bg-slate-700',
    textColor: 'text-slate-200',
    borderColor: 'border-slate-500/30',
  },
  IPS: {
    code: 'IPS',
    name: 'Ipswich Town',
    bgGradient: 'from-blue-950/40 via-slate-900 to-slate-900/60',
    badgeBg: 'bg-blue-600',
    textColor: 'text-blue-300',
    borderColor: 'border-blue-500/30',
  },
  LEI: {
    code: 'LEI',
    name: 'Leicester City',
    bgGradient: 'from-blue-950/40 via-amber-950/20 to-slate-900/60',
    badgeBg: 'bg-blue-600',
    textColor: 'text-blue-300',
    borderColor: 'border-blue-500/30',
  },
  LIV: {
    code: 'LIV',
    name: 'Liverpool',
    bgGradient: 'from-red-950/50 via-rose-950/30 to-slate-900/60',
    badgeBg: 'bg-red-700',
    textColor: 'text-rose-400',
    borderColor: 'border-rose-500/30',
  },
  MCI: {
    code: 'MCI',
    name: 'Manchester City',
    bgGradient: 'from-sky-950/50 via-cyan-950/30 to-slate-900/60',
    badgeBg: 'bg-sky-500',
    textColor: 'text-sky-300',
    borderColor: 'border-sky-500/30',
  },
  MUN: {
    code: 'MUN',
    name: 'Manchester United',
    bgGradient: 'from-red-950/50 via-amber-950/20 to-slate-900/60',
    badgeBg: 'bg-red-600',
    textColor: 'text-red-400',
    borderColor: 'border-red-500/30',
  },
  NEW: {
    code: 'NEW',
    name: 'Newcastle United',
    bgGradient: 'from-slate-800/50 via-zinc-900 to-slate-900/60',
    badgeBg: 'bg-zinc-700',
    textColor: 'text-zinc-200',
    borderColor: 'border-zinc-500/30',
  },
  NFO: {
    code: 'NFO',
    name: 'Nottingham Forest',
    bgGradient: 'from-red-950/40 via-slate-900 to-slate-900/60',
    badgeBg: 'bg-red-600',
    textColor: 'text-red-400',
    borderColor: 'border-red-500/30',
  },
  SOU: {
    code: 'SOU',
    name: 'Southampton',
    bgGradient: 'from-red-950/40 via-slate-900 to-slate-900/60',
    badgeBg: 'bg-red-600',
    textColor: 'text-red-400',
    borderColor: 'border-red-500/30',
  },
  TOT: {
    code: 'TOT',
    name: 'Tottenham Hotspur',
    bgGradient: 'from-indigo-950/40 via-slate-900 to-slate-900/60',
    badgeBg: 'bg-indigo-700',
    textColor: 'text-indigo-300',
    borderColor: 'border-indigo-500/30',
  },
  WHU: {
    code: 'WHU',
    name: 'West Ham United',
    bgGradient: 'from-rose-950/40 via-sky-950/20 to-slate-900/60',
    badgeBg: 'bg-rose-800',
    textColor: 'text-rose-300',
    borderColor: 'border-rose-500/30',
  },
  WOL: {
    code: 'WOL',
    name: 'Wolverhampton Wanderers',
    bgGradient: 'from-amber-950/40 via-yellow-950/20 to-slate-900/60',
    badgeBg: 'bg-amber-600',
    textColor: 'text-amber-400',
    borderColor: 'border-amber-500/30',
  },
};

export function getClubBranding(code?: string): ClubBranding {
  if (code && CLUB_BRANDING[code.toUpperCase()]) {
    return CLUB_BRANDING[code.toUpperCase()];
  }
  return {
    code: code || 'EPL',
    name: code || 'Club',
    bgGradient: 'from-slate-900 via-slate-900 to-slate-950',
    badgeBg: 'bg-brand-600',
    textColor: 'text-slate-300',
    borderColor: 'border-slate-700',
  };
}
