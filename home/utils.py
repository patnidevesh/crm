from django.shortcuts import render
import gspread
from google.oauth2.service_account import Credentials
import json

# --- Google Sheets Config ---
SCOPES = ["https://www.googleapis.com/auth/spreadsheets",
           "https://www.googleapis.com/auth/drive"]
SERVICE_ACCOUNT_FILE = "credentials/service-account.json"  # ✅ Update this path
SPREADSHEET_ID = "1Ps1ocikDlD5QooSIKd1g6Gr9bNX1hhRbhJIWyO_JD5Y"  # ✅ Your Sheet ID


def get_gsheet(sheet_name="LEADS"):
    creds = Credentials.from_service_account_file(SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(SPREADSHEET_ID)
    return sheet.worksheet(sheet_name)

def get_gsheet_data(sheet_name="LEADS"):
    """Return all records from Google Sheet."""
    sheet = get_gsheet(sheet_name)
    return sheet.get_all_records()  # returns list[dict]

def add_to_gsheet(data: dict,sheet_name='LEADS'):
    """Append a new row to Google Sheet (keys must match sheet header)."""
    sheet = get_gsheet(sheet_name)
    headers = sheet.row_values(1)
    row = [json.dumps(data.get(h, "")) if isinstance(data.get(h), (dict, list)) else str(data.get(h, "")) for h in headers]
    sheet.append_row(row)