import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

PLAYER_ID = 9428

url = f"https://{API_HOST}/stats/v1/player/{PLAYER_ID}/bowling"

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

print("Testing Player Bowling API...")
print("URL:", url)

try:
    response = requests.get(
        url,
        headers=headers,
        timeout=60
    )

    print("Status code:", response.status_code)

    if response.status_code == 200:
        data = response.json()

        print("\nPlayer Bowling Statistics:")
        print(data)

    else:
        print("\nAPI ERROR:")
        print(response.text)

except Exception as e:
    print("\nREQUEST ERROR:")
    print(e)