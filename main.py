import requests
import pandas as pd
import json
import os
import shutil
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

# --- Configuration ---
API_KEY = os.getenv('API_KEY')
BASE_ID = os.getenv('BASE_ID')
TABLE_NAME = os.getenv('TABLE_NAME', 'Requests')
ENDPOINT = f"https://api.airtable.com/v0/{BASE_ID}/{TABLE_NAME}"

if not API_KEY or not BASE_ID or not TABLE_NAME:
    raise ValueError("API_KEY, BASE_ID and TABLE_NAME must be set in .env file")

def fetch_airtable_data():
    headers = {"Authorization": f"Bearer {API_KEY}"}
    records = []
    offset = None
    while True:
        params = {"offset": offset} if offset else {}
        response = requests.get(ENDPOINT, headers=headers, params=params)
        if response.status_code != 200:
            print(f"Error fetching data: {response.text}")
            break
        data = response.json()
        records.extend(data.get('records', []))
        offset = data.get('offset')
        if not offset:
            break
    return records

def generate_excel_report():
    print("Fetching data from Airtable...")
    raw_records = fetch_airtable_data()
    
    if not raw_records:
        print("No records found.")
        return

    data_list = []
    for rec in raw_records:
        fields = rec.get('fields', {})
        data_list.append({
            'Request_ID': rec.get('id'),
            'Created_At': fields.get('created_on'),
            'Closed_At': fields.get('closed_at'),
            'Status': fields.get('status'),
            'Consultant': fields.get('consultant_name', ['Unassigned'])[0],
            'Service': fields.get('service_name_text', ['N/A'])[0]
        })

    df = pd.DataFrame(data_list)
    df['Created_At'] = pd.to_datetime(df['Created_At'], utc=True)
    df['Closed_At'] = pd.to_datetime(df['Closed_At'], utc=True)

    now = datetime.now(timezone.utc)
    last_week = now - timedelta(days=7)

    # 1. New requests for the week
    new_week_df = df[df['Created_At'] > last_week]
    new_req_count = len(new_week_df)

    # Closed requests ONLY for the last week
    closed_week_df = df[(df['Status'] == 'Closed') & (df['Closed_At'] > last_week)].copy()
    total_closed_week = len(closed_week_df)

    # Average processing time for the week
    avg_hours = 0
    if not closed_week_df.empty:
        durations = (closed_week_df['Closed_At'] - closed_week_df['Created_At']).dt.total_seconds() / 3600
        avg_hours = round(durations.mean(), 2)

    # Overdue statistics
    overdue_df = df[df['Status'] == 'Overdue']
    overdue_count = len(overdue_df)

    # Service Types statistics for the week
    service_stats = new_week_df['Service'].value_counts().reset_index()
    service_stats.columns = ['Service Type', 'Count']

    # TOP-3 consultants for the week
    top_consultants = closed_week_df['Consultant'].value_counts().head(3).reset_index()
    top_consultants.columns = ['Consultant Name', 'Closed This Week']

    report_start_date = last_week.strftime('%Y-%m-%d')
    report_end_date = now.strftime('%Y-%m-%d')
    
    # Get reports directory from environment variable or use current directory
    reports_dir = os.getenv('REPORTS_DIR', '.')
    folder_name = os.path.join(reports_dir, f"Weekly_Performance_{report_start_date}_to_{report_end_date}")
    
    if os.path.exists(folder_name):
        print(f"Folder {folder_name} already exists. Cleaning...")
        shutil.rmtree(folder_name)
    
    os.makedirs(folder_name, exist_ok=True)
    print(f"✅ Folder created: {folder_name}")
    
    base_filename = "Weekly_Performance"

    summary_json = {
        "report_start": last_week.isoformat(),
        "metrics": {
            "new_requests": new_req_count,
            "closed_requests": total_closed_week,
            "avg_processing_hours": avg_hours,
            "overdue_requests": overdue_count
        },
        "service_stats": service_stats.to_dict(orient='records'),
        "top_performers": top_consultants.to_dict(orient='records')
    }
    json_path = os.path.join(folder_name, f"{base_filename}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary_json, f, indent=4, ensure_ascii=False)
    print(f"✅ JSON successfully created: {json_path}")

    csv_path = os.path.join(folder_name, f"{base_filename}_services.csv")
    service_stats.to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"✅ CSV with service statistics created: {csv_path}")

    summary_df = pd.DataFrame({
        'Metric Name': [
            'Report Period Start',
            'New Requests (Last 7 Days)', 
            'Requests Closed (Last 7 Days)', 
            'Avg Processing Time (Hours)',
            'Current Overdue Requests'
        ],
        'Value': [
            last_week.strftime('%Y-%m-%d %H:%M'),
            new_req_count, 
            total_closed_week, 
            avg_hours,
            overdue_count
        ]
    })

    try:
        service_stats_excel = service_stats.copy()
        top_consultants_excel = top_consultants.copy()

        excel_path = os.path.join(folder_name, f"{base_filename}.xlsx")
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            summary_df.to_excel(writer, sheet_name='General Metrics', index=False)
            service_stats_excel.to_excel(writer, sheet_name='Service Type Stats', index=False)
            top_consultants_excel.to_excel(writer, sheet_name='Top Performers', index=False)
        print(f"✅ Excel report successfully created: {excel_path}")
    except Exception as e:
        print(f"Error saving Excel: {e}")

if __name__ == "__main__":
    generate_excel_report()