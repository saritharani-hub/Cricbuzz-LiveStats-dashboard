import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

url = f"https://{API_HOST}/series/v1/archives/international"

params = {
    "year": "2020"
}

response = requests.get(
    url,
    headers=headers,
    params=params,
    timeout=60
)

print("Status:", response.status_code)

data = response.json()

print("\nTop-level keys:")
print(data.keys())

print("\nFirst series object:")

groups = data.get("seriesMapProto", [])

if groups:
    series_list = groups[0].get("series", [])

    if series_list:
        print(series_list[0])

        print("\nKeys in first series:")
        print(series_list[0].keys())
    else:
        print("No series found.")
else:
    print("No series groups found.")