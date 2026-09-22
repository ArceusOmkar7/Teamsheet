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
  goal_involvement_pct: number;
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
}

export interface TacticalContext {
  home_elo: number;
  away_elo: number;
  elo_diff: number;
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
