## 🚀 Live Interactive Demo

[Launch SpareSetu](https://purvesh-07-sparesetu.static.hf.space/index.html)

Explore industrial spare-part sourcing, supplier ranking,
simulated confirmations and predictive maintenance alerts.


# SpareSetu

**Intelligent industrial spare-parts sourcing and condition-based maintenance**

SpareSetu helps maintenance teams locate nearby industrial spare parts, confirm supplier availability and coordinate faster sourcing when machinery breaks down. The platform combines OCR-assisted part identification, a digital supplier registry, explainable ranking, Telegram communication and a dashboard for measuring sourcing performance.

Built as a hackathon prototype focused on industrial maintenance and spare-parts networks in Nagpur, India.

## PS 02 · Twist S2 · Missing spare part

The storekeeper has retired and no location records exist. Start in **Storeroom** with a physical count. Save an unknown part by description, then verify its marking and location. Search by machine or part, record moves and withdrawals, and hand over the register to the next shift.

Open [the standalone demo](space/index.html) in a browser or follow the [one-minute walkthrough and upgrade instructions](docs/Storeroom_S2.md). The Python dashboard provides a shared register. The standalone demo stores sample entries in the current browser.

[Features](#key-features) · [Architecture](#system-architecture) · [Quick start](#quick-start) · [Demo](#demo-workflow) · [Validation](#testing-and-validation)

---

## The problem

Industrial equipment can remain unavailable while a maintenance engineer searches for a replacement bearing, belt, valve or sensor. Part markings may be difficult to read, local inventory may be scattered across handwritten registers and spreadsheets, and availability often has to be confirmed through repeated phone calls.

SpareSetu brings part identification, inventory discovery and supplier confirmation into a single workflow. Its goal is to reduce the time spent locating a suitable spare and make that interval measurable.

## Key features

| Feature | Capability |
| --- | --- |
| Storeroom | Rebuild an empty register, search physical bins, verify counts, issue parts and export a shift handover |
| Part identification | Identify printed part numbers with Tesseract OCR, with user confirmation before dispatch |
| Spare-parts knowledge | Normalize codes against a sample catalogue of 62 entries and flag potential alternatives for engineering review |
| Digital inventory | Import CSV and Excel stock lists, extract draft rows from printed ledgers and review inventory freshness |
| Supplier matching | Rank nearby suppliers using part compatibility, distance, reply history, stock freshness and trust |
| Confirmation workflow | Send requests in timed batches, accept the first valid confirmation atomically and close competing offers |
| Telegram interface | Receive requests and supplier replies through a private Telegram test bot |
| Operations dashboard | Track requests, winning suppliers, approximate locations, inventory and sourcing KPIs through Streamlit |
| Sentinel | Simulate abnormal vibration readings and generate a spare-parts request when configured conditions are met |

Optional adapters are included for WhatsApp, Gemini-based recognition, local speech transcription, PostgreSQL, PostGIS and semantic search.

## System architecture

~~~mermaid
flowchart TD
    A["Engineer: part code or photo"] --> B["Identification and confirmation"]
    B --> C["Catalogue and supplier registry"]
    C --> D["Weighted supplier ranking"]
    D --> E["Timed supplier dispatch"]
    E --> F["First valid confirmation"]
    F --> G["Supplier lead and pickup details"]
    G --> H["Live dashboard and KPIs"]
    I["Sentinel vibration input"] --> C
~~~

FastAPI provides the service layer, SQLite stores the local prototype state, and Streamlit presents the operator interface. Telegram supports the engineer-to-supplier communication flow. Demo mode uses the same sourcing and confirmation logic with fictional suppliers and simulated replies.

### Explainable supplier ranking

Suppliers are ranked by a weighted score on a 0–100 scale.

| Factor | Weight |
| --- | ---: |
| Part match quality | 35% |
| Geographic proximity | 25% |
| Historical reply rate | 15% |
| Inventory freshness | 15% |
| Trust prior | 10% |

Exact matches are prioritized before conditional alternatives and category-level inquiries. Proximity uses straight-line distance, with a distance-decay function in the score. The trust value is an illustrative prior until validated supplier evidence is available.

For example, bearing codes **6204-2RS** and **6204-ZZ** can have different sealing characteristics. A conditional lead requires review, and the engineer must verify the replacement against manufacturer specifications before use.

### Sentinel — condition-based maintenance

The Sentinel module receives vibration features such as RMS and kurtosis. The current detection rule compares RMS against 30 baseline windows and looks for three consecutive deviations. A configured machine can then generate a sourcing request for its associated spare, subject to a cooldown.

The included replay uses synthetic measurements. An ESP32 firmware sketch is provided for future hardware validation.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn |
| Dashboard | Streamlit |
| Data storage | SQLite, optional PostgreSQL |
| Recognition | Tesseract OCR, optional Gemini and Faster Whisper |
| Messaging | Telegram Bot API, optional WhatsApp Cloud API |
| Matching | Catalogue rules, Haversine distance, weighted scoring |
| IoT | ESP32 firmware, vibration feature ingestion |
| Deployment and testing | Docker Compose, Python unittest |

## Quick start

### 1. Clone the repository

~~~bash
git clone https://github.com/Purvesh-07/SpareSetu.git
cd SpareSetu
~~~

### 2. Run the offline demonstration

~~~bash
python offline_demo.py
~~~

This exercise uses Python's standard library and a temporary database. It demonstrates supplier ranking, confirmation locking, alternative review and Sentinel replay without credentials or internet access.

### 3. Install the application

Python 3.14.7 was used for local verification. Python 3.12 or 3.13 is also a practical choice if optional dependency installation is difficult.

**Windows PowerShell**

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_local.py
~~~

**Linux or macOS**

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python setup_local.py
~~~

The setup script creates a private configuration file from the supplied template. Keep MODE=demo for the initial run. Install [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) separately for photo and ledger recognition.

### 4. Start the application

Run the backend and dashboard in two separate terminals from the repository root.

**Terminal 1 — FastAPI backend**

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

**Terminal 2 — Streamlit dashboard**

~~~powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
~~~

On Linux or macOS, activate the virtual environment in each terminal and use python in place of the Windows executable.

| Service | Local address |
| --- | --- |
| SpareSetu Dashboard | [localhost:8501](http://127.0.0.1:8501) |
| Backend health | [localhost:8000/health](http://127.0.0.1:8000/health) |
| Interactive API documentation | [localhost:8000/docs](http://127.0.0.1:8000/docs) |

Keep both services running. For local Telegram setup, additional configuration and hardware notes, follow the [manual build guide](docs/SpareSetu_Manual_Build_Guide.md). Use a separate live database and approved test accounts.

## Demo workflow

1. Open **Live requests** in the dashboard.
2. Upload [the sample bearing label](data/test_photos/label.png) or enter the part number 6205-2RS.
3. Confirm the code, choose **line down** urgency and send a practice request.
4. Review the ranked supplier candidates. Decline one and confirm another.
5. Verify that the winning supplier is recorded and competing confirmations are closed.
6. Open **Stock registry** and preview the [example inventory import](data/demo_stock/additional.csv).
7. Explore **Map** and **Performance** for the selected location, confirmed requests and time-to-match metrics.

To demonstrate Sentinel, keep the backend running in demo mode and use a fresh demo sensor history.

~~~powershell
.\.venv\Scripts\python.exe -m tests.replay_sensor
~~~

The script sends simulated measurements to the local API. A new sourcing request should appear after the detection rule triggers, provided the machine cooldown is clear.

See the [three-minute demo script](docs/demo_script.md) for a guided presentation.

## Repository structure

~~~text
SpareSetu/
├── app/
│   ├── main.py           # FastAPI entry point
│   ├── config.py         # Environment and application settings
│   ├── channels/        # Telegram and WhatsApp adapters
│   ├── understanding/   # OCR, vision and speech
│   ├── knowledge/       # Catalogue and alternative part rules
│   ├── registry/        # Stock imports and freshness
│   ├── matching/        # Distance and supplier ranking
│   ├── dispatch/        # Timers and confirmation locking
│   ├── kpi/             # Sourcing metrics
│   ├── sentinel/        # Sensor ingestion and detection rules
│   └── db/              # Database models, migrations and seed data
├── dashboard/           # Streamlit interface
├── firmware/sentinel/   # ESP32 reference sketch
├── data/                # Sample catalogue, inventory and test images
├── tests/               # Automated tests and demo replay
├── docs/                # Setup, verification and demo guides
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── offline_demo.py
├── requirements.txt
├── setup_local.py
└── README.md
~~~

## Testing and validation

The committed source was checked from a clean local snapshot on Windows using Python 3.14.7.

| Check | Observed result |
| --- | --- |
| Automated unit and integration tests | **27/27 passed** |
| First-confirmation locking | Passed, including competing replies |
| FastAPI and dashboard component checks | Passed, with a mocked API in the dashboard test |
| CSV/XLSX import checks | Passed |
| Printed OCR test fixtures | 4/6 known labels correctly identified |
| Unknown-label rejection | 2/2 correctly rejected |
| Simulated vibration replay | Sourcing request generated |

Run the automated tests locally.

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

Evaluate the sample OCR images separately.

~~~powershell
.\.venv\Scripts\python.exe -m tests.run_photo_eval
~~~

On the supplied synthetic images, Tesseract missed two ZZ suffixes. The evaluator deliberately returns a nonzero exit status when an expected positive label is missed. In normal use, unreadable or uncertain codes require manual confirmation.

For test boundaries and implementation details, see [Verification and limits](docs/VERIFICATION.md).

## Prototype status and future scope

SpareSetu is a functional hackathon MVP using demonstration inventory and simulated machine readings. Its metrics measure the interval from request intake to a confirmed sourcing lead. Real-world downtime reductions, financial savings, stock accuracy and supplier response times require field evaluation.

Planned next steps

- Validate the catalogue, availability and alternative parts with authorized industrial suppliers.
- Expand image testing to worn labels, real nameplates and varied lighting.
- Validate WhatsApp, optional cloud recognition and deployment integrations.
- Test the Sentinel ESP32 hardware against real vibration measurements.
- Add stronger production authentication, delivery recovery, monitoring and privacy controls.

Keep .env, runtime databases, Telegram tokens and device credentials private. The repository supplies templates and demonstration data. Sensor alerts are intended for prototype evaluation and require engineering validation before industrial use.

## Contribution and feedback

Feedback on industrial sourcing workflows, OCR accuracy, catalogue coverage and supplier onboarding is welcome. Open an issue in this repository with reproducible observations and avoid including credentials or private supplier information.

---

**SpareSetu — Connecting maintenance needs with nearby spare-parts availability.**
