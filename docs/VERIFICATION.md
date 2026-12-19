# Verification and limits

## Executed locally

- Python 3.14.7 on Windows. The disposable SQLite run created requests, selected a single winner, rejected a late confirmation, demonstrated review of an alternative and generated a practice request from a simulated sensor change.
- Core unit and integration tests include a three-way race, wrong actors, no-match and decline paths, stock changes, expansion, expiry, CSV validation, consent, duplicate updates and sensor cooldown. The Telegram and Meta payloads used local fakes. The network clients did not contact users.
- Real Tesseract ran on **synthetic text fixtures**. Four of six catalogue labels were read as the expected top result. Both negative examples were rejected. The two ZZ suffixes were transcribed as 22 and require manual input. The evaluator exits with a nonzero status when any positive example is missed. This intentional signal is separate from the unit-test result.
- The printed ledger example yielded three draft rows. Real handwriting and photographs remain unmeasured.

## Not executed here

The local environment could not reach the Python package registry. The installed-stack tests for FastAPI, Streamlit and XLSX are provided and skipped when their packages are missing. Code compilation is a syntax check only. After installing dependencies, run all tests and exercise the dashboard manually. Streamlit's optional test uses a mocked API response. Test the real HTTP path separately.

The PostgreSQL and Docker path, PostGIS and vector extensions, live chat delivery, Gemini, Whisper models and the ESP32 sketch still require their respective services, installations or hardware. There are no real supplier approvals or field-study results in this package.

## Deliberate prototype boundaries

- Stock, descriptions, contacts, map points and trust priors are illustrative. There is no verified dimensional cross-reference or installation approval. No stock reservation, payment, ledger reconciliation or completed-handover tracking.
- The score uses 0.35 × match + 0.25 × exp(−km/5) + 0.15 × response + 0.15 × freshness + 0.10 × trust. Exact matches are grouped first. Conditional leads follow. Finally the bot can ask a same-category holder for the exact code. Its inventory is unknown. The trust prior is 0.5 until replaced with validated evidence. Urgency changes fan-out and timing. Travel times are not estimated.
- At most five holders, one invite per holder and request. The initial batch is two for normal or three for urgent. The wider batch is drawn from the same configured maximum radius. History captures reply frequency. It does not learn speed or trust automatically.
- The timer in chat starts at intake of the code or media. In dashboard practice it starts when the operator submits a request. It excludes earlier photo reading. Closed time records the accepted lead or terminal state. Time to repair and downtime savings require their own observations.
- A single API worker handles polling and sending. A provider outage can delay timeouts and message updates. The database rejects expired confirmations. Failed outbound sends are flagged. Delivery retries after crashes and full inbound recovery are outside this pilot. Do not assume exactly-once message delivery.
- Dashboard access is local by default. Live mode uses an operator key. The demo UI is for a trusted single-user laptop. Incoming webhook signatures authenticate the provider, not the business behind an account. Verify suppliers externally. Before public deployment add requester authorization, rate limits, TLS, retention controls, backups and monitoring. Chat media files are temporary locally. Chat providers and optional cloud services have separate retention practices.
- The optional ESP32 node transmits plain HTTP feature packets only on a private development network. The rules and thresholds are illustrative. Never treat them as a machinery safety system or diagnosis.
