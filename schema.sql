CREATE TABLE matches (
    match_id            INT,
    competition_id      INT,
    competition_code    VARCHAR(5),
    season              INT,
    matchday            INT,
    utc_date            DATETIME,
    home_team_id        INT,
    away_team_id        INT,
    winner              VARCHAR(9),
    home_goals          INT,
    away_goals          INT,
    PRIMARY KEY (match_id)
);

CREATE TABLE odds (
    match_id            INT,
    odds_home_win       FLOAT,
    odds_draw           FLOAT,
    odds_away_win       FLOAT,
    odds_over_25        FLOAT,
    odds_btts           FLOAT,
    overround           FLOAT,
    norm_prob_home      FLOAT,
    norm_prob_draw      FLOAT,
    norm_prob_away      FLOAT,
    favorite            VARCHAR(4),
    prob_gap            FLOAT,
    prob_upset_market   FLOAT,
    upset               INT,
    PRIMARY KEY (match_id),
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE TABLE form (
    match_id INT,
    team_id INT,
    side VARCHAR(4),
    consider_side BOOLEAN,
    window_size INT,
    form_string         VARCHAR(10),
    avg_points          FLOAT,
    avg_goals_scored    FLOAT,
    avg_goals_conceded  FLOAT,
    pct_wins            FLOAT,
    pct_draws           FLOAT,
    pct_losses          FLOAT,
    pct_o_25            FLOAT,
    pct_bts             FLOAT,
    PRIMARY KEY (match_id, side, consider_side,window_size),
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE TABLE standings (
    competition_code    VARCHAR(5),
    season              INT,
    matchday            INT,
    team_id             INT,
    position            INT,
    points              INT,
    goal_difference     INT,
    PRIMARY KEY (competition_code, season, matchday, team_id)
);
