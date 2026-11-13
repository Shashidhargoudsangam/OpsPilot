
import logging
import streamlit as st

from app.logger import setup_logging
from app.models import Incident
from app.incident_manager import process_incident
from app.report_storage import list_ai_reports, read_ai_report


# Initialize central logging
setup_logging()

logger = logging.getLogger(__name__)

logger.info("OpsPilot dashboard started")


st.set_page_config(
    page_title="OpsPilot | Incident Response",
    page_icon="🚨",
    layout="wide"
)

# Dashboard header
st.title("🚨 OpsPilot")
st.subheader("AI-Powered Incident Response Dashboard")

st.markdown(
    "Monitor incidents, investigate service failures, "
    "and review AI-generated incident reports."
)

st.divider()

# Load saved reports
reports = list_ai_reports()

# Incident overview
st.subheader("Incident Overview")

total = len(reports)

completed = sum(
    report.get("status") == "completed"
    for report in reports
)

insufficient = sum(
    report.get("status") == "insufficient_evidence"
    for report in reports
)

col1, col2, col3 = st.columns(3)

col1.metric("Total Incidents", total)
col2.metric("Completed Investigations", completed)
col3.metric("Insufficient Evidence", insufficient)

st.divider()

# Main dashboard
left_col, right_col = st.columns(2)

with left_col:

    st.subheader("🚨 Submit New Incident")

    with st.form("incident_form"):

        incident_id = st.text_input(
            "Incident ID",
            placeholder="Example: INC-701"
        )

        service = st.text_input(
            "Affected Service",
            placeholder="Example: payment-service"
        )

        severity = st.selectbox(
            "Severity",
            ["low", "medium", "high", "critical"]
        )

        summary = st.text_area(
            "Incident Summary",
            placeholder="Describe the incident..."
        )

        submitted = st.form_submit_button(
            "Investigate Incident"
        )

        if submitted:

            if not incident_id.strip():
                st.warning("Please enter an incident ID.")

            elif not service.strip():
                st.warning("Please enter the affected service.")

            elif not summary.strip():
                st.warning("Please enter an incident summary.")

            else:

                try:

                    incident = Incident(
                        incident_id=incident_id.strip(),
                        service=service.strip(),
                        severity=severity,
                        summary=summary.strip()
                    )

                    with st.spinner(
                        "OpsPilot is investigating the incident..."
                    ):

                        result = process_incident(incident)

                    st.success("Investigation completed!")

                    st.write("### Investigation Results")

                    st.write(
                        f"**Incident ID:** {result['incident_id']}"
                    )

                    st.write(
                        f"**Service:** {result['service']}"
                    )

                    st.write(
                        f"**Severity:** {result['severity']}"
                    )

                    st.write(
                        f"**Evidence Found:** {result['evidence_count']}"
                    )

                    st.write(
                        f"**Status:** {result['status']}"
                    )

                    st.write(
                        f"**Confidence:** {result['confidence']}"
                    )

                    st.write("### Root Cause Hypothesis")

                    st.info(
                        result["root_cause_hypothesis"]
                    )

                    st.write("### Saved Report")

                    st.code(result["report_path"])

                except FileExistsError as error:

                    logger.warning(
                        "Duplicate incident submission: %s",
                        error
                    )

                    st.error(str(error))

                except Exception as error:

                    logger.exception(
                        "Incident investigation failed"
                    )

                    st.error(
                        f"Investigation failed: {error}"
                    )


with right_col:

    st.subheader("📋 Recent Incident Reports")

    # Reload reports so newly submitted incidents appear
    latest_reports = list_ai_reports()

    if latest_reports:

        recent_reports = latest_reports[::-1][:10]

        st.dataframe(
            recent_reports,
            use_container_width=True,
            hide_index=True
        )

        report_ids = [
            report["incident_id"]
            for report in recent_reports
            if report.get("incident_id")
        ]

        if report_ids:

            selected_report = st.selectbox(
                "Select a report to view",
                report_ids
            )

            if st.button("View Selected Report"):

                try:

                    report_data = read_ai_report(
                        selected_report
                    )

                    st.success(
                        "Report loaded successfully!"
                    )

                    st.json(report_data)

                except ValueError as error:

                    logger.error(
                        "Unable to read report: %s",
                        error
                    )

                    st.error(
                        f"Unable to read report: {error}"
                    )

                except FileNotFoundError as error:

                    logger.error(
                        "Report not found: %s",
                        error
                    )

                    st.error(
                        f"Report not found: {error}"
                    )

    else:

        st.info("No incident reports found yet.")


st.divider()

st.caption(
    "OpsPilot | Currently running in local development mode"
)
