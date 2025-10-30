# from rest_framework.response import Response
# from rest_framework.decorators import api_view
# from rest_framework import status

# import gspread
# from .models import Lead
# from google.oauth2.service_account import Credentials
# import json
# from django.db import transaction
# from utils import get_gsheet

# # --- Google Sheets Setup ---
# # SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
# # SERVICE_ACCOUNT_FILE = "credentials/service-account.json"  # 🔒 Update this path
# # SPREADSHEET_ID = "1Ps1ocikDlD5QooSIKd1g6Gr9bNX1hhRbhJIWyO_JD5Y"  # 🔑 Update this with your sheet ID


# # # def get_gsheet():
# # #     """Authenticate and return the first worksheet."""
# # #     creds = Credentials.from_service_account_file(
# # #         SERVICE_ACCOUNT_FILE, scopes=SCOPES
# # #     )
# # #     client = gspread.authorize(creds)
# # #     sheet = client.open_by_key(SPREADSHEET_ID).sheet1
# # #     return sheet

# def clean_value(value):
#     """
#     Ensure all values are Google Sheets compatible (no dicts/lists/objects).
#     Converts complex types into strings or JSON strings.
#     """
#     if isinstance(value, (dict, list)):
#         # Convert to a JSON string for readability
#         return json.dumps(value, ensure_ascii=False)
#     elif value is None:
#         return ""
#     else:
#         return str(value)


# @api_view(["POST"])
# def capture_lead(request):
#     """Accepts POST data and stores it directly in Google Sheets."""
#     data = request.data

#     # Validate that required fields exist
#     required_fields = ["name", "email", "phone"]
#     missing = [field for field in required_fields if field not in data]
#     if missing:
#         return Response(
#             {"error": f"Missing required fields: {', '.join(missing)}"},
#             status=status.HTTP_400_BAD_REQUEST,
#         )

#     try:
#         with transaction.atomic():  # ensures DB + Sheet write consistency
#             # ✅ 1. Save to Django DB
#             lead = Lead.objects.create(
#                 name=data["name"],
#                 email=data["email"],
#                 phone=data.get("phone", ""),
#             )
#             sheet = get_gsheet()
#             # You can define your column order here
#             row = [
#                 clean_value(data.get("name")),
#                 clean_value(data.get("email")),
#                 clean_value(data.get("phone")),
#                 clean_value(data.get("extra_data", "")),
#             ]

#             sheet.append_row(row)

#         return Response(
#             {"message": "Lead captured successfully."},
#             status=status.HTTP_201_CREATED,
#         )

#     except Exception as e:
#         print(e)
#         return Response(
#             {"error": f"Failed to write to Google Sheets: {str(e)}"},
#             status=status.HTTP_500_INTERNAL_SERVER_ERROR,
#         )


from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework import status

from ..models import Lead
from ..utils import get_gsheet
from django.db import transaction

# Optional: safely clean up values for Google Sheets
def clean_value(value):
    if isinstance(value, (dict, list)):
        return str(value)
    return value or ""


@api_view(["POST"])
def capture_lead(request):
    """Accepts POST data and stores it in both Google Sheets and the local database."""
    data = request.data

    # ✅ Validate required fields
    required_fields = ["name", "email", "phone"]
    missing = [field for field in required_fields if field not in data or not data[field]]
    if missing:
        return Response(
            {"error": f"Missing required fields: {', '.join(missing)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    print(data)

    try:
        with transaction.atomic():  # ensures DB + Sheet write consistency
            # ✅ 1. Save to Django DB
            lead = Lead.objects.create(
                name=data["name"],
                email=data["email"],
                phone=data.get("phone", ""),
            )

            # ✅ 2. Save to Google Sheet
            sheet = get_gsheet("LEADS")  # default sheet name
            row = [
                clean_value(data.get("name")),
                clean_value(data.get("email")),
                clean_value(data.get("phone")),
                clean_value(data.get("extra_data", "")),
                lead.created_at.strftime("%Y-%m-%d %H:%M:%S"),  # optional timestamp
            ]
            sheet.append_row(row)

        return Response(
            {"message": "Lead captured successfully."},
            status=status.HTTP_201_CREATED,
        )

    except Exception as e:
        print("❌ Lead capture error:", e)
        return Response(
            {"error": f"Failed to save lead: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
