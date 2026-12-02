import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

venue_id = 12

url = f"https://{API_HOST}/venues/v1/{venue_id}"

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

print("Testing Venue API...")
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

        print("\nVenue information received successfully!")
        print("\nVenue data:")
        print(data)

    else:
        print("\nAPI ERROR:")
        print(response.text)

except requests.exceptions.Timeout:
    print("\nAPI request timed out.")

except Exception as e:
    print("\nERROR:")
    print(e)