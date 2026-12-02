import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

match_id = 40381
url = f"https://{API_HOST}/mcenter/v1/{match_id}/scard"

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

response = requests.get(url, headers=headers, timeout=30)

print("Status code:", response.status_code)

if response.status_code == 200:
    data = response.json()
    scorecards = data.get("scorecard", [])

    print("Scorecard retrieved successfully!")
    print("Number of innings:", len(scorecards))

    for innings in scorecards:
        print(
            "Innings:", innings.get("inningsid"),
            "| Team:", innings.get("batteamname"),
            "| Runs:", innings.get("score"),
            "| Wickets:", innings.get("wickets")
        )
else:
    print("API error:", response.text)
