from app.models import AIInvestigation
from app.report_storage import save_ai_report

test_report = AIInvestigation(
    root_cause_hypothesis="Test database issue",
    supporting_evidence=["Database connection failed"],
    recommendations=["Check database health"],
    confidence="medium",
    uncertainty="Further investigation required"
)

try:
    save_ai_report("INC-101", test_report)

except FileExistsError:
    print("DUPLICATE REPORT TEST")
    print("PASS: Existing report was protected!")

else:
    print("FAIL: Existing report was overwritten!")