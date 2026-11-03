
from app.investigator import collect_log_evidence

evidence_items = collect_log_evidence()

print(f"Collected {len(evidence_items)} evidence items:\n")

for item in evidence_items:
    print(item)
