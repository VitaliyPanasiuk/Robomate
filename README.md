# Robomate - Airtable Report Generator

Automated weekly performance report generator from Airtable data.

## Features

- Fetches data from Airtable API
- Generates weekly performance reports in JSON, CSV, and Excel formats
- Organizes reports in date-range folders
- Docker support for easy deployment

## Setup

1. Clone the repository
2. Copy `.env.example` to `.env` and fill in your Airtable credentials:
   ```
   API_KEY=your_airtable_api_key_here
   BASE_ID=your_base_id_here
   TABLE_NAME=Requests
   ```

## Local Usage

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the script:
   ```bash
   python main.py
   ```

Reports will be saved in folders named `Weekly_Performance_YYYY-MM-DD_to_YYYY-MM-DD` in the current directory.

## Docker Usage

1. Build and run with Docker Compose:
   ```bash
   docker-compose up --build
   ```

2. Or build and run manually:
   ```bash
   docker build -t robomate .
   docker run --env-file .env -v $(pwd)/reports:/app/reports robomate
   ```

Reports will be saved in the `./reports` directory.

## Environment Variables

- `API_KEY` - Your Airtable API key (required)
- `BASE_ID` - Your Airtable base ID (required)
- `TABLE_NAME` - Table name to query (default: `Requests`)
- `REPORTS_DIR` - Directory to save reports (default: current directory)

## Output

The script generates:
- `Weekly_Performance.json` - Summary metrics in JSON format
- `Weekly_Performance_services.csv` - Service type statistics
- `Weekly_Performance.xlsx` - Complete Excel report with multiple sheets

All files are organized in date-range folders.
