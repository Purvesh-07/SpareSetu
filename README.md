# SpareSetu

A sourcing prototype for a maintenance engineer who needs to locate an industrial spare nearby. Begin with **docs/SpareSetu_Manual_Build_Guide.md**. It covers Windows setup, the code-reading order, Telegram, the optional integrations, verification and recovery.

## Try it before installing libraries

Extract the complete ZIP. Open the directory containing this README, offline_demo.py and app. Run the following in a terminal.

    python offline_demo.py

This exercise uses the standard library, fictional holders and a disposable SQLite file. It runs the actual ranker, lock, alternative review and sensor replay. Practice.cmd is the Windows shortcut. No network or service credentials are needed.

## Project layout

| Component | Source | Purpose |
|---|---|---|
| Service | app/main.py, app/config.py | API, lifecycle, authentication, worker loops |
| M1 | app/channels | Private chat intake, webhooks, Telegram polling, signed WhatsApp requests, outbound queue |
| M2 | app/understanding | Tesseract, optional Gemini, optional local speech and structured readings |
| M3 | app/knowledge | 62 sample codes, normalization, cautious review pairs, optional semantic hints |
| M4 | app/registry | CSV and XLSX, operator review of ledger and voice drafts, age of inventory |
| M5 | app/matching | Haversine distance, optional PostGIS radius and weighted ranking |
| M6 | app/dispatch | Timers, expansion, authorization, cancellation, single winner |
| M7 | app/kpi, dashboard | Metrics and four Streamlit views |
| M8 | app/sentinel, firmware/sentinel | Optional vibration feature ingestion, replay and ESP32 sketch |
| Storage | app/db | SQL migrations, initial data, optional PostgreSQL extensions |
| Verification | tests, data, docs | Automated tests, sample labels, inventory, setup and presentation |

## Scope

Use Python 3.12 or 3.13 for a fresh full web environment if your existing Python cannot resolve optional wheels. The offline core was exercised with Python 3.14.7. Native mode defaults to SQLite. Compose uses PostgreSQL 16. No production inventory, personal Telegram identifiers, API keys or previous databases are distributed. The new schema is independent of older stages. Keep the old project until you have tested this version.

Live mode is for a controlled pilot. Use a private test bot, consented contacts and a limited audience. No arbitrary public tunnel to the dashboard or admin routes. Read docs/VERIFICATION.md before quoting results.
