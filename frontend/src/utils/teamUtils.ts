export interface ClubBranding {
  code: string;
  name: string;
  shortName: string;
  stadium: string;
  primaryColor: string;
  secondaryColor: string;
  badgeBg: string;
  badgeBorder: string;
  textColor: string;
  accentGlow: string;
}

export const CLUB_BRANDING: Record<string, ClubBranding> = {
  ARS: {
    code: 'ARS',
    name: 'Arsenal',
    shortName: 'Gunners',
    stadium: 'Emirates Stadium',
    primaryColor: '#EF0107',
    secondaryColor: '#9C824A',
    badgeBg: 'bg-red-600',
    badgeBorder: 'border-red-400/50',
    textColor: 'text-red-400',
    accentGlow: 'shadow-[0_0_24px_rgba(239,1,7,0.3)]',
  },
  AVL: {
    code: 'AVL',
    name: 'Aston Villa',
    shortName: 'Villa',
    stadium: 'Villa Park',
    primaryColor: '#95BFE5',
    secondaryColor: '#670E36',
    badgeBg: 'bg-[#670E36]',
    badgeBorder: 'border-[#95BFE5]/50',
    textColor: 'text-sky-300',
    accentGlow: 'shadow-[0_0_24px_rgba(149,191,229,0.3)]',
  },
  BOU: {
    code: 'BOU',
    name: 'Bournemouth',
    shortName: 'Cherries',
    stadium: 'Vitality Stadium',
    primaryColor: '#DA291C',
    secondaryColor: '#000000',
    badgeBg: 'bg-red-700',
    badgeBorder: 'border-red-500/40',
    textColor: 'text-red-400',
    accentGlow: 'shadow-[0_0_24px_rgba(218,41,28,0.3)]',
  },
  BRE: {
    code: 'BRE',
    name: 'Brentford',
    shortName: 'Bees',
    stadium: 'Gtech Community Stadium',
    primaryColor: '#E30613',
    secondaryColor: '#FBB800',
    badgeBg: 'bg-red-600',
    badgeBorder: 'border-amber-400/50',
    textColor: 'text-amber-400',
    accentGlow: 'shadow-[0_0_24px_rgba(227,6,19,0.3)]',
  },
  BHA: {
    code: 'BHA',
    name: 'Brighton & Hove Albion',
    shortName: 'Seagulls',
    stadium: 'Amex Stadium',
    primaryColor: '#0057B8',
    secondaryColor: '#FFCD00',
    badgeBg: 'bg-blue-600',
    badgeBorder: 'border-blue-400/50',
    textColor: 'text-sky-300',
    accentGlow: 'shadow-[0_0_24px_rgba(0,87,184,0.3)]',
  },
  CHE: {
    code: 'CHE',
    name: 'Chelsea',
    shortName: 'Blues',
    stadium: 'Stamford Bridge',
    primaryColor: '#034694',
    secondaryColor: '#EE242C',
    badgeBg: 'bg-blue-700',
    badgeBorder: 'border-blue-400/50',
    textColor: 'text-blue-400',
    accentGlow: 'shadow-[0_0_24px_rgba(3,70,148,0.35)]',
  },
  CRY: {
    code: 'CRY',
    name: 'Crystal Palace',
    shortName: 'Eagles',
    stadium: 'Selhurst Park',
    primaryColor: '#1B458F',
    secondaryColor: '#C4122E',
    badgeBg: 'bg-blue-700',
    badgeBorder: 'border-red-400/50',
    textColor: 'text-blue-300',
    accentGlow: 'shadow-[0_0_24px_rgba(27,69,143,0.3)]',
  },
  EVE: {
    code: 'EVE',
    name: 'Everton',
    shortName: 'Toffees',
    stadium: 'Goodison Park',
    primaryColor: '#003399',
    secondaryColor: '#FFFFFF',
    badgeBg: 'bg-blue-800',
    badgeBorder: 'border-blue-400/50',
    textColor: 'text-blue-300',
    accentGlow: 'shadow-[0_0_24px_rgba(0,51,153,0.3)]',
  },
  FUL: {
    code: 'FUL',
    name: 'Fulham',
    shortName: 'Cottagers',
    stadium: 'Craven Cottage',
    primaryColor: '#000000',
    secondaryColor: '#CC0000',
    badgeBg: 'bg-zinc-800',
    badgeBorder: 'border-zinc-500/50',
    textColor: 'text-zinc-200',
    accentGlow: 'shadow-[0_0_24px_rgba(255,255,255,0.15)]',
  },
  IPS: {
    code: 'IPS',
    name: 'Ipswich Town',
    shortName: 'Tractor Boys',
    stadium: 'Portman Road',
    primaryColor: '#0054A6',
    secondaryColor: '#FFFFFF',
    badgeBg: 'bg-blue-600',
    badgeBorder: 'border-blue-400/50',
    textColor: 'text-blue-300',
    accentGlow: 'shadow-[0_0_24px_rgba(0,84,166,0.3)]',
  },
  LEI: {
    code: 'LEI',
    name: 'Leicester City',
    shortName: 'Foxes',
    stadium: 'King Power Stadium',
    primaryColor: '#003090',
    secondaryColor: '#FDBE11',
    badgeBg: 'bg-blue-700',
    badgeBorder: 'border-amber-400/50',
    textColor: 'text-amber-400',
    accentGlow: 'shadow-[0_0_24px_rgba(0,48,144,0.3)]',
  },
  LIV: {
    code: 'LIV',
    name: 'Liverpool',
    shortName: 'Reds',
    stadium: 'Anfield',
    primaryColor: '#C8102E',
    secondaryColor: '#00B2A9',
    badgeBg: 'bg-red-700',
    badgeBorder: 'border-teal-400/50',
    textColor: 'text-rose-400',
    accentGlow: 'shadow-[0_0_24px_rgba(200,16,46,0.35)]',
  },
  MCI: {
    code: 'MCI',
    name: 'Manchester City',
    shortName: 'City',
    stadium: 'Etihad Stadium',
    primaryColor: '#6CABDD',
    secondaryColor: '#1C2C5B',
    badgeBg: 'bg-sky-500',
    badgeBorder: 'border-sky-300/60',
    textColor: 'text-sky-300',
    accentGlow: 'shadow-[0_0_24px_rgba(108,171,221,0.35)]',
  },
  MUN: {
    code: 'MUN',
    name: 'Manchester United',
    shortName: 'Red Devils',
    stadium: 'Old Trafford',
    primaryColor: '#DA291C',
    secondaryColor: '#FBE122',
    badgeBg: 'bg-red-600',
    badgeBorder: 'border-amber-400/50',
    textColor: 'text-red-400',
    accentGlow: 'shadow-[0_0_24px_rgba(218,41,28,0.35)]',
  },
  NEW: {
    code: 'NEW',
    name: 'Newcastle United',
    shortName: 'Magpies',
    stadium: "St. James' Park",
    primaryColor: '#241F20',
    secondaryColor: '#41B6E6',
    badgeBg: 'bg-zinc-900',
    badgeBorder: 'border-sky-400/50',
    textColor: 'text-zinc-200',
    accentGlow: 'shadow-[0_0_24px_rgba(65,182,230,0.3)]',
  },
  NFO: {
    code: 'NFO',
    name: 'Nottingham Forest',
    shortName: 'Forest',
    stadium: 'City Ground',
    primaryColor: '#DD0000',
    secondaryColor: '#FFFFFF',
    badgeBg: 'bg-red-600',
    badgeBorder: 'border-red-400/50',
    textColor: 'text-red-400',
    accentGlow: 'shadow-[0_0_24px_rgba(221,0,0,0.3)]',
  },
  SOU: {
    code: 'SOU',
    name: 'Southampton',
    shortName: 'Saints',
    stadium: "St Mary's Stadium",
    primaryColor: '#D71920',
    secondaryColor: '#130C0E',
    badgeBg: 'bg-red-600',
    badgeBorder: 'border-red-400/50',
    textColor: 'text-red-400',
    accentGlow: 'shadow-[0_0_24px_rgba(215,25,32,0.3)]',
  },
  TOT: {
    code: 'TOT',
    name: 'Tottenham Hotspur',
    shortName: 'Spurs',
    stadium: 'Tottenham Hotspur Stadium',
    primaryColor: '#132257',
    secondaryColor: '#FFFFFF',
    badgeBg: 'bg-indigo-900',
    badgeBorder: 'border-indigo-400/50',
    textColor: 'text-indigo-300',
    accentGlow: 'shadow-[0_0_24px_rgba(19,34,87,0.35)]',
  },
  WHU: {
    code: 'WHU',
    name: 'West Ham United',
    shortName: 'Hammers',
    stadium: 'London Stadium',
    primaryColor: '#7A263A',
    secondaryColor: '#1BB1E7',
    badgeBg: 'bg-[#7A263A]',
    badgeBorder: 'border-sky-400/50',
    textColor: 'text-rose-300',
    accentGlow: 'shadow-[0_0_24px_rgba(122,38,58,0.35)]',
  },
  WOL: {
    code: 'WOL',
    name: 'Wolverhampton Wanderers',
    shortName: 'Wolves',
    stadium: 'Molineux Stadium',
    primaryColor: '#FDB913',
    secondaryColor: '#231F20',
    badgeBg: 'bg-amber-500',
    badgeBorder: 'border-amber-300/60',
    textColor: 'text-amber-400',
    accentGlow: 'shadow-[0_0_24px_rgba(253,185,19,0.35)]',
  },
};

export function getClubBranding(identifier?: string): ClubBranding {
  if (!identifier) {
    return {
      code: 'EPL',
      name: 'Premier League',
      shortName: 'League',
      stadium: 'Premier League venue',
      primaryColor: '#1B4332',
      secondaryColor: '#FAFAF7',
      badgeBg: 'bg-turf-deep',
      badgeBorder: 'border-chalk-line',
      textColor: 'text-chalk',
      accentGlow: '',
    };
  }

  const clean = identifier.trim();
  const upper = clean.toUpperCase();

  if (CLUB_BRANDING[upper]) {
    return CLUB_BRANDING[upper];
  }

  const found = Object.values(CLUB_BRANDING).find(
    (c) =>
      c.name.toLowerCase() === clean.toLowerCase() ||
      c.shortName.toLowerCase() === clean.toLowerCase() ||
      c.code.toLowerCase() === clean.toLowerCase()
  );

  if (found) {
    return found;
  }

  return {
    code: clean.slice(0, 3).toUpperCase(),
    name: clean,
    shortName: clean,
    stadium: 'Premier League venue',
    primaryColor: '#1B4332',
    secondaryColor: '#FAFAF7',
    badgeBg: 'bg-turf-deep',
    badgeBorder: 'border-chalk-line',
    textColor: 'text-chalk',
    accentGlow: '',
  };
}

/**
 * Derives a visually authentic last 5 matches form guide (W, D, L)
 * matching the team's rolling form points (out of 15).
 */
export function deriveFormGuide(points: number): ('W' | 'D' | 'L')[] {
  const pts = Math.max(0, Math.min(15, Math.round(points)));
  if (pts >= 13) return ['W', 'W', 'W', 'W', 'D'];
  if (pts >= 11) return ['W', 'W', 'D', 'W', 'D'];
  if (pts >= 9)  return ['W', 'W', 'D', 'L', 'W'];
  if (pts >= 7)  return ['W', 'D', 'L', 'W', 'D'];
  if (pts >= 5)  return ['D', 'L', 'W', 'D', 'L'];
  if (pts >= 3)  return ['L', 'D', 'L', 'D', 'D'];
  if (pts >= 1)  return ['L', 'L', 'D', 'L', 'L'];
  return ['L', 'L', 'L', 'L', 'L'];
}
