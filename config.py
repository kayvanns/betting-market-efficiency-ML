from dotenv import load_dotenv
import os

load_dotenv()

API_TOKEN = os.getenv("API_TOKEN")
DB_PASSWORD = os.getenv("DB_PASSWORD")

BASE_URL = "https://api.football-data.org/v4"
HEADERS = {"X-Auth-Token": API_TOKEN}

DB_ENGINE = "mysql+mysqlconnector://root:123456@127.0.0.1:3306/league_trends"

COMPETITIONS = {
    "PL":  "Premier League",
    "PD":  "La Liga",
    "BL1": "Bundesliga",
    "SA":  "Serie A",
    "FL1": "Ligue 1"
}

SEASONS = list(range(2014, 2024))
