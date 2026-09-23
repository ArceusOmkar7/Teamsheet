import React, { useState, useEffect, useMemo } from 'react';
import type { Team, FreezeFrameItem, FeatureRecord, TacticalProfile, FeatureSummaryMap } from '../types';
import { fetchFreezeFrames, queryFeatures, fetchTeamTacticalProfile, fetchFeaturesSummary } from '../api';
import { FreezeFramePitch } from './FreezeFramePitch';
import { 
  Database, 
  Sliders, 
  Compass, 
  Download, 
  Search, 
  TrendingUp, 
  Loader2, 
  RefreshCw 
} from 'lucide-react';
import { getClubBranding } from '../utils/teamUtils';

interface DataExplorerViewProps {
  teams: Team[];
}

export const DataExplorerView: React.FC<DataExplorerViewProps> = ({ teams }) => {
  // 1. Data States
  const [freezeFrames, setFreezeFrames] = useState<FreezeFrameItem[]>([]);
  const [featureSummary, setFeatureSummary] = useState<FeatureSummaryMap | null>(null);
  const [records, setRecords] = useState<FeatureRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [queryLoading, setQueryLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // 2. Interactive Filter States (Sliders & Controls)
  const [selectedSeason, setSelectedSeason] = useState<string>('');
  const [maxMatchweek, setMaxMatchweek] = useState<number>(38);
  const [minMatchweek, setMinMatchweek] = useState<number>(1);
  const [minEloDiff, setMinEloDiff] = useState<number>(-400);
  const [maxEloDiff, setMaxEloDiff] = useState<number>(400);
  const [selectedResult, setSelectedResult] = useState<string>('');
  const [selectedTeam, setSelectedTeam] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>('');

  // 3. Radar Comparator States
  const [radarTeamA, setRadarTeamA] = useState<string>('ARS');
  const [radarTeamB, setRadarTeamB] = useState<string>('MCI');
  const [profileA, setProfileA] = useState<TacticalProfile | null>(null);
  const [profileB, setProfileB] = useState<TacticalProfile | null>(null);

  // 4. Scatter Plot States
  const [scatterX, setScatterX] = useState<keyof FeatureRecord>('elo_diff');
  const [scatterY, setScatterY] = useState<keyof FeatureRecord>('xg_diff_form_last_5');
  const [hoveredRecord, setHoveredRecord] = useState<FeatureRecord | null>(null);

  // Initial Data Fetch
  useEffect(() => {
    const initExplorer = async () => {
      setLoading(true);
      setError(null);
      try {
        const [ffs, sum, initialQuery] = await Promise.all([
          fetchFreezeFrames().catch(() => []),
          fetchFeaturesSummary().catch(() => null),
          queryFeatures({ limit: 100 }).catch(() => ({ count: 0, total_matched: 0, records: [] }))
        ]);
        setFreezeFrames(ffs);
        setFeatureSummary(sum);
        setRecords(initialQuery.records || []);
      } catch (err: any) {
        setError(err.message || 'Failed to initialize data explorer');
      } finally {
        setLoading(false);
      }
    };

    initExplorer();
  }, []);

  // Fetch Radar Profiles when clubs change
  useEffect(() => {
    if (radarTeamA) {
      fetchTeamTacticalProfile(radarTeamA).then(setProfileA).catch(() => null);
    }
  }, [radarTeamA]);

  useEffect(() => {
    if (radarTeamB) {
      fetchTeamTacticalProfile(radarTeamB).then(setProfileB).catch(() => null);
    }
  }, [radarTeamB]);

  // Reactive Query when filters change
  const applyFilters = async () => {
    setQueryLoading(true);
    try {
      const res = await queryFeatures({
        season: selectedSeason || undefined,
        min_matchweek: minMatchweek,
        max_matchweek: maxMatchweek,
        min_elo_diff: minEloDiff,
        max_elo_diff: maxEloDiff,
        result: selectedResult || undefined,
        team: selectedTeam || undefined,
        limit: 150
      });
      setRecords(res.records || []);
    } catch (err: any) {
      console.error('Filter query error:', err);
    } finally {
      setQueryLoading(false);
    }
  };

  // Filter local search
  const filteredRecords = useMemo(() => {
    if (!searchQuery.trim()) return records;
    const q = searchQuery.toLowerCase();
    return records.filter(r => 
      r.match_id.toLowerCase().includes(q) ||
      r.home_team_id.toLowerCase().includes(q) ||
      r.away_team_id.toLowerCase().includes(q)
    );
  }, [records, searchQuery]);

  // Export CSV Handler
  const handleExportCsv = () => {
    if (filteredRecords.length === 0) return;
    const headers = Object.keys(filteredRecords[0]).join(',');
    const rows = filteredRecords.map(r => Object.values(r).join(',')).join('\n');
    const blob = new Blob([`${headers}\n${rows}`], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `premier_intelligence_features_${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Radar Polygon math (6 vertices on 0 to 100 scale)
  const radarDimensions = [
    { key: 'attack', label: 'Attack Power' },
    { key: 'defense', label: 'Defensive Solidity' },
    { key: 'transition_tempo', label: 'Transition Pace' },
    { key: 'compactness', label: 'Block Compactness' },
    { key: 'sprint_load', label: 'Sprint Load (HSR)' },
    { key: 'set_piece_threat', label: 'Set-Piece Aggression' }
  ];

  const getRadarPoints = (profile: TacticalProfile | null, radius: number, cx: number, cy: number) => {
    if (!profile) return '';
    return radarDimensions.map((dim, i) => {
      const angle = (Math.PI * 2 / radarDimensions.length) * i - Math.PI / 2;
      const val = (profile as any)[dim.key] || 50;
      const r = (val / 100) * radius;
      const x = cx + r * Math.cos(angle);
      const y = cy + r * Math.sin(angle);
      return `${x},${y}`;
    }).join(' ');
  };

  if (loading) {
    return (
      <div className="flex h-96 items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="h-8 w-8 animate-spin text-[#E9C46A]" />
          <span className="text-sm font-semibold text-[#FAFAF7]/70">
            Initializing Tactical Data Explorer & Feature Engine...
          </span>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full space-y-8 pb-16">
      {/* Error Banner */}
      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-950/40 p-4 text-xs text-red-200">
          <strong>Error loading tactical data:</strong> {error}
        </div>
      )}

      {/* 1. HERO HEADER */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-[#E9C46A]">
              <Database className="h-4 w-4" />
              <span>PHASE 6 MULTIMODAL FEATURE STORE & DATA EXPLORER</span>
            </div>
            <h1 className="text-2xl font-bold text-[#FAFAF7] tracking-tight mt-1">
              Tactical & Spatial Feature Intelligence
            </h1>
            <p className="text-xs text-[#FAFAF7]/60 mt-1 max-w-2xl">
              Inspect engineered physical tracking coordinates, SoccerNet transition pacing, and StatsBomb 360 freeze frames across 2,320 Premier League matches with interactive multi-dimensional slicing.
            </p>
          </div>

          {/* Metric Badges */}
          <div className="flex flex-wrap gap-2">
            <div className="rounded-lg bg-[#10201C] px-3 py-2 border border-[#FAFAF7]/10 text-center">
              <div className="text-xs text-[#FAFAF7]/50 font-medium">Matches</div>
              <div className="text-base font-bold font-mono text-[#FAFAF7]">2,320</div>
            </div>
            <div className="rounded-lg bg-[#10201C] px-3 py-2 border border-[#FAFAF7]/10 text-center">
              <div className="text-xs text-[#FAFAF7]/50 font-medium">Features</div>
              <div className="text-base font-bold font-mono text-[#E9C46A]">
                {featureSummary ? Object.keys(featureSummary).length : 67}
              </div>
            </div>
            <div className="rounded-lg bg-[#10201C] px-3 py-2 border border-[#FAFAF7]/10 text-center">
              <div className="text-xs text-[#FAFAF7]/50 font-medium">Player Logs</div>
              <div className="text-base font-bold font-mono text-[#38BDF8]">55,174</div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. STATSBOMB 360 FREEZE-FRAME TACTICAL PITCH INSPECTOR */}
      {freezeFrames.length > 0 && (
        <section>
          <FreezeFramePitch events={freezeFrames} />
        </section>
      )}

      {/* 3. RADAR STYLE COMPARATOR */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#FAFAF7]/10 pb-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-[#E9C46A]">
              <Compass className="h-4 w-4" />
              <span>TACTICAL RADAR STYLE COMPARATOR</span>
            </div>
            <h2 className="text-lg font-bold text-[#FAFAF7] mt-0.5">
              Longitudinal Spatial & Dynamic Style Matchup
            </h2>
          </div>

          {/* Club Pickers */}
          <div className="flex items-center gap-3">
            <select
              value={radarTeamA}
              onChange={(e) => setRadarTeamA(e.target.value)}
              className="rounded-lg bg-[#10201C] border border-[#FAFAF7]/15 px-3 py-1.5 text-xs text-[#FAFAF7] font-semibold focus:outline-none focus:border-[#E9C46A]"
              aria-label="Select club A"
            >
              {teams.map(t => (
                <option key={t.code} value={t.code}>{t.name} ({t.code})</option>
              ))}
            </select>
            <span className="text-xs font-bold text-[#E9C46A]">vs</span>
            <select
              value={radarTeamB}
              onChange={(e) => setRadarTeamB(e.target.value)}
              className="rounded-lg bg-[#10201C] border border-[#FAFAF7]/15 px-3 py-1.5 text-xs text-[#FAFAF7] font-semibold focus:outline-none focus:border-[#E9C46A]"
              aria-label="Select club B"
            >
              {teams.map(t => (
                <option key={t.code} value={t.code}>{t.name} ({t.code})</option>
              ))}
            </select>
          </div>
        </div>

        {/* Radar Graphic & Numerical Breakdown */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
          {/* SVG Radar Chart */}
          <div className="lg:col-span-6 flex justify-center py-2 select-none">
            <svg viewBox="0 0 360 360" className="w-full max-w-[340px] aspect-square">
              {/* Concentric Grid Polygons (20, 40, 60, 80, 100) */}
              {[20, 40, 60, 80, 100].map(level => {
                const pts = radarDimensions.map((_, i) => {
                  const angle = (Math.PI * 2 / radarDimensions.length) * i - Math.PI / 2;
                  const r = (level / 100) * 120;
                  return `${180 + r * Math.cos(angle)},${180 + r * Math.sin(angle)}`;
                }).join(' ');
                return (
                  <polygon
                    key={level}
                    points={pts}
                    fill="none"
                    stroke="#FAFAF7"
                    strokeOpacity={level === 100 ? "0.2" : "0.08"}
                    strokeWidth="1"
                  />
                );
              })}

              {/* Axis Spokes */}
              {radarDimensions.map((dim, i) => {
                const angle = (Math.PI * 2 / radarDimensions.length) * i - Math.PI / 2;
                const x2 = 180 + 120 * Math.cos(angle);
                const y2 = 180 + 120 * Math.sin(angle);
                const lx = 180 + 145 * Math.cos(angle);
                const ly = 180 + 145 * Math.sin(angle);
                return (
                  <g key={dim.key}>
                    <line x1="180" y1="180" x2={x2} y2={y2} stroke="#FAFAF7" strokeOpacity="0.15" />
                    <text
                      x={lx}
                      y={ly + 4}
                      fill="#FAFAF7"
                      fillOpacity="0.75"
                      fontSize="9"
                      fontFamily="monospace"
                      textAnchor="middle"
                      className="font-medium"
                    >
                      {dim.label.split(' ')[0]}
                    </text>
                  </g>
                );
              })}

              {/* Club A Polygon (Gold #E9C46A) */}
              {profileA && (
                <polygon
                  points={getRadarPoints(profileA, 120, 180, 180)}
                  fill="#E9C46A"
                  fillOpacity="0.25"
                  stroke="#E9C46A"
                  strokeWidth="2"
                />
              )}

              {/* Club B Polygon (Cyan #38BDF8) */}
              {profileB && (
                <polygon
                  points={getRadarPoints(profileB, 120, 180, 180)}
                  fill="#38BDF8"
                  fillOpacity="0.25"
                  stroke="#38BDF8"
                  strokeWidth="2"
                />
              )}
            </svg>
          </div>

          {/* Tactical Dimension Comparisons */}
          <div className="lg:col-span-6 space-y-3">
            <div className="flex items-center justify-between text-xs pb-1 border-b border-[#FAFAF7]/10">
              <span className="font-semibold text-[#FAFAF7]/60">Tactical Metric</span>
              <div className="flex gap-4 font-mono font-bold text-xs">
                <span className="text-[#E9C46A]">{profileA?.team_name || radarTeamA}</span>
                <span className="text-[#FAFAF7]/30">|</span>
                <span className="text-[#38BDF8]">{profileB?.team_name || radarTeamB}</span>
              </div>
            </div>

            {radarDimensions.map(dim => {
              const valA = (profileA as any)?.[dim.key] || 50;
              const valB = (profileB as any)?.[dim.key] || 50;
              const diff = valA - valB;
              return (
                <div key={dim.key} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-[#FAFAF7]/80">{dim.label}</span>
                    <span className="font-mono text-xs">
                      <strong className="text-[#E9C46A]">{valA.toFixed(0)}</strong> vs <strong className="text-[#38BDF8]">{valB.toFixed(0)}</strong>
                      <span className={`ml-2 text-[10px] ${diff > 0 ? 'text-[#E9C46A]' : diff < 0 ? 'text-[#38BDF8]' : 'text-[#FAFAF7]/40'}`}>
                        ({diff > 0 ? `+${diff.toFixed(0)}` : diff.toFixed(0)})
                      </span>
                    </span>
                  </div>
                  {/* Differential Dual Progress Bar */}
                  <div className="h-1.5 w-full bg-[#10201C] rounded-full overflow-hidden flex">
                    <div className="bg-[#E9C46A] h-full" style={{ width: `${valA / 2}%` }} />
                    <div className="bg-[#38BDF8] h-full ml-auto" style={{ width: `${valB / 2}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* 4. INTERACTIVE SLIDER CONTROL PANEL & FILTER MATRIX */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#FAFAF7]/10 pb-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-[#E9C46A]">
              <Sliders className="h-4 w-4" />
              <span>DYNAMIC DATASET SLICING & SLIDERS</span>
            </div>
            <h2 className="text-lg font-bold text-[#FAFAF7] mt-0.5">
              Multi-Dimensional Filter Controls
            </h2>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={applyFilters}
              disabled={queryLoading}
              className="flex items-center gap-1.5 rounded-lg bg-[#1B4332] px-3.5 py-1.5 text-xs font-bold text-[#FAFAF7] hover:bg-[#20503c] transition-colors border border-[#FAFAF7]/15 disabled:opacity-50"
            >
              {queryLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <RefreshCw className="h-3.5 w-3.5" />}
              <span>Apply Filters</span>
            </button>
            <button
              type="button"
              onClick={handleExportCsv}
              className="flex items-center gap-1.5 rounded-lg bg-[#10201C] px-3.5 py-1.5 text-xs font-bold text-[#FAFAF7]/80 hover:text-[#FAFAF7] hover:bg-[#19312c] transition-colors border border-[#FAFAF7]/10"
            >
              <Download className="h-3.5 w-3.5" />
              <span>Export CSV</span>
            </button>
          </div>
        </div>

        {/* Sliders and Selectors Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
          {/* Matchweek Slider */}
          <div className="space-y-2 bg-[#10201C] p-3.5 rounded-lg border border-[#FAFAF7]/10">
            <div className="flex justify-between text-xs font-semibold">
              <span className="text-[#FAFAF7]/70">Matchweek</span>
              <span className="font-mono text-[#E9C46A]">GW {minMatchweek} - {maxMatchweek}</span>
            </div>
            <div className="flex gap-2 items-center">
              <input
                type="range"
                min="1"
                max={maxMatchweek}
                value={minMatchweek}
                onChange={(e) => setMinMatchweek(parseInt(e.target.value))}
                className="w-1/2 h-1.5 bg-[#1B4332] rounded-lg appearance-none cursor-pointer accent-[#E9C46A]"
                aria-label="Min Matchweek filter slider"
                title="Min Matchweek"
              />
              <input
                type="range"
                min={minMatchweek}
                max="38"
                value={maxMatchweek}
                onChange={(e) => setMaxMatchweek(parseInt(e.target.value))}
                className="w-1/2 h-1.5 bg-[#1B4332] rounded-lg appearance-none cursor-pointer accent-[#E9C46A]"
                aria-label="Max Matchweek filter slider"
                title="Max Matchweek"
              />
            </div>
            <div className="flex justify-between text-[10px] text-[#FAFAF7]/40 font-mono">
              <span>GW 1</span>
              <span>GW 19</span>
              <span>GW 38</span>
            </div>
          </div>

          {/* Elo Difference Slider */}
          <div className="space-y-2 bg-[#10201C] p-3.5 rounded-lg border border-[#FAFAF7]/10">
            <div className="flex justify-between text-xs font-semibold">
              <span className="text-[#FAFAF7]/70">Elo Diff Range</span>
              <span className="font-mono text-[#E9C46A]">{minEloDiff} to {maxEloDiff > 0 ? `+${maxEloDiff}` : maxEloDiff}</span>
            </div>
            <div className="flex gap-2 items-center">
              <input
                type="range"
                min="-350"
                max={maxEloDiff}
                step="25"
                value={minEloDiff}
                onChange={(e) => setMinEloDiff(parseInt(e.target.value))}
                className="w-1/2 h-1.5 bg-[#1B4332] rounded-lg appearance-none cursor-pointer accent-[#E9C46A]"
                aria-label="Min Elo difference slider"
                title="Min Elo"
              />
              <input
                type="range"
                min={minEloDiff}
                max="350"
                step="25"
                value={maxEloDiff}
                onChange={(e) => setMaxEloDiff(parseInt(e.target.value))}
                className="w-1/2 h-1.5 bg-[#1B4332] rounded-lg appearance-none cursor-pointer accent-[#E9C46A]"
                aria-label="Max Elo difference slider"
                title="Max Elo"
              />
            </div>
            <div className="flex justify-between text-[10px] text-[#FAFAF7]/40 font-mono">
              <span>-350 Underdog</span>
              <span>+350 Fav</span>
            </div>
          </div>

          {/* Club Dropdown */}
          <div className="space-y-1.5 bg-[#10201C] p-3.5 rounded-lg border border-[#FAFAF7]/10">
            <label className="text-xs font-semibold text-[#FAFAF7]/70 block">
              Club Filter
            </label>
            <select
              value={selectedTeam}
              onChange={(e) => setSelectedTeam(e.target.value)}
              className="w-full rounded-md bg-[#142723] border border-[#FAFAF7]/15 px-2.5 py-1.5 text-xs text-[#FAFAF7] font-medium focus:outline-none"
              aria-label="Select club"
            >
              <option value="">All 20 Clubs</option>
              {teams.map(t => (
                <option key={t.code} value={t.code}>{t.name} ({t.code})</option>
              ))}
            </select>
          </div>

          {/* Season Dropdown */}
          <div className="space-y-1.5 bg-[#10201C] p-3.5 rounded-lg border border-[#FAFAF7]/10">
            <label className="text-xs font-semibold text-[#FAFAF7]/70 block">
              Season
            </label>
            <select
              value={selectedSeason}
              onChange={(e) => setSelectedSeason(e.target.value)}
              className="w-full rounded-md bg-[#142723] border border-[#FAFAF7]/15 px-2.5 py-1.5 text-xs text-[#FAFAF7] font-medium focus:outline-none"
              aria-label="Select season"
            >
              <option value="">All Seasons (2020-2027)</option>
              <option value="2026-2027">2026-2027 (Live Season)</option>
              <option value="2025-2026">2025-2026 (Official Holdout)</option>
              <option value="2024-2025">2024-2025 (Validation)</option>
              <option value="2023-2024">2023-2024</option>
              <option value="2022-2023">2022-2023</option>
              <option value="2021-2022">2021-2022</option>
              <option value="2020-2021">2020-2021</option>
            </select>
          </div>

          {/* Outcome Filter Chips */}
          <div className="space-y-1.5 bg-[#10201C] p-3.5 rounded-lg border border-[#FAFAF7]/10">
            <span className="text-xs font-semibold text-[#FAFAF7]/70 block">
              Match Outcome
            </span>
            <div className="flex gap-1.5">
              {[
                { id: '', label: 'All' },
                { id: 'H', label: 'Home' },
                { id: 'D', label: 'Draw' },
                { id: 'A', label: 'Away' }
              ].map(opt => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setSelectedResult(opt.id)}
                  className={`flex-1 rounded py-1 text-xs font-semibold transition-colors ${
                    selectedResult === opt.id
                      ? 'bg-[#1B4332] text-[#FAFAF7] border border-[#FAFAF7]/20'
                      : 'bg-[#142723] text-[#FAFAF7]/60 hover:text-[#FAFAF7]'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* 5. INTERACTIVE FEATURE SCATTER PLOT */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#FAFAF7]/10 pb-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-[#E9C46A]">
              <TrendingUp className="h-4 w-4" />
              <span>FEATURE CORRELATION & RELATIONSHIP INSPECTOR</span>
            </div>
            <h2 className="text-lg font-bold text-[#FAFAF7] mt-0.5">
              Interactive 2D Feature Scatter Distribution
            </h2>
          </div>

          {/* Axis Selectors */}
          <div className="flex items-center gap-3 text-xs">
            <div className="flex items-center gap-1.5">
              <span className="text-[#FAFAF7]/60 font-medium">X-Axis:</span>
              <select
                value={scatterX}
                onChange={(e) => setScatterX(e.target.value as any)}
                className="rounded bg-[#10201C] border border-[#FAFAF7]/15 px-2 py-1 text-[#FAFAF7] text-xs font-mono"
              >
                <option value="elo_diff">Elo Difference</option>
                <option value="xg_diff_form_last_5">xG Diff (Last 5)</option>
                <option value="points_diff_last_5">Points Diff (Last 5)</option>
                <option value="tactical_transition_pace_diff">Transition Pace Diff</option>
                <option value="high_speed_running_diff">Sprint Load Diff (HSR)</option>
                <option value="late_game_intensity_ratio">Late Game Intensity Ratio</option>
                <option value="shot_box_congestion_edge">Shot Congestion Edge</option>
              </select>
            </div>

            <div className="flex items-center gap-1.5">
              <span className="text-[#FAFAF7]/60 font-medium">Y-Axis:</span>
              <select
                value={scatterY}
                onChange={(e) => setScatterY(e.target.value as any)}
                className="rounded bg-[#10201C] border border-[#FAFAF7]/15 px-2 py-1 text-[#FAFAF7] text-xs font-mono"
              >
                <option value="xg_diff_form_last_5">xG Diff (Last 5)</option>
                <option value="elo_diff">Elo Difference</option>
                <option value="points_diff_last_5">Points Diff (Last 5)</option>
                <option value="tactical_transition_pace_diff">Transition Pace Diff</option>
                <option value="defensive_compactness_home">Home Compactness (m²)</option>
                <option value="high_speed_running_diff">Sprint Load Diff</option>
                <option value="shot_box_congestion_edge">Shot Congestion Edge</option>
              </select>
            </div>
          </div>
        </div>

        {/* Scatter Canvas / SVG */}
        <div className="relative w-full aspect-[21/9] max-h-[380px] rounded-xl bg-[#10201C] border border-[#FAFAF7]/10 p-4 select-none">
          <svg viewBox="0 0 700 280" className="w-full h-full">
            {/* Grid Lines */}
            <line x1="50" y1="240" x2="680" y2="240" stroke="#FAFAF7" strokeOpacity="0.2" strokeWidth="1" />
            <line x1="50" y1="20" x2="50" y2="240" stroke="#FAFAF7" strokeOpacity="0.2" strokeWidth="1" />
            <line x1="50" y1="130" x2="680" y2="130" stroke="#FAFAF7" strokeOpacity="0.08" strokeDasharray="3 3" />
            <line x1="365" y1="20" x2="365" y2="240" stroke="#FAFAF7" strokeOpacity="0.08" strokeDasharray="3 3" />

            {/* Scatter Points */}
            {filteredRecords.map((r, i) => {
              const xVal = Number(r[scatterX] ?? 0);
              const yVal = Number(r[scatterY] ?? 0);

              // Normalize loosely for rendering
              const cx = 365 + Math.min(280, Math.max(-280, xVal * 0.8));
              const cy = 130 - Math.min(100, Math.max(-100, yVal * 25));

              const isHomeWin = r.result_label === 'H';
              const isDraw = r.result_label === 'D';
              const dotColor = isHomeWin ? '#10B981' : isDraw ? '#E9C46A' : '#EF4444';

              return (
                <circle
                  key={r.match_id || i}
                  cx={cx}
                  cy={cy}
                  r="4.5"
                  fill={dotColor}
                  fillOpacity="0.75"
                  stroke="#10201C"
                  strokeWidth="1"
                  className="cursor-pointer hover:r-7 transition-all"
                  onMouseEnter={() => setHoveredRecord(r)}
                />
              );
            })}
          </svg>

          {/* Hover Tooltip Overlay */}
          {hoveredRecord && (
            <div className="absolute top-4 right-4 bg-[#142723]/95 backdrop-blur-md p-3 rounded-lg border border-[#FAFAF7]/20 text-xs shadow-lg max-w-xs pointer-events-none">
              <div className="font-bold text-[#FAFAF7]">
                {hoveredRecord.home_team_id} vs {hoveredRecord.away_team_id} ({hoveredRecord.result_label || 'Finished'})
              </div>
              <div className="text-[11px] text-[#FAFAF7]/60 font-mono mt-0.5">
                {hoveredRecord.season} • GW {hoveredRecord.matchweek} • {hoveredRecord.date}
              </div>
              <div className="mt-2 space-y-0.5 text-[11px] font-mono">
                <div>{String(scatterX)}: <strong className="text-[#E9C46A]">{Number(hoveredRecord[scatterX]).toFixed(2)}</strong></div>
                <div>{String(scatterY)}: <strong className="text-[#38BDF8]">{Number(hoveredRecord[scatterY]).toFixed(2)}</strong></div>
                <div>Elo Diff: <strong>{hoveredRecord.elo_diff}</strong></div>
              </div>
            </div>
          )}

          {/* Legend */}
          <div className="absolute bottom-2 right-4 flex items-center gap-3 text-[10px] bg-[#10201C]/80 px-2.5 py-1 rounded border border-[#FAFAF7]/10">
            <span className="flex items-center gap-1 text-[#10B981]"><span className="h-2 w-2 rounded-full bg-[#10B981]" /> Home Win</span>
            <span className="flex items-center gap-1 text-[#E9C46A]"><span className="h-2 w-2 rounded-full bg-[#E9C46A]" /> Draw</span>
            <span className="flex items-center gap-1 text-[#EF4444]"><span className="h-2 w-2 rounded-full bg-[#EF4444]" /> Away Win</span>
          </div>
        </div>
      </section>

      {/* 6. HIGH-DENSITY DATASET TABLE */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold text-[#FAFAF7]">
              Engineered Match Feature Registry
            </h2>
            <div className="text-xs text-[#FAFAF7]/60">
              Showing {filteredRecords.length} filtered fixtures matching active criteria
            </div>
          </div>

          {/* Quick Search */}
          <div className="relative">
            <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-[#FAFAF7]/40" />
            <input
              type="text"
              placeholder="Search by club or match ID..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="rounded-lg bg-[#10201C] border border-[#FAFAF7]/15 pl-8 pr-3 py-1.5 text-xs text-[#FAFAF7] placeholder-[#FAFAF7]/30 focus:outline-none focus:border-[#E9C46A] w-64"
            />
          </div>
        </div>

        {/* Scrollable Table */}
        <div className="overflow-x-auto rounded-lg border border-[#FAFAF7]/10 bg-[#10201C]">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#142723] text-[10px] uppercase tracking-wider text-[#FAFAF7]/60 font-semibold border-b border-[#FAFAF7]/10">
              <tr>
                <th className="py-2.5 px-3">Date</th>
                <th className="py-2.5 px-3">Fixture</th>
                <th className="py-2.5 px-3">Score</th>
                <th className="py-2.5 px-3 text-right">Elo Diff</th>
                <th className="py-2.5 px-3 text-right">xG Diff (5)</th>
                <th className="py-2.5 px-3 text-right">Transition Tempo</th>
                <th className="py-2.5 px-3 text-right">Compactness (H/A)</th>
                <th className="py-2.5 px-3 text-right">HSR Diff (km)</th>
                <th className="py-2.5 px-3 text-right">Congestion Edge</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#FAFAF7]/5 font-mono text-[11px]">
              {filteredRecords.slice(0, 50).map((r) => {
                const homeBrand = getClubBranding(r.home_team_id);
                const awayBrand = getClubBranding(r.away_team_id);
                return (
                  <tr key={r.match_id} className="hover:bg-[#142723]/60 transition-colors">
                    <td className="py-2 px-3 text-[#FAFAF7]/60">{r.date}</td>
                    <td className="py-2 px-3 font-sans font-medium text-[#FAFAF7]">
                      <span className="inline-flex items-center gap-1.5">
                        <span className="inline-block w-2 h-2 rounded-full" style={{ backgroundColor: homeBrand.primaryColor }} />
                        <span className="font-bold">{r.home_team_id}</span>
                        <span className="text-[#FAFAF7]/40 text-[10px]">vs</span>
                        <span className="inline-block w-2 h-2 rounded-full" style={{ backgroundColor: awayBrand.primaryColor }} />
                        <span className="font-bold">{r.away_team_id}</span>
                      </span>
                    </td>
                    <td className="py-2 px-3">
                      <span className="rounded bg-[#1B4332] px-1.5 py-0.5 font-bold text-[#FAFAF7]">
                        {r.home_goals !== undefined && r.away_goals !== undefined ? `${r.home_goals} - ${r.away_goals}` : r.result_label}
                      </span>
                    </td>
                    <td className="py-2 px-3 text-right text-[#FAFAF7]">
                      {r.elo_diff ? (r.elo_diff > 0 ? `+${r.elo_diff}` : r.elo_diff) : '-'}
                    </td>
                    <td className="py-2 px-3 text-right text-[#E9C46A]">
                      {r.xg_diff_form_last_5 !== undefined ? Number(r.xg_diff_form_last_5).toFixed(2) : '-'}
                    </td>
                    <td className="py-2 px-3 text-right text-[#38BDF8]">
                      {r.tactical_transition_pace_diff !== undefined ? `${Number(r.tactical_transition_pace_diff).toFixed(1)}s` : '-'}
                    </td>
                    <td className="py-2 px-3 text-right text-[#FAFAF7]/80">
                      {r.defensive_compactness_home && r.defensive_compactness_away 
                        ? `${Math.round(r.defensive_compactness_home)} / ${Math.round(r.defensive_compactness_away)} m²` 
                        : '-'}
                    </td>
                    <td className="py-2 px-3 text-right text-[#FAFAF7]">
                      {r.high_speed_running_diff !== undefined ? `${Number(r.high_speed_running_diff).toFixed(2)}` : '-'}
                    </td>
                    <td className="py-2 px-3 text-right text-[#F59E0B]">
                      {r.shot_box_congestion_edge !== undefined ? Number(r.shot_box_congestion_edge).toFixed(2) : '-'}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
};
