# SpareSetu

**Metro spare parts management and shift handover**

Junction 2027 Metro Buildathon · PS 02 · Missing Spare Part · Twist S2 · Nagpur, India

[Open the interactive demo](https://huggingface.co/spaces/Purvesh-07/SpareSetu) · [Try the storeroom](#try-the-storeroom) · [Run locally](#run-locally) · [Test results](#test-results)

SpareSetu helps maintenance crews find verified spares on site, confirm availability with nearby suppliers and leave a searchable record for the next shift.

## The missing spare part

A conveyor stops. The maintenance team needs a `6205-2RS` bearing. The storekeeper who knew every shelf has retired, and nobody wrote down where the spares were kept.

The S2 challenge starts with an empty register. A technician can record three bearings by location and machine name even if the label is unreadable. The next shift can find that clue, verify the full code and withdraw a bearing. If the shelf is empty, the same code starts a supplier search.

## Try the storeroom

Open the [browser demo](https://huggingface.co/spaces/Purvesh-07/SpareSetu) and select **Storeroom**. This walkthrough uses fictional stock and takes about a minute.

| Step | What to do | What to check |
| --- | --- | --- |
| 1. Record a find | Choose **Try a sample find**. Clear the part code, keep `Conveyor motor 01` and the count of **3**, leave the checkbox unticked and select **Save count**. | Search for `conveyor`. You can find the row, but you cannot issue a unit yet. |
| 2. Verify the label | Choose **Check or edit**, enter `6205-2RS`, enter a shift ID under **Counted by**, tick the box to simulate a shelf check and save. | The verified location is **Main store → Rack A → Shelf 2 → Bin 04**. |
| 3. Find and issue | Open **Sourcing**, select `6205-2RS` and choose **Locate or issue stock**. Select **Issue one**, enter a shift ID and select **Confirm issue**. | The count falls to **2**. Open **History** to see the changes. |
| 4. Hand over | Choose **Save handover**. To try a restore, open the demo in a different browser with an empty register and choose **Load handover**. | The next shift can search by machine name and recover the bin and remaining count. |

**Try a different suffix.** Select `6205-ZZ` in **Sourcing**. The `6205-2RS` bin should no longer appear as an exact match. A missing match means the register has no verified, positive count for that code. An unchecked shelf may still contain the part.

**Try a supplier request.** Select `6205-2RS` and **Line down**, then choose **Send practice request**. Answer **No** for the first supplier and **Yes** for the second. The demo shows the selected supplier and closes the other offers. Issuing internal stock and contacting suppliers are separate actions.

## Choose a version

| | [Browser demo](space/index.html) | [Local dashboard](dashboard/app.py) |
| --- | --- | --- |
| Best for | A quick walkthrough without installation | Testing the API, persistent register and sourcing workflow |
| Storage | Browser storage where permitted. Practice requests reset on refresh. | SQLite by default. Operators using the same backend share the register. |
| Shift handover | Download JSON with history and restore into an empty register | Download a CSV snapshot of current counts. The database keeps revision history. |
| Supplier replies | Simulated in JavaScript | Simulated in demo mode. Live messaging requires separate configuration. |

The public Space runs a standalone HTML file. It has no Python server and does not sync with the local dashboard. Use sample data and save a handover before switching browsers or clearing storage. The CSV and JSON formats are different.

## How it works

The local Python application uses a Streamlit dashboard, a FastAPI service and SQLite. The storeroom records physical counts separately from supplier inventory.

```mermaid
flowchart LR
    subgraph ui["Streamlit dashboard"]
        shelf["Storeroom"]
        desk["Live requests"]
    end
    subgraph api["FastAPI"]
        register["Bin counts and history"]
        rank["Catalogue and supplier ranking"]
        dispatch["Timed offers and confirmation"]
    end
    shelf -->|Count, move or issue| register
    desk -->|Exact stock lookup| register
    desk -->|Send request| rank
    sensor["Sentinel vibration alert"] --> rank
    rank --> dispatch
    dispatch -->|Selected lead| desk
    register <--> db[("SQLite")]
    dispatch <--> db
```

- **[Storeroom](app/registry/storeroom.py)** accepts a description before a code is known. Only a verified entry with stock remaining can be issued. Each update checks the record revision, so two operators cannot both issue the same last unit from an old count.
- **[Identification](app/understanding/ocr.py)** uses Tesseract to read printed labels. The operator confirms the full marking against a [62-entry sample catalogue](data/seed_catalogue.csv). The **Stock registry** also accepts CSV and Excel supplier lists.
- **[Supplier ranking](app/matching/ranker.py)** groups exact matches first, conditional alternatives second and category inquiries last. Within each group, the score weights match quality (35%), proximity (25%), reply history (15%), inventory freshness (15%) and an illustrative trust value (10%). Distance is straight-line distance.
- **[Confirmation](app/dispatch/lock.py)** closes competing offers when the first valid confirmation wins. Conditional alternatives require review. The result is a supplier lead. The engineer still needs to check compatibility and arrange collection.
- **[Sentinel](app/sentinel/rules.py)** uses 30 baseline vibration readings and checks for three consecutive high readings. A configured machine can trigger a sourcing request subject to a cooldown. The replay uses synthetic data. The [ESP32 sketch](firmware/sentinel/sentinel.ino) is provided for hardware testing.

The [messaging adapters](app/channels/) support Telegram and WhatsApp. PostgreSQL, PostGIS, Gemini, speech transcription and semantic search are optional integrations with separate setup requirements. The walkthrough uses none of these services.

## Run locally

### 1. Clone and try the offline example

With Git and Python installed, run these commands from a terminal. The example uses the Python standard library and a temporary database. It needs no credentials and sends no messages.

```bash
git clone https://github.com/Purvesh-07/SpareSetu.git
cd SpareSetu
python offline_demo.py
```

Use `python3` if that is your Python command. Look for a winning supplier, a blocked late reply and a practice request from the sensor replay.

### 2. Set up the dashboard

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_local.py
```

**Linux or macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python setup_local.py
```

[Setup](setup_local.py) creates a private `.env` from [.env.example](.env.example) and preserves any existing configuration. Check that `MODE=demo` before practicing. Keep credentials, database files and real stock records private. Back up an existing database before starting the updated API, which applies the [storeroom migration](app/db/migrations/002_storeroom.sql) on startup.

Install [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) separately for photo and printed ledger recognition. Manual entry works without it.

### 3. Start both services

Open two terminals in the repository root. The commands below use PowerShell. On Linux or macOS, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python` in each command.

**Terminal 1 · FastAPI**

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 · Streamlit**

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true
```

Check the [API health response](http://127.0.0.1:8000/health) for demo mode, then open the [dashboard](http://127.0.0.1:8501). The [API reference](http://127.0.0.1:8000/docs) lists the available endpoints.

In **Storeroom**, save a verified count for `6205-2RS`. In **Live requests**, type that code or upload the [sample label](data/test_photos/label.png) and confirm the marking. Check that the bin appears before sending a practice request. To explore external inventory, preview the [sample CSV](data/demo_stock/additional.csv) in **Stock registry**.

## Test results

On Windows with Python 3.14.7, **34 of 34 automated tests passed** on the S2 source snapshot (`98b24ce`). The [seven storeroom tests](tests/test_storeroom.py) cover unknown finds, verification, moves, persistence, conflicting updates, API access and dashboard lookup.

Run the suite from the repository root after installing the dependencies.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

| Separate check | PowerShell command | Observed behavior |
| --- | --- | --- |
| Label recognition with Tesseract | `.\.venv\Scripts\python.exe -m tests.run_photo_eval` | Recognized 4 of 6 known labels and rejected both unknowns. Missed `6204-ZZ` and `6205-ZZ`, so the evaluator exits with a failure status. |
| Offline sourcing and sensor replay | `python offline_demo.py` | Blocked a late confirmation and created a practice request from simulated vibration readings. |

To replay readings against a running demo API, use `.\.venv\Scripts\python.exe -m tests.replay_sensor` with a fresh sensor history and a clear cooldown.

## Limits and next steps

**Time to match** measures the interval from request intake to a confirmed lead. Collection, repair time and downtime savings require separate field measurements. The demo uses fictional suppliers and simulated readings. An operator enters the shift ID, so history alone cannot verify staff identity.

Next steps include testing shelf counts across real shift changes, checking worn labels under varied lighting, validating supplier data and testing the sensor on physical equipment. A shared deployment also needs individual access controls, backups and monitoring.

[Storeroom and API guide](docs/Storeroom_S2.md) · [Manual setup and Telegram](docs/SpareSetu_Manual_Build_Guide.md) · [Verification notes](docs/VERIFICATION.md) · [Demo script](docs/demo_script.md) · [Hindi and Marathi script](docs/demo_script_hindi_marathi.md)
