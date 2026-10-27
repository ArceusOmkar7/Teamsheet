"""
src/features/squad_value.py
===========================
Point-in-time Transfermarkt squad market value per club, without look-ahead.

Inputs:  data/raw/transfermarkt/tm_club_seasons.csv, tm_squads.csv, tm_market_values.csv and
         tm_transfers.csv (src/data_collection/transfermarkt_fetcher.py).
Outputs: squad_values(queries) -> value_eur, n_players and n_valued for each (team_id, date).

Design decisions:
  - Transfermarkt club ids map to canonical team codes through an exact table, checked season by
    season against the validated results history; an unknown club or any disagreement raises.
  - A player belongs to a club on date d if a transfer moved him there strictly before d and no
    later move happened before d (loans and loan returns are ordinary transfer rows). Before his
    first recorded move he is at that move's origin club.
  - His value is the latest valuation dated strictly before d; players never valued add nothing
    and are counted in n_players but not n_valued. Nothing is imputed.
  - The player universe is everyone on an EPL squad page 2005/06-2026/27, so every player at an
    EPL club during those seasons is covered; transfer and value rows are not filtered by club.
  - Known gap: squad-page players contracted to a club's youth/reserve side (a separate
    Transfermarkt club id, e.g. "Arsenal U23") are not members. Checked 2026-10-27: 78-94% of
    squad-page players are matched per season, and the unmatched hold at most 0.6% of value.

Run: imported by experiments/b2_candidates.py; python -m src.features.squad_value prints a check.
"""

import numpy as np
import pandas as pd

from src.data_collection.transfermarkt_fetcher import RAW_TM_DIR

TM_CLUB_CODES = {
    11: "ARS", 22: "DER", 29: "EVE", 31: "LIV", 148: "TOT", 164: "BLB", 180: "SOU", 281: "MCI",
    289: "SUN", 337: "BIR", 350: "SHU", 355: "BOL", 358: "CHA", 379: "WHU", 399: "LEE", 405: "AVL",
    512: "STO", 543: "WOL", 603: "CAR", 631: "CHE", 641: "MID", 677: "IPS", 703: "NFO", 762: "NCA",
    873: "CRY", 931: "FUL", 984: "WBA", 985: "MUN", 989: "BOU", 990: "COV", 1003: "LEI", 1010: "WAT",
    1020: "POR", 1031: "LUT", 1032: "REA", 1039: "QPR", 1071: "WIG", 1110: "HUD", 1123: "NOR",
    1132: "BUR", 1148: "BRE", 1181: "BPL", 1237: "BHA", 2288: "SWA", 3008: "HUL",
}
CODE_TO_TM = {code: tm_id for tm_id, code in TM_CLUB_CODES.items()}


def season_label(year: int) -> str:
    return f"{year}-{year + 1}"


def validate_club_codes(club_seasons: pd.DataFrame, league_teams: dict) -> None:
    """league_teams: season label -> set of team codes from the results history."""
    unknown = set(club_seasons.tm_club_id) - set(TM_CLUB_CODES)
    if unknown:
        raise ValueError(f"Transfermarkt clubs without a team code: {sorted(unknown)}")
    for year, group in club_seasons.groupby("season"):
        label = season_label(year)
        if label in league_teams and set(group.tm_club_id.map(TM_CLUB_CODES)) != set(league_teams[label]):
            raise ValueError(f"{label}: Transfermarkt clubs disagree with the results history")


def build_spells(transfers: pd.DataFrame) -> pd.DataFrame:
    """(tm_player_id, tm_club_id, start, end): at the club from start until the next move."""
    t = transfers.copy()
    # Transfermarkt writes unknown parts as 00 ("2015-00-01", "0000-00-00"); such rows are dropped,
    # not given an invented date (24 of 62,649 rows on 2026-10-27, two after 2005).
    t["date"] = pd.to_datetime(t["date"], format="%Y-%m-%d", errors="coerce")
    t = t.dropna(subset=["date"])
    t = t.sort_values(["tm_player_id", "date"], kind="stable")
    t["end"] = t.groupby("tm_player_id")["date"].shift(-1).fillna(pd.Timestamp.max)
    spells = t[["tm_player_id", "to_club_id", "date", "end"]].rename(columns={"to_club_id": "tm_club_id", "date": "start"})
    first = t.groupby("tm_player_id").head(1)
    origin = pd.DataFrame({"tm_player_id": first.tm_player_id, "tm_club_id": first.from_club_id,
                           "start": pd.Timestamp.min, "end": first.date})
    out = pd.concat([origin, spells], ignore_index=True).dropna(subset=["tm_club_id"])
    out["tm_club_id"] = out.tm_club_id.astype(int)
    return out


class SquadValues:
    def __init__(self, raw_dir=RAW_TM_DIR):
        self.club_seasons = pd.read_csv(raw_dir / "tm_club_seasons.csv")
        self.squads = pd.read_csv(raw_dir / "tm_squads.csv")
        values = pd.read_csv(raw_dir / "tm_market_values.csv", parse_dates=["date"])
        self.values = values.sort_values("date")[["tm_player_id", "date", "value_eur"]]
        self.spells = build_spells(pd.read_csv(raw_dir / "tm_transfers.csv"))
        self._by_club = {club: grp for club, grp in self.spells.groupby("tm_club_id")}

    def members(self, tm_club_id: int, date: pd.Timestamp) -> np.ndarray:
        s = self._by_club.get(tm_club_id)
        if s is None:
            return np.array([], dtype=int)
        return s.loc[(s.start < date) & (s.end >= date), "tm_player_id"].unique()

    def squad_values(self, queries: pd.DataFrame) -> pd.DataFrame:
        """queries: columns team_id, date. Returns value_eur, n_players, n_valued per row."""
        rows = []
        for team, date in zip(queries.team_id, pd.to_datetime(queries.date)):
            ids = self.members(CODE_TO_TM[team], date)
            rows.append(pd.DataFrame({"q": len(rows), "tm_player_id": ids, "date": date}))
        members = pd.concat(rows, ignore_index=True).sort_values("date")
        priced = pd.merge_asof(members, self.values.rename(columns={"date": "value_date"}), left_on="date",
                               right_on="value_date", by="tm_player_id", allow_exact_matches=False, direction="backward")
        agg = priced.groupby("q").agg(value_eur=("value_eur", "sum"), n_players=("tm_player_id", "size"),
                                      n_valued=("value_eur", "count"))
        out = agg.reindex(range(len(queries)))
        out[["n_players", "n_valued"]] = out[["n_players", "n_valued"]].fillna(0).astype(int)
        out.index = queries.index
        return out

    def squad_page_coverage(self) -> pd.DataFrame:
        """Share of each season's squad-page players with a spell at that club during the season."""
        sp = self.squads.merge(self.spells, on=["tm_player_id", "tm_club_id"], how="left")
        start = pd.to_datetime(sp.season.astype(str) + "-07-01")
        sp["in_season"] = (sp.start < start + pd.DateOffset(years=1)) & (sp.end >= start)
        hit = sp.groupby(["season", "tm_club_id", "tm_player_id"]).in_season.any().reset_index()
        return hit.groupby("season").in_season.mean().rename("covered_share").to_frame()


if __name__ == "__main__":
    from src.data_collection.historical_backfill import OUT_DIR
    sv = SquadValues()
    history = pd.read_csv(OUT_DIR / "history.csv")
    validate_club_codes(sv.club_seasons, history.groupby("season").home_team_id.agg(set).to_dict())
    print("Club codes agree with the results history in every season.")
    print(sv.squad_page_coverage().round(3).T.to_string())
