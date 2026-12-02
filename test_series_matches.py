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

series_id = 6725

url = f"https://{API_HOST}/series/v1/{series_id}"

response = requests.get(
    url,
    headers=headers,
    timeout=60
)

print("Status code:", response.status_code)

if response.status_code == 200:

    data = response.json()

    print("Top-level keys:")
    print(data.keys())

    print("\nResponse preview:")
    print(data)

else:
    print("API Error:")
    print(response.text)