import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

BASE_URL = f"https://{API_HOST}"


def get_headers():
    return {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }


def get_recent_matches():
    url = f"{BASE_URL}/matches/v1/recent"

    response = requests.get(
        url,
        headers=get_headers(),
        timeout=30
    )

    response.raise_for_status()

    return response.json()

from api import get_recent_matches

print("Testing Recent Matches API...")

try:
    data = get_recent_matches()

    print("API SUCCESS!")
    print("Response received successfully.")
    print(data)

except Exception as e:
    print("API ERROR:")
    print(e)