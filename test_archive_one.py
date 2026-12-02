
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

if not API_KEY or not API_HOST:
    print("ERROR: Check that your .env file contains RAPIDAPI_KEY and RAPIDAPI_HOST.")
else:
    url = f"https://{API_HOST}/series/v1/archives/international"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(
        url,
        headers=headers,
        params={"year": "2024"},
        timeout=30
    )

    print("Status code:", response.status_code)

    if response.status_code == 200:
        data = response.json()

        for group in data.get("seriesMapProto", []):
            for item in group.get("series", [])[:3]:
                print(
                    "ID:", item.get("id"),
                    "| Name:", item.get("name"),
                    "| Start:", item.get("startDt"),
                    "| End:", item.get("endDt")
                )
    else:
        print("API response:", response.text[:500])
import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

if not API_KEY or not API_HOST:
    print("ERROR: Check that your .env file contains RAPIDAPI_KEY and RAPIDAPI_HOST.")
else:
    url = f"https://{API_HOST}/series/v1/archives/international"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(
        url,
        headers=headers,
        params={"year": "2024"},
        timeout=30
    )

    print("Status code:", response.status_code)

    if response.status_code == 200:
        data = response.json()

        for group in data.get("seriesMapProto", []):
            for item in group.get("series", [])[:3]:
                print(
                    "ID:", item.get("id"),
                    "| Name:", item.get("name"),
                    "| Start:", item.get("startDt"),
                    "| End:", item.get("endDt")
                )
    else:
        print("API response:", response.text[:500])
