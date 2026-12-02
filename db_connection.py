
import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

# Load .env from the same folder as this Python file.
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_PATH, override=True)


def get_connection():
    password = os.getenv("MYSQL_PASSWORD")

    if password is None:
        raise ValueError(
            f"MYSQL_PASSWORD was not found in {ENV_PATH}. "
            "Check your .env file."
        )

    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=password,
        database="cricbuzz_db"
    )
