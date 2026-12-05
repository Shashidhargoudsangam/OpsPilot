# Technical Reference

Generated from the current Python source using AST inspection.

The following inventory lists modules, classes and functions.

## __init__.py


## ai_investigator.py

- Function: prepare_ai_input
- Function: _investigate_with_model
- Function: investigate_with_ai
- Function: investigate_with_secure_ai

## cloud_evidence.py

CloudWatch log validation and evidence collection.

- Function: validate_cloudwatch_event
- Function: cloudwatch_event_to_evidence
- Function: normalize_service_name
- Function: cloudwatch_event_matches_service
- Function: deduplicate_cloudwatch_events
- Function: process_cloudwatch_events
- Function: build_collection_error
- Function: build_collection_failure
- Function: validate_retrieval_response
- Function: collect_cloudwatch_evidence

## cloudwatch_tools.py

CloudWatch log retrieval utilities for OpsPilot.

- Function: validate_log_request
- Function: calculate_time_window
- Function: create_cloudwatch_client
- Function: fetch_log_page
- Function: fetch_cloudwatch_logs
- Function: classify_cloudwatch_error
- Function: retrieve_cloudwatch_logs

## config.py

Environment-based configuration for OpsPilot.

- Class: AppConfig
- Function: load_config

## dashboard_service.py

Dashboard integration with configured incident processing.

- Function: sanitize_display
- Function: get_dashboard_config
- Function: make_dashboard_clients
- Function: submit_dashboard_incident
- Function: get_report_client
- Function: browse_dashboard_reports
- Function: read_dashboard_report

## evidence_router.py

Unified evidence routing for OpsPilot.

- Function: build_routing_failure
- Function: collect_local_evidence
- Function: collect_hybrid_evidence
- Function: collect_incident_evidence

## evidence_security.py

Sensitive-data safeguards for OpsPilot evidence.

- Function: redact_sensitive_text
- Function: sanitize_evidence
- Function: sanitize_evidence_batch
- Function: sanitize_incident
- Function: build_secure_investigation_prompt

## incident_manager.py

- Function: process_incident
- Function: investigate_configured_incident
- Function: process_configured_incident
- Function: process_routed_incident

## investigator.py

- Function: collect_log_evidence

## log_tools.py

- Function: search_logs

## logger.py

- Function: setup_logging

## model_selector.py

OpsPilot AI Model Selector.

Selects primary and fallback AI models
based on incident severity.

- Class: RoutingDecision
- Function: select_model
- Function: route_model

## models.py

- Class: Incident
  - Method: validate_required_text
  - Method: validate_summary_length
- Class: Evidence
- Class: IncidentReport
- Class: AIInvestigation

## monitoring_ui.py

Streamlit monitoring panel.

- Function: render_monitoring

## observability.py

Bounded local operational monitoring for OpsPilot.

- Function: allowed_value
- Class: PrivateRotatingFileHandler
  - Method: _open
- Function: get_event_logger
- Function: record_event
- Function: record_safely
- Function: observe_operation
- Function: valid_event
- Function: read_recent_events
- Function: summarize_events
- Function: monitoring_warnings
- Class: NoRedirect
  - Method: redirect_request
- Function: check_ollama
- Function: get_system_health

## report_generator.py

- Function: generate_incident_report

## report_storage.py

- Function: validate_report_id
- Function: save_ai_report
- Function: read_ai_report
- Function: list_ai_reports
- Function: build_configured_report
- Function: save_configured_report
- Function: read_bounded_report

## runtime_security.py

Filesystem safeguards for local OpsPilot runtime data.

- Function: secure_directory
- Function: secure_existing_file
- Function: secure_runtime_file
- Function: open_private_file

## s3_storage.py

AWS S3 storage utilities for OpsPilot reports.

- Function: validate_bucket_name
- Function: build_report_key
- Function: create_s3_client
- Function: upload_configured_report
- Function: classify_s3_error
- Function: upload_report_safely
- Function: retrieve_configured_report
- Function: retrieve_report_safely
- Function: list_configured_reports
- Function: list_reports_safely

## storage_router.py

Configuration-based report persistence for OpsPilot.

- Function: persist_local_report
- Function: persist_cloud_report
- Function: persist_incident_report
