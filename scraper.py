"""
Premier League Upset Predictor — Data Scraper (trends only)
============================================================
Endpoint: GET /v4/trends/?competitions=PL&dateFrom=...&dateTo=...&window=5&consider_side=true

Fetches each season twice (consider_side true + false), merges into
one flat CSV ready for EDA.

~18 total API calls — under 3 minutes on free tier.

Usage:
    export FOOTBALL_DATA_API_KEY=your_key_here
    pip install requests pandas
    python scraper.py
"""

import os
import time
import requests
import pandas as pd
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────

API_KEY  = os.getenv("FOOTBALL_DATA_API_KEY", "b06cce6a28784af3bbf28c276299623c")
HEADERS  = {"X-Auth-Token": API_KEY}

# Season date ranges — trends endpoint uses dateFrom/dateTo
SEASONS = {
    2019: ("2019-08-01", "2020-08-01"),
    2020: ("2020-09-01", "2021-06-01"),
    2021: ("2021-08-01", "2022-06-01"),
    2022: ("2022-08-01", "2023-06-01"),
    2023: ("2023-08-01", "2024-06-01"),
    2024: ("2024-08-01", "2025-06-01"),
}

WINDOW = 5   # rolling form window (last N matches)

DATA_DIR  = Path("data")
DATA_DIR.mkdir(exist_ok=True)
OUT_FILE  = DATA_DIR / "pl_upset_data.csv"

SLEEP = 7   # seconds between requests — free tier: 10 req/min


# ── HTTP helper ───────────────────────────────────────────────────────────────

def get(url: str) -> dict | None:
    """GET a fully-formed URL, handle rate limits, return JSON or None."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code == 429:
            print("  ⚠️  Rate limited — sleeping 65s...")
            time.sleep(65)
            resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code == 403:
            print(f"  ✗ 403 Forbidden — may be outside free tier")
            return None
        if resp.status_code != 200:
            print(f"  ✗ HTTP {resp.status_code}: {resp.text[:120]}")
            return None
        return resp.json()
    except requests.RequestException as e:
        print(f"  ✗ Request error: {e}")
        return None
    finally:
        time.sleep(SLEEP)


# ── Flattening ────────────────────────────────────────────────────────────────

def flatten_trend(trend: dict, side_adjusted: bool) -> dict:
    """
    Flatten one trend record to a dict.
    suffix _sa = side-adjusted (home team's home-only form, away team's away-only form)
    suffix _ov = overall form (last N regardless of venue)
    """
    sfx    = "_sa" if side_adjusted else "_ov"
    home_t = trend.get("trend", {}).get("home", {})
    away_t = trend.get("trend", {}).get("away", {})
    odds   = trend.get("odds", {})
    ox     = odds.get("odds_1x2", {})
    score  = trend.get("score", {})
    ft     = score.get("fullTime", {})

    row = {
        "match_id":       trend.get("id"),
        "utc_date":       trend.get("utcDate"),
        "matchday":       trend.get("matchday"),
        "home_team_id":   trend.get("homeTeam", {}).get("id"),
        "home_team_name": trend.get("homeTeam", {}).get("name"),
        "away_team_id":   trend.get("awayTeam", {}).get("id"),
        "away_team_name": trend.get("awayTeam", {}).get("name"),
        "winner":         score.get("winner"),       # HOME_TEAM / AWAY_TEAM / DRAW
        "home_goals":     ft.get("homeTeam"),
        "away_goals":     ft.get("awayTeam"),
        # Odds (same either way — only store once, from _sa pass)
        "odds_home_win":  ox.get("home"),
        "odds_draw":      ox.get("draw"),
        "odds_away_win":  ox.get("away"),
        "odds_over_25":   odds.get("over_under", {}).get("2.50", {}).get("o"),
        "odds_btts":      odds.get("btts"),
    }

    # Form stats — suffixed so both versions can live in same row
    for side, t in [("home", home_t), ("away", away_t)]:
        row.update({
            f"{side}_form{sfx}":         t.get("form"),               # "WWLWD"
            f"{side}_avg_pts{sfx}":      t.get("avg_points"),
            f"{side}_avg_scored{sfx}":   t.get("avg_goals_scored"),
            f"{side}_avg_conceded{sfx}": t.get("avg_goals_conceded"),
            f"{side}_pct_wins{sfx}":     t.get("pct_wins"),
            f"{side}_pct_losses{sfx}":   t.get("pct_losses"),
        })

    return row


# ── Main ──────────────────────────────────────────────────────────────────────

def scrape() -> pd.DataFrame:
    sa_rows, ov_rows = [], []

    for season, (date_from, date_to) in SEASONS.items():
        print(f"\n  Season {season}/{season+1}  ({date_from} → {date_to})")

        base = (
            f"https://api.football-data.org/v4/trends/"
            f"?competitions=PL"
            f"&dateFrom={date_from}"
            f"&dateTo={date_to}"
            f"&window={WINDOW}"
        )

        # # Side-adjusted: home form = home matches only, away form = away matches only
        # print(f"    consider_side=true  ...", end=" ", flush=True)
        # data = get(base + "&consider_side=true")
        # if data:
        #     finished = [t for t in data.get("trends", []) if t.get("status") == "finished"]
        #     print(f"{len(finished)} matches")
        #     sa_rows.extend(flatten_trend(t, side_adjusted=True) for t in finished)
        # else:
        #     print("FAILED")

        # Overall form: last N matches regardless of home/away
        print(f"    consider_side=false ...", end=" ", flush=True)
        data = get(base)
        if data:
            finished = [t for t in data.get("trends", []) if t.get("status") == "finished"]
            print(f"{len(finished)} matches")
            ov_rows.extend(flatten_trend(t, side_adjusted=False) for t in finished)
        else:
            print("FAILED")

    # Merge: _sa is base, join _ov form columns onto it
    # sa_df = pd.DataFrame(sa_rows).drop_duplicates("match_id")
    ov_df = pd.DataFrame(ov_rows).drop_duplicates("match_id")

    ov_form_cols = ["match_id"] + [c for c in ov_df.columns if c.endswith("_ov")]
    # df = sa_df.merge(ov_df[ov_form_cols], on="match_id", how="left")

    # ── Implied probabilities ─────────────────────────────────────────────────
    df["impl_prob_home"] = 1 / df["odds_home_win"]
    df["impl_prob_draw"] = 1 / df["odds_draw"]
    df["impl_prob_away"] = 1 / df["odds_away_win"]
    df["overround"]      = df["impl_prob_home"] + df["impl_prob_draw"] + df["impl_prob_away"]
    df["norm_prob_home"] = df["impl_prob_home"] / df["overround"]
    df["norm_prob_away"] = df["impl_prob_away"] / df["overround"]

    # ── Favorite + prob gap ───────────────────────────────────────────────────
    df["favorite"] = (df["norm_prob_home"] > df["norm_prob_away"]).map({True: "home", False: "away"})
    df["fav_prob"] = df.apply(lambda r: r["norm_prob_home"] if r["favorite"] == "home" else r["norm_prob_away"], axis=1)
    df["dog_prob"] = df.apply(lambda r: r["norm_prob_away"] if r["favorite"] == "home" else r["norm_prob_home"], axis=1)
    df["prob_gap"] = df["fav_prob"] - df["dog_prob"]

    # ── Upset label ───────────────────────────────────────────────────────────
    # 1 = favorite did NOT win  |  0 = favorite won
    def label(row):
        if pd.isna(row["winner"]) or pd.isna(row["favorite"]):
            return None
        fav_won = (
            (row["favorite"] == "home" and row["winner"] == "HOME_TEAM") or
            (row["favorite"] == "away" and row["winner"] == "AWAY_TEAM")
        )
        return 0 if fav_won else 1

    df["upset"] = df.apply(label, axis=1)

    # ── Form PPG from string ──────────────────────────────────────────────────
    def form_ppg(s):
        if not isinstance(s, str):
            return None
        pts  = {"W": 3, "D": 1, "L": 0}
        vals = [pts[c] for c in s if c in pts]
        return round(sum(vals) / len(vals), 3) if vals else None

    for sfx in ("_sa", "_ov"):
        df[f"home_form_ppg{sfx}"] = df[f"home_form{sfx}"].apply(form_ppg)
        df[f"away_form_ppg{sfx}"] = df[f"away_form{sfx}"].apply(form_ppg)
        df[f"form_ppg_gap{sfx}"]  = df[f"home_form_ppg{sfx}"] - df[f"away_form_ppg{sfx}"]

    # ── Season stage ──────────────────────────────────────────────────────────
    df["season_stage"] = pd.cut(
        df["matchday"].astype(float),
        bins=[0, 10, 28, 38],
        labels=["early", "mid", "late"]
    )

    # ── Drop rows missing odds or result ──────────────────────────────────────
    before = len(df)
    df = df.dropna(subset=["odds_home_win", "odds_away_win", "upset"])
    after  = len(df)

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"\n{'─'*55}")
    print(f"  Rows (with odds + result) : {after}  (dropped {before - after})")
    print(f"  Upset rate                : {df['upset'].mean():.1%}")
    print(f"  Upsets (upset=1)          : {int(df['upset'].sum())} / {after}")
    print(f"  prob_gap > 0.10           : {(df['prob_gap'] > 0.10).mean():.1%} of matches")
    print(f"  Avg overround             : {df['overround'].mean():.3f}")
    print(f"  Columns                   : {len(df.columns)}")
    print(f"{'─'*55}")

    df.to_csv(OUT_FILE, index=False)
    print(f"\n  ✅ Saved → {OUT_FILE}")
    return df


if __name__ == "__main__":
    if API_KEY == "YOUR_API_KEY_HERE":
        print("❌  export FOOTBALL_DATA_API_KEY=your_key_here")
        exit(1)

    print("=" * 55)
    print("  PL Upset Predictor — Scraper (trends only)")
    print("=" * 55)
    print(f"  Seasons : {list(SEASONS.keys())}")
    print(f"  Window  : last {WINDOW} matches")
    print(f"  Calls   : ~{len(SEASONS) * 2}  (~{len(SEASONS) * 2 * SLEEP // 60 + 1} min)")
    print("=" * 55)

    scrape()
    print("\n🏁 Done. Next: jupyter notebook → 01_eda.ipynb")