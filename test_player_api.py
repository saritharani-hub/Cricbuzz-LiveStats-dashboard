import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

url = f"https://{API_HOST}/stats/v1/player/trending"

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

print("Testing Player API...")
print("URL:", url)

try:
    response = requests.get(
        url,
        headers=headers,
        timeout=30
    )

    print("Status code:", response.status_code)
    print("Response:")

    if response.status_code == 200:
        print(response.json())
    else:
        print(response.text)

except Exception as e:
    print("API ERROR:")
    print(e)