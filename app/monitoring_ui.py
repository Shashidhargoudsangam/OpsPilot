"""Streamlit monitoring panel."""

import streamlit as st

from app.observability import (
    read_recent_events,
    summarize_events,
    monitoring_warnings,
    get_system_health
)


def render_monitoring():

    st.divider()
    st.header("System monitoring")

    st.caption(
        "Local operational metrics from the latest "
        "1000 retained events. No automatic AWS requests."
    )

    if st.button("Refresh monitoring metrics"):

        try:

            events = read_recent_events()

            st.session_state[
                "monitoring_events"
            ] = events

        except Exception:

            st.session_state.pop(
                "monitoring_events", None
            )

            st.warning(
                "Monitoring records could not be loaded."
            )

    events = st.session_state.get(
        "monitoring_events"
    )

    if events is not None:

        metrics = summarize_events(events)

        a, b, c, d = st.columns(4)

        a.metric(
            "Investigations",
            metrics["total_investigations"]
        )

        rate = metrics["completion_rate"]

        b.metric(
            "Completion rate",
            "N/A" if rate is None else f"{rate}%"
        )

        duration = metrics["average_duration_ms"]

        c.metric(
            "Average latency",
            "N/A" if duration is None
            else f"{duration / 1000:.2f}s"
        )

        d.metric(
            "Reports saved",
            metrics["reports_saved"]
        )

        a, b, c, d = st.columns(4)

        a.metric("Failed", metrics["failed"])
        b.metric("Rejected", metrics["rejected"])

        p95 = metrics["p95_duration_ms"]

        c.metric(
            "p95 latency",
            "N/A" if p95 is None
            else f"{p95 / 1000:.2f}s"
        )

        d.metric(
            "Storage problems",
            metrics["storage_failures"]
        )

        for warning in monitoring_warnings(metrics):
            st.warning(warning)

        if events:

            investigations = [
                event for event in events
                if event["operation"]
                == "investigation"
            ]

            if investigations:

                st.subheader(
                    "Investigation latency (ms)"
                )

                st.line_chart([
                    event["duration_ms"]
                    for event in investigations
                ])

                st.subheader(
                    "Investigation outcomes"
                )

                st.json(metrics["outcomes"])

            st.subheader(
                "Recent operational events"
            )

            st.dataframe(
                list(reversed(events[-30:])),
                hide_index=True
            )

        else:

            st.info(
                "No monitoring events recorded yet."
            )

    if st.button("Check local system health"):

        st.session_state[
            "monitoring_health"
        ] = get_system_health()

    health = st.session_state.get(
        "monitoring_health"
    )

    if isinstance(health, dict):

        st.subheader("Local system health")

        st.json(health)

        if health["ollama"] != "reachable":

            st.warning(
                "Default local Ollama endpoint "
                "is unavailable."
            )

        free = health["free_disk_gib"]

        if free is not None and free < 2:

            st.warning(
                "Available disk space is below 2 GiB."
            )
