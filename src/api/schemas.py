from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field

class CustomPredictionRequest(BaseModel):
    home_team: str = Field(..., description="Home team name or 3-letter code (e.g. Arsenal or ARS)")
    away_team: str = Field(..., description="Away team name or 3-letter code (e.g. Chelsea or CHE)")
    horizon: str = Field("pre_lineup", description="Prediction horizon: 'pre_lineup' or 'confirmed_lineup'")

class MatchIdPredictionRequest(BaseModel):
    match_id: str = Field(..., description="Match ID from dataset (e.g. 2024_SOU_VS_ARS)")
    horizon: str = Field("pre_lineup", description="Prediction horizon: 'pre_lineup' or 'confirmed_lineup'")

class TeamItem(BaseModel):
    code: str
    name: str
    is_active: bool = True
    status: str = "Active (Premier League)"
    last_season: str = "2026-2027"
    is_promoted: bool = False

class FixtureSummary(BaseModel):
    match_id: str
    season: str
    matchweek: int
    date: str
    home_team_code: str
    home_team_name: str
    away_team_code: str
    away_team_name: str
    home_goals: Optional[int] = None
    away_goals: Optional[int] = None
    home_xg: Optional[float] = None
    away_xg: Optional[float] = None
    venue: Optional[str] = None
    status: Optional[str] = None
    result_label: Optional[str] = None

class PlayerProjection(BaseModel):
    player_id: Any
    name: str
    role: str
    position: Optional[str] = None
    position_as_of: Optional[str] = None
    lineup_position: Optional[str] = None
    pitch_x: Optional[float] = Field(None, ge=0, le=1)
    pitch_y: Optional[float] = Field(None, ge=0, le=1)
    expected_minutes: int
    starting_probability_pct: Optional[float] = None
    appearance_probability_pct: Optional[float] = None
    projected_fantasy_score: Optional[float] = None
    projected_impact_score: Optional[float] = None
    history_as_of: Optional[str] = None
    goal_involvement_pct: Optional[float] = None

class FixtureMetadata(BaseModel):
    match_id: str
    home_team_code: str
    away_team_code: str
    home_team_name: str
    away_team_name: str
    date: str
    matchweek: int
    venue: str
    horizon: str

class TacticalContext(BaseModel):
    home_elo: float
    away_elo: float
    elo_diff: float
    odds_elo_diff: Optional[float] = None
    sot_elo_diff: Optional[float] = None
    home_form_points: float
    away_form_points: float
    attack_vs_defense_home_edge: float
    attack_vs_defense_away_edge: float

class FairOdds(BaseModel):
    home: float
    draw: float
    away: float

class OutcomeProbabilities(BaseModel):
    home_win_pct: float
    draw_pct: float
    away_win_pct: float
    fair_odds: FairOdds
    expected_goal_diff: float
    over_2_5_pct: float
    under_2_5_pct: float
    match_model: Optional[str] = None

class MarketComparison(BaseModel):
    market_odds: Dict[str, float] = {}
    edges: Dict[str, float] = {}

class PredictionResponse(BaseModel):
    fixture: FixtureMetadata
    tactical_context: TacticalContext
    probabilities: OutcomeProbabilities
    market_comparison: MarketComparison
    players: Dict[str, List[PlayerProjection]]
    player_projection_warning: Optional[str] = None
    player_projection_note: Optional[str] = None
    player_eligibility: Dict[str, Any] = Field(default_factory=dict)
    relegation_warning: Optional[str] = None

class BenchmarkMetric(BaseModel):
    model_name: str
    display_name: str
    log_loss: Optional[float] = None
    brier_score: Optional[float] = None
    ece: Optional[float] = None
    accuracy_pct: Optional[float] = None
    macro_f1_pct: Optional[float] = None
    draw_recall_pct: Optional[float] = None
    draw_precision_pct: Optional[float] = None
    notes: Optional[str] = None

class SystemOverviewResponse(BaseModel):
    total_matches: int
    seasons: List[str]
    teams: List[TeamItem]
    model_benchmarks: List[BenchmarkMetric]
    features_count: Dict[str, int]

class FreezeFrameItem(BaseModel):
    id: str
    title: str
    match: str
    minute: int
    shooter: Dict[str, Any]
    goalkeeper: Dict[str, Any]
    distance_m: float
    angle_deg: float
    xg_tabular: float
    xg_freeze_frame: float
    pressure_defenders_count_3m: int
    defenders: List[Dict[str, Any]]
    teammates: List[Dict[str, Any]]
    tactical_analysis: str

class TacticalProfileResponse(BaseModel):
    team_code: str
    team_name: str
    attack: float
    defense: float
    transition_tempo: float
    compactness: float
    sprint_load: float
    set_piece_threat: float

class PipelineRunRequest(BaseModel):
    horizon: str = Field("pre_lineup", description="'pre_lineup' (T-24h) or 'confirmed_lineup' (T-60min)")
