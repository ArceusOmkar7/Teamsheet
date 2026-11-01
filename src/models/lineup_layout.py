"""Select and place an XI in compatible, strictly earlier FotMob lineup slots.

Starting probabilities choose players within a recent shape; the shape is not learned.
Coordinates are relative to one team's half, from goalkeeper towards opposition.
"""
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment


def position_label(row):
    """FotMob formation position IDs distinguish central slots from each flank."""
    if pd.isna(row.position_id):
        return None
    code = int(row.position_id)
    positions = {11: "GK", 31: "RWB", 32: "RB", 33: "CB", 34: "CB", 35: "CB", 36: "CB", 37: "CB",
                 38: "LB", 39: "LWB", 51: "RWB", 52: "RWB", 55: "LWB", 58: "LWB", 59: "LWB",
                 63: "CM", 64: "DM", 65: "DM", 66: "DM", 67: "CM", 71: "RWB", 73: "CM", 74: "CM",
                 75: "CM", 76: "CM", 77: "CM", 79: "LWB", 82: "RW", 83: "RW", 84: "AM", 85: "AM",
                 86: "AM", 87: "LW", 88: "LW", 94: "AM", 95: "AM", 96: "AM", 103: "RW", 104: "ST",
                 105: "ST", 106: "ST", 107: "LW", 114: "ST", 115: "ST", 116: "ST"}
    if code in {62, 68, 72, 78}:
        right = code in {62, 72}
        return ("RWB" if right else "LWB") if row.usual_position_id == 1 else ("RM" if right else "LM")
    return positions.get(code)


def position_lineup(selected, events, team_id, as_of, choose=False):
    """Position eleven, or choose eleven from a scored pool when ``choose=True``."""
    out = selected.copy()
    for key in ["position", "position_as_of", "lineup_position"]:
        out[key] = None
    out["pitch_x"], out["pitch_y"] = np.nan, np.nan
    context = {"status": "unavailable", "formation": None, "source_date": None, "source_match_id": None,
               "note": "No complete recent formation with compatible recorded positions for this selected XI; the pitch is withheld."}
    required = {"position_id", "usual_position_id", "layout_x", "layout_y", "formation"}
    if not required.issubset(events.columns):
        return out, context
    cutoff = pd.Timestamp(as_of).strftime("%Y-%m-%d")
    earliest = (pd.Timestamp(cutoff) - pd.Timedelta(days=200)).strftime("%Y-%m-%d")
    past = events[events.date.lt(cutoff) & events.date.ge(earliest) & events.role.eq("starter")].copy()
    past["position"] = [position_label(row) for row in past.itertuples()]
    past = past.sort_values(["date", "match_id"], ascending=False)
    histories = {int(pid): group.head(10) for pid, group in past[past.person_id.isin(out.person_id)].groupby("person_id")}
    now = pd.Timestamp.now(tz="UTC")
    known_at = now if cutoff >= now.strftime("%Y-%m-%d") else pd.Timestamp(cutoff, tz="UTC")
    listed = {}
    for player in out.itertuples():
        stamp = pd.to_datetime(getattr(player, "position_options_as_of", None), utc=True, errors="coerce")
        if pd.notna(stamp) and stamp <= known_at and known_at - stamp <= pd.Timedelta(days=7):
            options = str(getattr(player, "position_options", "")).split(",")
            listed[int(player.person_id)] = {{"CDM": "DM", "CAM": "AM"}.get(role.strip(), role.strip()) for role in options}
    for idx, player in out.iterrows():
        history = histories.get(int(player.person_id))
        if history is not None and not history.empty:
            latest = history.iloc[0]
            out.loc[idx, ["position", "position_as_of"]] = [latest.position, latest.date]
        elif listed.get(int(player.person_id)):
            out.loc[idx, ["position", "position_as_of"]] = [str(player.position_options).split(",")[0], player.position_options_as_of]
    if len(out) < 11 or out.person_id.nunique() != len(out) or (not choose and len(out) != 11):
        context["note"] = "A complete eleven is required for a formation diagram; the pitch is withheld."
        return out, context
    team = past[past.team_id.eq(team_id)]
    recent = team[["date", "match_id"]].drop_duplicates().head(5)
    by_match = dict(tuple(team.groupby("match_id")))
    for match in recent.itertuples(index=False):
        slots = by_match[match.match_id].sort_values(["layout_x", "layout_y"]).reset_index(drop=True)
        formation = slots.formation.dropna().unique()
        if len(slots) != 11 or len(formation) != 1 or slots.position.isna().any():
            continue
        parts = str(formation[0]).split("-")
        if not all(part.isdigit() for part in parts) or sum(map(int, parts)) != 10:
            continue
        if slots.position.eq("GK").sum() != 1 or not slots.layout_x.between(0, 1).all() or not slots.layout_y.between(0, 1).all():
            continue
        if slots.duplicated(["layout_x", "layout_y"]).any():
            continue
        costs = np.full((len(out), 11), 1e6)
        for i, player in enumerate(out.itertuples()):
            history = histories.get(int(player.person_id))
            for j, slot in enumerate(slots.itertuples()):
                compatible = history[history.position.eq(slot.position)] if history is not None else pd.DataFrame()
                roster_compatible = slot.position in listed.get(int(player.person_id), set())
                if compatible.empty and not roster_compatible:
                    continue
                fit = 1.  # Dated squad-listed role when there is no recent start in that position.
                if not compatible.empty:
                    distances = (compatible.layout_y - slot.layout_y).abs() + (compatible.layout_x - slot.layout_x).abs()
                    recency = np.arange(len(compatible)) * .02
                    fit = float((distances.fillna(1).to_numpy() + recency).min())
                costs[i, j] = -float(player.p_start) + fit * 1e-5 if choose else fit
                if not choose and int(player.person_id) == int(slot.person_id):
                    costs[i, j] -= 1
        players, positions = linear_sum_assignment(costs)
        if np.any(costs[players, positions] >= 1e6):
            continue
        for i, j in zip(players, positions):
            slot = slots.iloc[j]
            out.loc[out.index[i], ["lineup_position", "pitch_x", "pitch_y"]] = [slot.position, slot.layout_x, slot.layout_y]
        if choose:
            out = out.iloc[sorted(players)].copy()
        context.update(status="positioned", formation=str(formation[0]), source_date=match.date,
                       source_match_id=int(match.match_id),
                       note="Starting probabilities select players within compatible positions in a recent recorded formation; illustrative, not a confirmed or independently predicted formation.")
        return out, context
    return out, context
