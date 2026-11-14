
BENCHMARK_CASES = [

    {
        "case_id": "BENCH-001",
        "title": "Database Connection Failure",
        "incident": {
            "incident_id": "BENCH-001",
            "service": "payment-service",
            "severity": "high",
            "summary": "Payment requests are failing because the application cannot connect to the database."
        },
        "evidence": [
            "Database connection failed",
            "Connection timeout after 30 seconds",
            "Payment API returned HTTP 500"
        ],
        "expected_evidence": [
            "Database connection failed",
            "Connection timeout after 30 seconds",
            "Payment API returned HTTP 500"
        ],
        "expected_cause_keywords": [
            "database",
            "connection"
        ]
    },

    {
        "case_id": "BENCH-002",
        "title": "HTTP 500 Errors",
        "incident": {
            "incident_id": "BENCH-002",
            "service": "order-service",
            "severity": "high",
            "summary": "The order service is returning repeated HTTP 500 errors."
        },
        "evidence": [
            "POST /orders returned HTTP 500",
            "Database query execution failed",
            "Order processing request failed"
        ],
        "expected_evidence": [
            "POST /orders returned HTTP 500",
            "Database query execution failed",
            "Order processing request failed"
        ],
        "expected_cause_keywords": [
            "database",
            "query",
            "order"
        ]
    },

    {
        "case_id": "BENCH-003",
        "title": "Service Timeout",
        "incident": {
            "incident_id": "BENCH-003",
            "service": "notification-service",
            "severity": "medium",
            "summary": "Notifications are delayed because requests are timing out."
        },
        "evidence": [
            "Notification request timed out after 60 seconds",
            "Message queue processing delay detected",
            "Worker response time exceeded threshold"
        ],
        "expected_evidence": [
            "Notification request timed out after 60 seconds",
            "Message queue processing delay detected",
            "Worker response time exceeded threshold"
        ],
        "expected_cause_keywords": [
            "timeout",
            "queue",
            "worker"
        ]
    },

    {
        "case_id": "BENCH-004",
        "title": "Memory Exhaustion",
        "incident": {
            "incident_id": "BENCH-004",
            "service": "inventory-service",
            "severity": "critical",
            "summary": "The inventory service crashed after experiencing high memory consumption."
        },
        "evidence": [
            "Memory usage reached 98 percent",
            "Application terminated due to out of memory",
            "Container restarted unexpectedly"
        ],
        "expected_evidence": [
            "Memory usage reached 98 percent",
            "Application terminated due to out of memory",
            "Container restarted unexpectedly"
        ],
        "expected_cause_keywords": [
            "memory",
            "out of memory"
        ]
    },

    {
        "case_id": "BENCH-005",
        "title": "Insufficient Evidence",
        "incident": {
            "incident_id": "BENCH-005",
            "service": "authentication-service",
            "severity": "medium",
            "summary": "Some users report that authentication is not working."
        },
        "evidence": [],
        "expected_evidence": [],
        "expected_cause_keywords": []
    }

]
