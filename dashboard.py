"""OpsPilot configured incident response dashboard."""

import streamlit as st
from app.monitoring_ui import render_monitoring

from app.dashboard_service import (
    get_dashboard_config,
    submit_dashboard_incident,
    browse_dashboard_reports,
    read_dashboard_report
)


st.set_page_config(
    page_title="OpsPilot | Incident Response",
    page_icon="🚨",
    layout="wide"
)


def render_investigation(result):

    st.subheader("Investigation results")

    status = result.get("status", "unknown")
    persistence = result.get(
        "persistence_status", "unknown"
    )

    if status == "completed":
        st.success("Investigation completed.")

    elif status == "failed":
        st.error("Investigation failed.")

    else:
        st.warning(
            "Investigation requires further verification."
        )

    a, b, c = st.columns(3)

    a.metric("Investigation", status)
    b.metric("Persistence", persistence)
    c.metric(
        "Evidence collected",
        result.get("evidence_count", 0)
    )

    st.text(
        "Incident: " + str(
            result.get("incident_id", "")
        )
    )

    st.text(
        "Service: " + str(
            result.get("service", "")
        )
    )

    st.text(
        "Evidence source: " + str(
            result.get("source", "")
        )
    )

    ai = result.get("ai_investigation")

    if isinstance(ai, dict):

        st.markdown("#### Root cause hypothesis")
        st.text(ai.get("root_cause_hypothesis", ""))

        st.markdown("#### Confidence")
        st.text(ai.get("confidence", "unknown"))

        st.markdown("#### Supporting evidence")

        for item in ai.get("supporting_evidence", []):
            st.text(item)

        st.markdown("#### Recommendations")

        for item in ai.get("recommendations", []):
            st.text(item)

        st.markdown("#### Uncertainty")
        st.text(ai.get("uncertainty", ""))

    if persistence == "saved":

        st.success("Report saved successfully.")
        st.code(
            result.get("report_location") or ""
        )

    elif persistence == "duplicate":

        st.warning(
            "Report already exists. "
            "Existing report was not overwritten."
        )

    elif persistence == "outcome_unknown":

        st.warning(
            "Storage outcome is uncertain. "
            "Check report history before retrying."
        )

    elif persistence == "skipped":

        st.info("Report persistence was skipped.")

    else:

        st.error("Report was not saved successfully.")

    for field in ("error", "persistence_error"):

        error = result.get(field)

        if isinstance(error, dict):

            st.text(
                str(error.get("code", "UnknownError"))
            )

            st.text(
                str(error.get("message", ""))
            )


def main():

    st.title("🚨 OpsPilot")

    st.caption(
        "AI-powered incident response and secure report storage"
    )

    try:
        config = get_dashboard_config()

    except Exception:

        st.error(
            "Invalid application configuration. "
            "Review the startup environment."
        )

        return

    hybrid = config.mode == "hybrid"

    context = (
        config.mode,
        config.aws_region,
        config.log_group,
        config.report_bucket,
        config.routing_mode
    )

    if st.session_state.get("config_context") != context:

        for key in (
            "latest_investigation",
            "report_listing",
            "selected_report_data"
        ):
            st.session_state.pop(key, None)

        st.session_state["config_context"] = context

    with st.sidebar:

        st.header("Execution environment")

        st.metric(
            "Mode", config.mode.upper()
        )

        st.text(
            "Storage: " + (
                "Amazon S3" if hybrid else "Local JSON"
            )
        )

        st.text(
            "AI routing: " + config.routing_mode
        )

        if hybrid:

            st.text("Region: " + config.aws_region)

            st.warning(
                "Cloud requests may consume AWS credits. "
                "No automatic cloud refresh is enabled."
            )

        else:

            st.info(
                "Local mode does not require AWS requests."
            )

    cloud_approved = False

    if hybrid:

        cloud_approved = st.checkbox(
            "Allow AWS requests for the action I submit",
            value=False
        )

    st.divider()

    left, right = st.columns([3, 2])

    with left:

        st.subheader("Submit new incident")

        with st.form("incident_form"):

            incident_id = st.text_input(
                "Incident ID",
                placeholder="INC-037-001",
                max_chars=128
            )

            service = st.text_input(
                "Affected service",
                placeholder="payment-service",
                max_chars=256
            )

            severity = st.selectbox(
                "Severity",
                ["low", "medium", "high", "critical"]
            )

            summary = st.text_area(
                "Incident summary",
                max_chars=2000
            )

            submitted = st.form_submit_button(
                "Investigate incident"
            )

        if submitted:

            st.session_state.pop(
                "latest_investigation", None
            )

            if hybrid and not cloud_approved:

                st.warning(
                    "Approve the cloud action first."
                )

            else:

                try:

                    with st.spinner(
                        "Investigating incident..."
                    ):

                        result = submit_dashboard_incident(
                            incident_id.strip(),
                            service.strip(),
                            severity,
                            summary.strip(),
                            config,
                            cloud_approved=cloud_approved
                        )

                    st.session_state[
                        "latest_investigation"
                    ] = result

                    st.session_state.pop(
                        "report_listing", None
                    )

                    st.session_state.pop(
                        "selected_report_data", None
                    )

                except ValueError:

                    st.error(
                        "Invalid incident or configuration. "
                        "Check the supplied fields."
                    )

                except Exception:

                    st.error(
                        "Investigation could not be completed. "
                        "Review service availability."
                    )

        result = st.session_state.get(
            "latest_investigation"
        )

        if isinstance(result, dict):
            render_investigation(result)

    with right:

        st.subheader("Report history")

        if st.button("Refresh report history"):

            st.session_state.pop(
                "report_listing", None
            )

            st.session_state.pop(
                "selected_report_data", None
            )

            if hybrid and not cloud_approved:

                st.warning(
                    "Approve the cloud action first."
                )

            else:

                try:

                    st.session_state[
                        "report_listing"
                    ] = browse_dashboard_reports(
                        config,
                        cloud_approved=cloud_approved
                    )

                except Exception:

                    st.error(
                        "Report history could not be loaded."
                    )

        listing = st.session_state.get(
            "report_listing"
        )

        if isinstance(listing, dict):

            if listing.get("success") is True:

                data = listing.get("data") or {}
                reports = data.get("reports") or []

                st.metric(
                    "Reports returned", len(reports)
                )

                if data.get("complete") is False:

                    st.warning(
                        "Listing is incomplete. "
                        "Additional reports may exist."
                    )

                if reports:

                    st.dataframe(
                        reports[:100],
                        hide_index=True
                    )

                else:

                    st.info("No reports found.")

            else:

                st.error("Report listing failed.")

        selected_id = st.text_input(
            "Report ID to retrieve",
            max_chars=128
        )

        if st.button("View report"):

            st.session_state.pop(
                "selected_report_data", None
            )

            if hybrid and not cloud_approved:

                st.warning(
                    "Approve the cloud action first."
                )

            else:

                try:

                    st.session_state[
                        "selected_report_data"
                    ] = read_dashboard_report(
                        selected_id.strip(),
                        config,
                        cloud_approved=cloud_approved
                    )

                except Exception:

                    st.error(
                        "Report could not be retrieved."
                    )

        report = st.session_state.get(
            "selected_report_data"
        )

        if isinstance(report, dict):

            if report.get("success") is True:

                st.success("Report retrieved.")
                st.json(report.get("data"))

            else:

                st.warning("Report unavailable.")

    render_monitoring()

    st.divider()

    st.caption(
        "OpsPilot | Local deployment | "
        "AI recommendations require human verification."
    )


main()
