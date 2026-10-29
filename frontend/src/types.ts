export interface Team {
  code: string;
  name: string;
  is_active?: boolean;
  status?: string;
  last_season?: string;
  is_promoted?: boolean;
}

export interface FixtureSummary {
  match_id: string;
  season: string;
  matchweek: number;
  date: string;
  home_team_code: string;
  home_team_name: string;
  away_team_code: string;
  away_team_name: string;
  home_goals?: number | null;
  away_goals?: number | null;
  home_xg?: number | null;
  away_xg?: number | null;
  venue?: string | null;
  status?: string | null;
  result_label?: string | null;
}

export interface PlayerProjection {
  player_id: string | number;
  name: string;
  role: string;
  expected_minutes: number;
  projected_fantasy_score: number;
  projected_impact_score?: number | null;
  history_as_of?: string | null;
  goal_involvement_pct: number;
}

export interface DataCoverage {
  checked_at_utc: string;
  latest_result_date?: string;
  status: string;
  processed_data_complete: boolean;
  processed_matches?: number;
  understat_results_not_in_processed?: number;
  understat_completed_matches?: number;
  football_data_results?: number;
  coverage_source?: 'verified_live_snapshot' | 'raw_understat_cache';
  source_captured_at_utc?: string;
  latest_source_result_date?: string;
  provisionally_finished_results?: number;
  results_awaiting_final_confirmation?: number;
  confirmed_results_not_processed?: number;
  quarantined_player_feature_rows?: number;
  source_gap_reason?: string;
  errors: string[];
  last_ingestion?: {
    started_at_utc: string;
    completed_at_utc: string | null;
    status: string;
    errors: string[];
  } | null;
}

export interface FixtureMetadata {
  match_id: string;
  home_team_code: string;
  away_team_code: string;
  home_team_name: string;
  away_team_name: string;
  date: string;
  matchweek: number;
  venue: string;
  horizon: "pre_lineup" | "confirmed_lineup" | string;
  kickoff_utc?: string | null;
}

export interface TacticalContext {
  home_elo: number;
  away_elo: number;
  elo_diff: number;
  odds_elo_diff?: number | null;
  home_form_points: number;
  away_form_points: number;
  attack_vs_defense_home_edge: number;
  attack_vs_defense_away_edge: number;
}

export interface FairOdds {
  home: number;
  draw: number;
  away: number;
}

export interface OutcomeProbabilities {
  home_win_pct: number;
  draw_pct: number;
  away_win_pct: number;
  fair_odds: FairOdds;
  expected_goal_diff: number;
  over_2_5_pct: number;
  under_2_5_pct: number;
  match_model?: string | null;
}

export interface MarketComparison {
  market_odds: Record<string, number>;
  edges: Record<string, number>;
}

export interface PredictionResult {
  fixture: FixtureMetadata;
  tactical_context: TacticalContext;
  probabilities: OutcomeProbabilities;
  market_comparison: MarketComparison;
  players: {
    home_players: PlayerProjection[];
    away_players: PlayerProjection[];
  };
  relegation_warning?: string | null;
  player_projection_warning?: string | null;
  player_projection_note?: string | null;
}

export interface BenchmarkMetric {
  model_name: string;
  display_name: string;
  log_loss?: number | null;
  brier_score?: number | null;
  ece?: number | null;
  accuracy_pct?: number | null;
  macro_f1_pct?: number | null;
  draw_recall_pct?: number | null;
  draw_precision_pct?: number | null;
  notes?: string | null;
}

export interface SystemOverview {
  total_matches: number;
  seasons: string[];
  teams: Team[];
  model_benchmarks: BenchmarkMetric[];
  features_count: {
    pre_lineup_features: number;
    conf_lineup_features: number;
    player_features: number;
    phase5d_features: number;
  };
}

export interface FreezeFramePlayer {
  name: string;
  team: string;
  role: string;
  x: number;
  y: number;
  dist_to_ball?: number;
}

export interface FreezeFrameItem {
  id: string;
  title: string;
  match: string;
  minute: number;
  shooter: FreezeFramePlayer;
  goalkeeper: FreezeFramePlayer;
  distance_m: number;
  angle_deg: number;
  xg_tabular: number;
  xg_freeze_frame: number;
  pressure_defenders_count_3m: number;
  defenders: FreezeFramePlayer[];
  teammates: FreezeFramePlayer[];
  tactical_analysis: string;
}

export interface TacticalProfile {
  team_code: string;
  team_name: string;
  attack: number;
  defense: number;
  transition_tempo: number;
  compactness: number;
  sprint_load: number;
  set_piece_threat: number;
}

export interface FeatureRecord {
  match_id: string;
  season: string;
  matchweek: number;
  date: string;
  home_team_id: string;
  away_team_id: string;
  home_goals?: number | null;
  away_goals?: number | null;
  result_label?: string | null;
  home_team_elo?: number | null;
  away_team_elo?: number | null;
  elo_diff?: number | null;
  xg_diff_form_last_5?: number | null;
  points_diff_last_5?: number | null;
  rest_days_diff?: number | null;
  tactical_transition_pace_diff?: number | null;
  defensive_compactness_home?: number | null;
  defensive_compactness_away?: number | null;
  high_speed_running_diff?: number | null;
  late_game_intensity_ratio?: number | null;
  shot_box_congestion_edge?: number | null;
}

export interface FeatureQueryResult {
  count: number;
  total_matched: number;
  records: FeatureRecord[];
}

export interface ScheduledPredictionSlate {
  run_id: string;
  timestamp: string;
  horizon: string;
  total_fixtures: number;
  predictions: PredictionResult[];
  warning?: string;
}
