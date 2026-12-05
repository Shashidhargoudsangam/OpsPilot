# OpsPilot Architecture

## System Architecture

```mermaid
flowchart TD
    U[Operations Engineer] --> UI[Streamlit Dashboard]
    UI --> DS[Dashboard Service]
    DS --> IM[Incident Manager]
    IM --> ER[Evidence Router]
    ER -->|Local| LL[Local Logs]
    ER -->|Hybrid| CW[AWS CloudWatch]
    LL --> ES[Evidence Security]
    CW --> ES
    ES --> AI[AI Investigation Engine]
    AI --> MR[Model Router]
    MR --> OL[Local Ollama]
    OL --> VR[Validated Investigation]
    VR --> SR[Storage Router]
    SR -->|Local| JS[Local JSON]
    SR -->|Hybrid| S3[Amazon S3]
    DS --> OBS[Observability]
    OBS --> UI
```

## Hybrid Cloud Architecture

```mermaid
flowchart LR
    subgraph LocalMachine[Local Machine]
        UI[Streamlit] --> APP[OpsPilot]
        APP <--> AI[Ollama]
    end
    subgraph AWS[AWS Cloud]
        CW[CloudWatch Logs]
        S3[Amazon S3]
        IAM[IAM Policy]
    end
    APP --> CW
    CW --> APP
    APP --> S3
    S3 --> APP
    IAM -.-> CW
    IAM -.-> S3
```

Hybrid mode uses AWS evidence and storage with local AI.
Live AWS operations remain unverified.

## Investigation Workflow

```mermaid
flowchart TD
    A[Submit Incident] --> B[Validate Input]
    B --> C[Collect Evidence]
    C --> D{Collection Failed?}
    D -->|Yes| E[Return Failure]
    D -->|No| F[Sanitize Evidence]
    F --> G{Evidence Available?}
    G -->|No| H[Skip LLM]
    G -->|Yes| I[AI Model Routing]
    I --> J[Generate Investigation]
    J --> K[Validate Result]
    H --> K
    K --> L[Persist Eligible Report]
    L --> M[Display Result]
    M --> N[Record Telemetry]
```

## Security Architecture

```mermaid
flowchart TD
    A[Untrusted Input] --> B[Input Validation]
    B --> C[Credential Redaction]
    C --> D[Bounded Evidence]
    D --> E[Advisory AI Prompt]
    E --> F[Output Validation]
    F --> G[Safe Report Identifier]
    G --> H[Private Local Storage]
    G --> I[Conditional S3 Storage]
    H --> J[Sanitized Display]
    I --> J
```

Security controls reduce risk but do not eliminate it.
