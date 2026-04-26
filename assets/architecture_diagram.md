# System Architecture Diagram — Mermaid Source

Export this as a PNG using [Mermaid Live Editor](https://mermaid.live) and save
the file as `assets/architecture.png`. Then reference it in the README with:
`![Architecture](assets/architecture.png)`

```mermaid
flowchart TD
    U(["👤 User"])

    subgraph APP["Streamlit App (app.py)"]
        T1["🎮 Tab 1: Play Game"]
        T2["🤖 Tab 2: AI Bug Analyzer"]
    end

    subgraph LOGIC["Game Logic"]
        LU["logic_utils.py\ncheck_guess · parse_guess\nupdate_score · get_range"]
    end

    subgraph AI_SYSTEM["AI Analysis Pipeline"]
        RAG["rag_context.py\nRetrieve top-k\nbug patterns"]
        CORE["ai_debugger.py\nanalyze_code()"]
        API["☁️ Anthropic Claude API\nclaude-haiku\n(prompt caching enabled)"]
        LOG["logger.py\nlogs/debug.log"]
    end

    subgraph OUTPUT["Structured Result"]
        RES["summary · confidence\nbugs · fixes"]
    end

    subgraph TESTS["Testing & Reliability"]
        TGL["test_game_logic.py\n17 unit tests"]
        TAD["test_ai_debugger.py\n9 tests (mocked API)"]
    end

    U -->|"Pastes code snippet"| T2
    U -->|"Submits guess"| T1
    T1 -->|"imports"| LU
    T2 -->|"calls analyze_code()"| CORE
    CORE -->|"keyword search"| RAG
    RAG -->|"top-k patterns"| CORE
    CORE -->|"system prompt + code"| API
    API -->|"JSON response"| CORE
    CORE -->|"logs interaction"| LOG
    CORE -->|"structured dict"| RES
    RES -->|"displays"| T2
    RES -->|"shown to"| U

    TGL -.->|"validates"| LU
    TAD -.->|"validates"| CORE
    TAD -.->|"validates"| RAG

    style U fill:#4CAF50,color:#fff
    style API fill:#FF9800,color:#fff
    style RAG fill:#2196F3,color:#fff
    style LOG fill:#9C27B0,color:#fff
    style RES fill:#009688,color:#fff
```
