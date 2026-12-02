
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

url = f"https://{API_HOST}/series/v1/6725"

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

response = requests.get(url, headers=headers, timeout=30)

print("Status code:", response.status_code)

if response.status_code == 200:
    data = response.json()
    match_ids = set()

    for item in data.get("matchDetails", []):
        if not isinstance(item, dict):
            continue

        details = item.get("matchDetailsMap", item)

        for match in details.get("match", []):
            info = match.get("matchInfo", {})

            if info.get("matchId") is not None:
                match_ids.add(info["matchId"])
                print(
                    "Match ID:", info.get("matchId"),
                    "| Date:", info.get("startDate"),
                    "| Teams:",
                    info.get("team1", {}).get("teamName"),
                    "vs",
                    info.get("team2", {}).get("teamName"),
                    "| Status:", info.get("status")
                )

    print("Unique match IDs found:", len(match_ids))

else:
    print("API error:", response.text[:500])
