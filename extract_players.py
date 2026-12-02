import os
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

url = f"https://{API_HOST}/stats/v1/player/trending"

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

response = requests.get(url, headers=headers, timeout=30)
response.raise_for_status()

data = response.json()

players = data.get("player", [])

print("Number of players:", len(players))
print("\nPlayer data:")

df = pd.DataFrame(players)

print(df)

print("\nColumns:")
print(df.columns.tolist())