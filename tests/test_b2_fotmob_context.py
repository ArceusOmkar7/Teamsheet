"""b2-20 FotMob context builders: causality and the stated rules, on toy data only."""

import numpy as np
import pandas as pd

from experiments import b2_fotmob_context as fc


def _matches():
    rows = []
    days = pd.date_range("2017-08-12", periods=8, freq="7D")
    for i, day in enumerate(days):
        home, away = (1, 2) if i % 2 == 0 else (2, 1)
        rows.append({"match_id": 100 + i, "season": 2017, "kickoff_utc": f"{day.date()}T15:00:00Z",
                     "home_team_id": home, "away_team_id": away,
                     "home_coach": "A" if home == 1 else ("B" if i < 5 else "C"),
                     "away_coach": "A" if away == 1 else ("B" if i < 5 else "C")})
    out = pd.DataFrame(rows)
    out["home_coach_id"] = out.home_coach.map({"A": 1, "B": 2, "C": 3})
    out["away_coach_id"] = out.away_coach.map({"A": 1, "B": 2, "C": 3})
    return out


def _form(matches, cup_day):
    """Each page lists a midweek cup match for club 1 on cup_day if it is before the page's kickoff."""
    pages = []
    for r in matches.itertuples():
        before = cup_day < r.kickoff_utc[:10]
        entry = [{"linkToMatch": "/x#900", "date": {"utcTime": f"{cup_day}T19:45:00Z"}}] if before else []
        form = [entry, []] if r.home_team_id == 1 else [[], entry]
        pages.append((r.match_id, form))
    return pages


def test_congestion_counts_only_matches_before_kickoff():
    m = _matches()
    sched = fc.schedule(m, _form(m, "2017-08-30"))
    c = fc.congestion(m, sched).set_index("match_id")
    # 2 Sep: club 1 played the cup match 3 days before; 26 Aug (before the cup match) is untouched.
    sep2 = m.match_id[m.kickoff_utc.str.startswith("2017-09-02")].iloc[0]
    side = "home" if m.set_index("match_id").loc[sep2, "home_team_id"] == 1 else "away"
    assert c.loc[sep2, f"{side}_rest_days"] == 3 and c.loc[sep2, f"{side}_nonleague_14d"] == 1
    aug26 = m.match_id[m.kickoff_utc.str.startswith("2017-08-26")].iloc[0]
    assert c.loc[aug26].filter(like="nonleague").sum() == 0
    assert c.loc[100].filter(like="rest").eq(fc.REST_CAP).all()  # no earlier match: capped


def test_manager_tenure_resets_on_a_new_coach_and_survives_a_missing_one():
    m = _matches()
    m.loc[m.match_id == 102, ["home_coach", "away_coach"]] = np.nan  # a match with no coach recorded
    t = fc.manager_tenure(m).set_index("match_id")
    club2 = lambda mid: t.loc[mid, "home_tenure" if m.set_index("match_id").loc[mid, "home_team_id"] == 2 else "away_tenure"]
    assert [club2(i) for i in range(100, 108)] == [0, 1, 2, 3, 4, 0, 1, 2]  # coach C from match 105


def test_xi_rating_uses_only_earlier_ratings():
    m = _matches()
    lineups = pd.DataFrame([{"match_id": mid, "team_id": team, "person_id": 10 * team + k, "role": "starter",
                             "rating": 6.0 + 0.1 * k + 0.01 * (mid - 100)}
                            for mid in m.match_id for team in (1, 2) for k in range(11)])
    base = fc.xi_rating(m, lineups).set_index("match_id")
    changed = lineups.copy()
    changed.loc[changed.match_id >= 105, "rating"] = 10.0
    after = fc.xi_rating(m, changed).set_index("match_id")
    assert np.allclose(base.loc[100:105].to_numpy(), after.loc[100:105].to_numpy(), equal_nan=True)
    assert not np.allclose(base.loc[106:].to_numpy(), after.loc[106:].to_numpy())
    assert base.loc[100].isna().all()  # first match: no earlier lineup or rating


def test_spelling_variants_and_one_match_stand_ins_do_not_reset_tenure():
    m = _matches()
    one = m.home_team_id.eq(1)
    m.loc[one & m.match_id.eq(102), "home_coach"] = "Á"            # same id, different spelling
    m.loc[one & m.match_id.eq(104), ["home_coach", "home_coach_id"]] = ["Stand-in", 9]
    t = fc.manager_tenure(m).set_index("match_id")
    club1 = lambda mid: t.loc[mid, "home_tenure" if m.set_index("match_id").loc[mid, "home_team_id"] == 1 else "away_tenure"]
    assert [club1(i) for i in range(100, 108)] == [0, 1, 2, 3, 0, 4, 5, 6]  # A resumes after the stand-in
