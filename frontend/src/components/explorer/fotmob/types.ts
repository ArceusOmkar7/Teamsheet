/** Contracts of /api/explorer/fotmob. Every value comes from the FotMob tables; nothing here is derived client-side
 * except cumulative xG and percentages of values the API returns. */

export type TeamRef = { id: number; name: string | null; code: string | null };
export type Shot = {
  match_id: number; date: string; season: number; teamId: number; playerId: number | null; playerName: string | null;
  min: number; minAdded: number | null; period: string; x: number; y: number; expectedGoals: number | null;
  expectedGoalsOnTarget: number | null; outcome: Outcome; shotType: string; situation: string;
  isFromInsideBox: boolean; goalCrossedY: number | null; goalCrossedZ: number | null;
};
export type Outcome = 'Goal' | 'Saved' | 'Blocked' | 'Missed' | 'Post';
export type LineupPlayer = {
  match_id: number; team_id: number; side: 'home' | 'away'; person_id: number | null; name: string; role: string;
  position_id: number | null; shirt: string | null; rating: number | null; sub_in_minute: number | null;
  sub_out_minute: number | null; market_value: number | null; age: number | null; layout_x: number | null; layout_y: number | null;
};
export type MatchEvent = {
  match_id: number; minute: number; added: number | null; type: 'goal' | 'card'; card: string | null; side: 'home' | 'away';
  person_id: number | null; name: string | null; own_goal: boolean; home_score: number | null; away_score: number | null;
};
export type TeamStat = { period: string; group: string; key: string; title: string; home: string | number; away: string | number };
export type Side = TeamRef & {
  score: number; xg: number | null; formation: string | null; coach: { person_id: number | null; name: string } | null;
  starters: LineupPlayer[]; subs: LineupPlayer[];
};
export type MatchDetail = {
  match_id: number; season: number; season_label: string; kickoff_utc: string; coverage_level: string;
  home: Side; away: Side; events: MatchEvent[]; shots: Shot[]; team_stats: TeamStat[];
};
export type MatchRow = {
  match_id: number; season: number; date: string; kickoff_utc: string; coverage_level: string;
  home_team_id: number; home_team: string; home_code: string | null; home_score: number; home_xg: number | null;
  away_team_id: number; away_team: string; away_code: string | null; away_score: number; away_xg: number | null;
  home_coach: string | null; away_coach: string | null;
};
export type FmOptions = {
  seasons: { season: number; label: string; matches: number; with_shots: number }[];
  teams: { id: number; name: string; code: string | null }[];
  shot_seasons: number[];
  totals: { matches: number; shots: number; people: number };
  situations: string[]; shot_types: string[];
};
export type Spell = {
  person_id: number | null; name: string; team_id: number; team?: TeamRef; first_match: string; last_match: string;
  matches: number; wins: number; draws: number; losses: number; points: number; points_per_game: number;
};
export type PersonHit = { person_id: number; name: string; is_coach: boolean; position: string | null; appearances: number; last_match: string | null };
export type SeasonLine = {
  season: number; label: string; appearances: number; teams: TeamRef[]; rating: number | null; shots: number | null; xg: number | null;
  minutes: number | null; goals: number | null; assists: number | null; xa: number | null; chances_created: number | null;
  touches_opp_box: number | null; defensive_actions: number | null; recoveries: number | null; duels_won: number | null; saves: number | null;
};
export type Person = {
  person_id: number; name: string; is_coach: boolean; birth_date: string | null; height_cm: number | null;
  preferred_foot: string | null; country: string | null; position: string | null;
  career: { kind: string; team_id: number | null; team: string; start_date: string | null; end_date: string | null; appearances: string | number | null; goals: string | number | null }[];
  market_values: { date: string; value: number; lower_bound: number | null; upper_bound: number | null; currency: string; team_id: number | null }[];
  spells?: Spell[];
  seasons?: SeasonLine[];
  matches?: { match_id: number; date: string; season: number; team_id: number; opponent_id: number; home_team_id: number;
    home_score: number; away_score: number; minutes_played: number | null; goals: number | null; assists: number | null; rating_title: number | null }[];
  shots?: Shot[];
};
export type ShotSummary = { shots: number; goals: number; xg: number; on_target: number; by_situation: { situation: string; shots: number; goals: number; xg: number }[] };
export type TeamPage = {
  team: TeamRef; season: number; season_label: string; seasons: number[];
  matches: { match_id: number; date: string; venue: 'H' | 'A'; opponent: TeamRef; goals_for: number; goals_against: number; xg_for: number | null; xg_against: number | null; coach: string | null }[];
  shots_for: Shot[]; shots_against: Shot[]; summary_for: ShotSummary; summary_against: ShotSummary;
  squad: { person_id: number; name: string; appearances: number; minutes: number; goals: number; assists: number; rating: number | null; xg: number | null }[];
  coaches: Spell[];
};
export type ShotColumns = {
  season: number; matched: number; truncated: boolean; summary: ShotSummary;
  columns: { x: number[]; y: number[]; xg: (number | null)[]; goal_crossed_y: (number | null)[]; goal_crossed_z: (number | null)[];
    outcome: Outcome[]; situation: string[]; shot_type: string[];
    player_id: (number | null)[]; player: (string | null)[]; team_id: number[]; match_id: number[]; minute: number[] };
};

export const OUTCOMES: Outcome[] = ['Goal', 'Saved', 'Blocked', 'Post', 'Missed'];
export const SITUATION_LABELS: Record<string, string> = {
  RegularPlay: 'Open play', FastBreak: 'Fast break', FromCorner: 'From a corner', SetPiece: 'Set piece',
  FreeKick: 'Direct free kick', ThrowInSetPiece: 'From a throw-in', Penalty: 'Penalty', IndividualPlay: 'Individual play',
};
export const SHOT_TYPE_LABELS: Record<string, string> = { RightFoot: 'Right foot', LeftFoot: 'Left foot', Header: 'Header', OtherBodyParts: 'Other' };
export const SOURCE = 'FotMob match pages (shots and xG from 2020/21; line-ups, coaches and events from 2010/11).';
export const fmSeason = (s: number) => `${s}/${String(s + 1).slice(-2)}`;
export const minuteLabel = (min: number, added: number | null) => (added ? `${min}+${added}′` : `${min}′`);
