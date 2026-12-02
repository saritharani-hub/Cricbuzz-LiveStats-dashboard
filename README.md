# 🏏 Cricbuzz LiveStats – Real-Time Cricket Insights

## Project Overview

Cricbuzz LiveStats is a cricket analytics dashboard developed using Python, Streamlit, and MySQL.

The application stores and displays cricket match information, player statistics, batting and bowling scorecards, and SQL-based cricket analytics.

It also provides CRUD operations to manage player profile records.

**Note:** Match and scorecard information displayed in the dashboard comes from the MySQL database. Live score refresh depends on a working Cricbuzz API connection and available API quota.

## Features

### 1. Live Scores
- View stored cricket matches.
- View match and series information.
- View venue details.
- View batting scorecards.
- View bowling scorecards.
- View partnership information.
- Display match dates in a readable format.

### 2. Player Statistics
- Search players by name.
- View player profile information.
- View batting career statistics.
- View bowling career statistics.
- View match-wise performance.

### 3. SQL Analytics
- Top run scorers.
- Top wicket takers.
- Highest individual scores.
- Best bowling figures.
- Matches by format and state.
- Team, venue, and series information.
- Player and bowling performance analysis.

### 4. CRUD Operations
- View player records.
- Add new players.
- Update player information.
- Delete player profiles.

## Technologies Used

- Python
- Streamlit
- MySQL
- SQL
- Cricbuzz API
- Requests
- Python MySQL Connector

## Database

**Database name:** `cricbuzz_db`

Main database tables include:

- matches
- players
- match_batting
- match_bowling
- partnerships
- teams
- venues
- series
- series_archive

## Project Structure

```text
cricbuzz/
│
├── app.py
├── api.py
├── db_connection.py
├── .env
├── .gitignore
│
├── extract_data.py
├── extract_players.py
├── import_historical_data.py
├── insert_data.py
├── insert_players.py
├── insert_batting_stats.py
├── insert_bowling_stats.py
├── insert_scorecards.py
├── insert_historical_matches.py
├── insert_historical_scorecards.py
├── insert_series_archive.py
├── update_venues.py
│
├── check_archive.py
├── check_missing_partnerships.py
├── debug_historical_scorecard.py
├── debug_partnerships.py
│
├── test_api.py
├── test_db.py
├── test_db_connection.py
├── test_dashboard_connection.py
├── test_historical_matches.py
├── test_player_api.py
├── test_player_stats.py
├── test_scorecard_api.py
├── test_series_archive.py
├── test_series_matches.py
├── test_streamlit.py
├── test_venue_api.py
│
└── pages_backup/
```

## Installation and Setup

### Step 1: Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd cricbuzz
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

### Step 3: Activate the environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 4: Install dependencies

```bash
pip install streamlit mysql-connector-python requests python-dotenv
```

### Step 5: Configure environment variables

Create a `.env` file in the project folder:

```env
RAPIDAPI_KEY=YOUR_API_KEY
RAPIDAPI_HOST=YOUR_API_HOST
```

Use your own API credentials. Never publish API keys or passwords on GitHub.

### Step 6: Configure MySQL

Create the MySQL database:

```sql
CREATE DATABASE cricbuzz_db;
```

Configure the database connection in `db_connection.py` using your own MySQL credentials.

Make sure the required database tables and data are available before running the dashboard.

### Step 7: Run the application

```bash
python -m streamlit run app.py
```

Open the local Streamlit URL shown in your terminal, usually:

```text
http://localhost:8501
```

## Application Sections

1. Live Scores
2. Player Stats
3. SQL Analytics
4. CRUD Operations

## Future Enhancements

- Improve live score updates.
- Add more player performance visualizations.
- Add advanced cricket analytics.
- Improve dashboard filtering and reporting.
- Expand historical match analysis.

---

## Dashboard Screenshots

### 1. Live Scores
Displays match details, series information, venue details, and scorecards.

### 2. Player Statistics
Displays player profiles, batting statistics, and bowling statistics.

### 3. SQL Analytics
Provides cricket analytics using SQL queries from the MySQL database.

### 4. CRUD Operations
Allows users to view, add, update, and delete player profile records.

Developed as a Python, Streamlit, and MySQL cricket analytics project.

---

**Cricbuzz LiveStats – Real-Time Cricket Insights**
