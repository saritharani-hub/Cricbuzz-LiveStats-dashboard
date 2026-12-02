import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("RAPIDAPI_KEY")
API_HOST = os.getenv("RAPIDAPI_HOST")

url = f"https://{API_HOST}/series/v1/archives/international"

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

params = {
    "year": 2024
}
print("Testing 2024 Series Archive API...")
print("URL:", url)

try:
    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=60
    )

    print("Status code:", response.status_code)
    print("Final URL:", response.url)

    if response.status_code == 200:
        data = response.json()

        print("\n2024 series data received successfully!")
        print("\nTop-level keys:")

        if isinstance(data, dict):
            print(data.keys())

        print("\nData:")
        print(data)

    else:
        print("\nAPI ERROR:")
        print(response.text)

except requests.exceptions.Timeout:
    print("\nAPI request timed out.")

except Exception as e:
    print("\nERROR:")
    print(e)