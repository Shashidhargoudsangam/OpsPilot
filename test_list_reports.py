
from app.report_storage import list_ai_reports


reports = list_ai_reports()

print("\n========== SAVED INCIDENT REPORTS ==========")

print("Total reports:", len(reports))

for report in reports:
    print("\nIncident ID:", report["incident_id"])
    print("Created At:", report["created_at"])
    print("Status:", report["status"])
    print("Filename:", report["filename"])

print("\nREPORT LISTING TEST COMPLETED")
print("============================================")
