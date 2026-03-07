import requests
import time
from config import HEADERS, BASE_URL, COMPETITIONS, SEASONS, SEASON_DATES,DB_PASSWORD, WINDOW_SIZES
from sqlalchemy import create_engine, text


def get_engine():
    return create_engine(f"mysql+mysqlconnector://root:{DB_PASSWORD}@127.0.0.1:3306/league_trends")

def api_get(endpoint:str,params:dict=None):
    url = f"{BASE_URL}/{endpoint}"
    response = requests.get(url, headers=HEADERS, params=params)
    response.raise_for_status()
    time.sleep(3.5)
    return response.json()

def get_matches(competition_code:str, season:int):
    endpoint = f"competitions/{competition_code}/matches"
    params = {"season": season}
    return api_get(endpoint, params)

def get_trends(competition_code:str,season:int,window:int=5,consider_side:bool=False):
    date_from = SEASON_DATES[season][0]
    date_to = SEASON_DATES[season][1]
    endpoint = "trends"
    params = {"competitions": competition_code, "dateFrom": date_from, "dateTo": date_to, "window": window}
    if consider_side:
        params["consider_side"] = ""
    return api_get(endpoint, params)    

def get_standings(competition_code:str, season:int, matchday:int):
    endpoint = f"competitions/{competition_code}/standings"
    params = {"season": season, "matchday": matchday}
    return api_get(endpoint, params)

def parse_match(match:dict):
    return{
        "match_id": match["id"],
        "competition_code": match["competition"]["code"],
        "season": int(match["season"]["startDate"][:4]),
        "matchday": match["matchday"],
        "utc_date": match["utcDate"],
        "winner": match["score"]["winner"],
        "home_team_id": match["homeTeam"]["id"],
        "away_team_id": match["awayTeam"]["id"],
        "home_score": match["score"]["fullTime"]["home"],
        "away_score": match["score"]["fullTime"]["away"]
    }


def parse_form(match: dict, window: int, consider_side: bool):
    rows = []
    for side in ["home", "away"]:
        t = match["trend"][side]
        rows.append({
            "match_id": match["id"],
            "team_id": t["team_id"],
            "side": side.upper(),
            "consider_side": consider_side,
            "window_size": window,
            "form_string": t["form"],
            "avg_points": t["avg_points"],
            "avg_goals_scored": t["avg_goals_scored"],
            "avg_goals_conceded": t["avg_goals_conceded"],
            "pct_wins": t["pct_wins"],
            "pct_draws": t["pct_draws"],
            "pct_losses": t["pct_losses"],
            "pct_o_25": t["pct_o_25"],
            "pct_bts": t["pct_bts"]
        })
    return rows

def parse_odds(match:dict):
    if not match["score"]["winner"]:
        return None
    h = match["odds"]["odds_1x2"]["home"]
    d = match["odds"]["odds_1x2"]["draw"]
    a = match["odds"]["odds_1x2"]["away"]
    o = 1/h + 1/d + 1/a
    n_home = (1/h)/o
    n_draw = (1/d)/o
    n_away = (1/a)/o
    probs = {"HOME": n_home, "DRAW": n_draw, "AWAY": n_away}
    f = max(probs, key=probs.get)
    winner = match["score"]["winner"][:4]
    u = 0 if winner == f else 1 
    gap = max(probs.values()) - sorted(probs.values())[1]
    upset_p= 1 - (probs[f])
    
    
    return {
        "match_id": match["id"],
        "odds_home_win":h,
        "odds_draw": d,
        "odds_away_win": a,
        "odds_btts": match["odds"]["btts"],
        "odds_over_25": match["odds"]["over_under"]["2.50"]["o"],
        "overround": o,
        "norm_prob_home": n_home,
        "norm_prob_draw": n_draw,
        "norm_prob_away": n_away,
        "favorite": f,
        "prob_gap": gap,
        "prob_upset_market": upset_p,
        "upset": u
    }

def parse_standings(response: dict, competition_code: str, season: int, matchday: int):
    rows = []
    total_table = next(s for s in response["standings"] if s["type"] == "TOTAL")
    for entry in total_table["table"]:
        rows.append({
            "competition_code": competition_code,
            "season": season,
            "matchday": matchday,
            "team_id": entry["team"]["id"],
            "position": entry["position"],
            "points": entry["points"],
            "goal_difference": entry["goalDifference"]
        })
    return rows

def insert_matches(matches: list[dict], engine):
    with engine.begin() as conn:
        for match in matches:
            conn.execute(text("""
                INSERT IGNORE INTO matches
                (match_id, competition_code, season, matchday, utc_date,
                 home_team_id, away_team_id, winner, home_score, away_score)
                VALUES
                (:match_id, :competition_code, :season, :matchday, :utc_date,
                 :home_team_id, :away_team_id, :winner, :home_score, :away_score)
            """), match)

def insert_odds(odds: list[dict], engine):
    with engine.begin() as conn:
        for row in odds:
            conn.execute(text("""
                INSERT IGNORE INTO odds
                (match_id, odds_home_win, odds_draw, odds_away_win, odds_over_25, odds_btts,
                 overround, norm_prob_home, norm_prob_draw, norm_prob_away,
                 favorite, prob_gap, prob_upset_market, upset)
                VALUES
                (:match_id, :odds_home_win, :odds_draw, :odds_away_win, :odds_over_25, :odds_btts,
                 :overround, :norm_prob_home, :norm_prob_draw, :norm_prob_away,
                 :favorite, :prob_gap, :prob_upset_market, :upset)
            """), row)

def insert_form(form: list[dict], engine):
    with engine.begin() as conn:
        for row in form:
            conn.execute(text("""
                INSERT IGNORE INTO form
                (match_id, team_id, side, consider_side, window_size, form_string,
                 avg_points, avg_goals_scored, avg_goals_conceded,
                 pct_wins, pct_draws, pct_losses, pct_o_25, pct_bts)
                VALUES
                (:match_id, :team_id, :side, :consider_side, :window_size, :form_string,
                 :avg_points, :avg_goals_scored, :avg_goals_conceded,
                 :pct_wins, :pct_draws, :pct_losses, :pct_o_25, :pct_bts)
            """), row)

def insert_standings(standings: list[dict], engine):
    with engine.begin() as conn:
        for row in standings:
            conn.execute(text("""
                INSERT IGNORE INTO standings
                (competition_code, season, matchday, team_id, position, points, goal_difference)
                VALUES
                (:competition_code, :season, :matchday, :team_id, :position, :points, :goal_difference)
            """), row)

engine = get_engine()
for comp in COMPETITIONS:
    for season in SEASONS:
        print(f"scraping {comp} for season {season}...")
        matches_response = get_matches(comp, season)
        matches = [parse_match(m) for m in matches_response["matches"]]
        insert_matches(matches, engine)
        matchdays = set(m["matchday"] for m in matches)
        for matchday in sorted(matchdays):
            standings_response = get_standings(comp, season, matchday)
            standings = parse_standings(standings_response, comp, season, matchday)
            insert_standings(standings, engine)

        for window in WINDOW_SIZES:
            for consider_side in [True, False]:
                trends_response = get_trends(comp, season, window, consider_side)
                for match in trends_response["trends"]:
                    odds = parse_odds(match)
                    if odds:
                        insert_odds([odds], engine)
                    form = parse_form(match, window, consider_side)
                    insert_form(form, engine)