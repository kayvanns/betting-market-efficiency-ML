from dotenv import load_dotenv
import os

load_dotenv()

API_TOKEN = os.getenv("API_TOKEN")

BASE_URL = "https://api.football-data.org/v4"
HEADERS = {"X-Auth-Token": API_TOKEN}
DB_PASSWORD = os.getenv("DB_PASSWORD")

DB_ENGINE = f"mysql+mysqlconnector://root:{DB_PASSWORD}@127.0.0.1:3306/league_trends"

COMPETITIONS = {
    "PL":  "Premier League",
    "PD":  "La Liga",
    "BL1": "Bundesliga",
    "SA":  "Serie A",
    "FL1": "Ligue 1"
}

SEASONS = list(range(2014, 2024))
WINDOW_SIZES = [5]
SEASON_DATES = {
    2014: ("2014-08-01", "2015-05-31"),
    2015: ("2015-08-01", "2016-05-31"),
    2016: ("2016-08-01", "2017-05-31"),
    2017: ("2017-08-01", "2018-05-31"),
    2018: ("2018-08-01", "2019-05-31"),
    2019: ("2019-08-01", "2020-08-01"),  # extended due to COVID
    2020: ("2020-08-01", "2021-05-31"),
    2021: ("2021-08-01", "2022-05-31"),
    2022: ("2022-08-01", "2023-05-31"),
    2023: ("2023-08-01", "2024-05-31"),
}
