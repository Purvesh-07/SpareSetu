# SpareSetu | Manual build guide for Windows and VS Code

## 1. How long will this take?

With your earlier Telegram, SQLite and OCR experience, budget **12–20 focused hours** to assemble the supplied code, understand the decisions and rehearse the core workflow. At three hours a day, that is about **4–7 days**. A first offline run takes about 5–15 minutes. Writing and debugging the whole core independently could take roughly 50–90 hours. These are planning estimates for one student.

| Session | Work | Allow |
|---|---|---|
| 1 | Extract, run the offline flow, read the database, set up Python | 1–2 h |
| 2 | Launch the API and dashboard, follow a request to SQLite | 2–3 h |
| 3 | Test printed labels, aliases, stock imports and substitutions | 2–3 h |
| 4 | Connect your private Telegram test accounts and verify one winner | 3–5 h |
| 5 | Evaluate images, test edge cases, compare the map and KPIs | 2–4 h |
| 6 | Make a backup, record a fallback demo and rehearse | 2–3 h |

Allow additional time for provider accounts, package installation issues, real inventory permissions and photo collection. As rough extra allowances, budget 2–5 hours for Docker/Postgres, 3–8 for WhatsApp after account access, and 4–10 for a basic sensor bench test. Provider approval and delivery times are outside these estimates.

**Your first goal** is one engineer request, one winning supplier, a blocked late reply and an elapsed time. Add external services one at a time so a failed step has an obvious cause.

## 2. Extract once, without touching Stage 8

1. Save **SpareSetu_Blueprint_Source.zip** to Downloads. Right-click the ZIP and choose **Extract All**. As the destination, use a new folder called **SpareSetuBuild** inside your user folder. With your Windows account this is C:\Users\Purvesh\SpareSetuBuild.
2. Open the extracted **sparesetu** directory in VS Code using File → Open Folder. Check that you see app, dashboard, tests, README.md and offline_demo.py together. If Explorer shows a compressed-size column or the address contains .zip, return to the extracted folder.
3. Your previous C:\SpareSetu folder stays separate. Do not move sparesetu.db, bot.py or old setup scripts into this new project. The new schema stores businesses independently of part numbers. An old /claim registration does not carry over.
4. Open Terminal → New Terminal → PowerShell. All commands below start at the extracted project root. If you chose the suggested path, run the following.

~~~powershell
Set-Location "$HOME\SpareSetuBuild\sparesetu"
Get-Location
Test-Path .\app\main.py
Test-Path .\offline_demo.py
python --version
python offline_demo.py
~~~

Both path checks should print True. The terminal should show three waiting suppliers, a blocked late response, WINNER Demo Industrial Shop, an alternative awaiting review and a simulated sensor request. The script creates a temporary database, runs quickly, then exits without opening a browser. The file Practice.cmd performs this same check. You need no Gemini key, Telegram token, internet, Docker or electronics for it.

**Learning exercise.** Open offline_demo.py. The first call to create opens a request. One holder declines. The next accepts. A third tap raises an error that the script catches. The second request offers a different suffix, which needs an engineer decision. All timings in this scripted example are artificial.

## 3. Build a project-specific Python environment

Your earlier python command worked with 3.14.7. Start there. These commands use the environment's exact executable so you do not need to change the PowerShell execution policy.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe setup_local.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

The last two commands create a private .env and run the tests. setup_local.py does not overwrite an existing .env. The generated admin key, device key and webhook secrets are private. Keep .env out of Git, screen recordings and ZIPs. VS Code → Python: Select Interpreter → choose .venv\Scripts\python.exe.

**If a dependency has no compatible wheel**, keep your existing Python installed. Install Python 3.12 or 3.13 alongside it from python.org. Use the actual path to that interpreter to create a separate virtual environment. The py launcher on this computer previously did not list an installation, so do not depend on py -3.12 being available. Example if you installed into the default Python312 folder:

~~~powershell
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv312
.\.venv312\Scripts\python.exe -m pip install -r requirements.txt
~~~

Then use .venv312 instead of .venv in the following commands. A DNS or network error reaching pypi.org requires a connected network. Changing Python versions alone will not fix a blocked package download.

**Check the test report.** The Windows build ran 24 core checks. The three web and Excel checks were skipped where dependencies were unavailable. After installation, look for any skipped or failed tests in your own run. The Telegram and WhatsApp adapter tests use fabricated messages.

## 4. Start the web project in two VS Code terminals

Keep MODE=demo and DATABASE_URL blank. Leave the previous Stage 8 bot alone for practice. The two terminals must be in the same new project folder.

### Terminal A — FastAPI

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Leave it running. Visit http://127.0.0.1:8000/health. Look for ok=true, mode=demo and channel=demo. The initial run creates practice.sqlite3. The SQL scripts and sample inventory run automatically. Use one API worker. Do not start another copy of the same server.

### Terminal B — Streamlit

~~~powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
~~~

Open http://127.0.0.1:8501. You should see **Live requests**, **Map**, **Stock registry** and **Performance**. The API serves data on port 8000. The browser interface is on 8501. Keep both terminals open. Ctrl+C stops each service. Restart both after changing .env.

### Optional terminal C — check the running API

~~~powershell
.\.venv\Scripts\python.exe -m tests.smoke_api
~~~

This creates one practice request and two competing replies against your running server. It is expected to print PASS and the request ID. It changes practice metrics. The script refuses to run against a live server.

## 5. Manually prove the full flow

### Exact code and first-confirmation lock

1. In Live requests, enter 6205-2RS and select line down. Click **Confirm and send practice request**.
2. Expect three waiting exact-code listings, plus possible queued candidates. Check each reason and distance. The list is a simulation.
3. Select No for one exact supplier and Yes for another. Verify the winning holder, contact, elapsed time and closed remaining offers. Click Performance and check the confirmed count.
4. Enter A42 and check that it maps to A-42. Try 6205-2RS-C3. The additional suffix should prevent automatic confirmation. A search hint has no authority to send a request.
5. Test the timers. Normal requests initially invite two holders, expand after 60 seconds and expire after 15 minutes. Line-down requests invite three, expand after 20 seconds and expire after five minutes. A wave can expand immediately when everyone declines. Expansion uses up to five ranked holders inside the search radius.
6. On Map, the origin is blue. Candidate holders are orange and the selected holder is green. Coordinates are fictional and distances are straight-line estimates. Map tiles and external map links may require internet. The table still gives coordinates.

### Conditional alternative

Request 6204-2RS using the original seed stock. A shop lists 6204-ZZ. Click **Offer**. The job must remain pending until the engineer accepts the lead. Reject it once, then repeat and accept. The selected code must be shown separately from the requested code. In a real application, obtain the actual product label and verify all relevant manufacturer specifications before use. The code does not certify replacements.

### Inventory and ledger

1. In Stock registry, select file. Upload data/demo_stock/additional.csv. Click **Validate and preview**. Only **Save reviewed stock** writes to the database. Repeat 6205-2RS and look for H9.
2. The required headers, in order, are id,name,area,lat,lon,contact,code,qty. Use one holder ID for many parts. Keep profile fields consistent. Saving the same ID and code updates the existing quantity. A reused ID also updates its display name, coordinates and contact. Review carefully.
3. XLSX uses the active worksheet and the first eight columns. Keep values plain, with no merged headers or formulas. Maximum 500 rows and 2 MB per registry file. Use the sample CSV as the template.
4. Select ledger. Upload data/demo_stock/ledger.png and click **Read draft locally**. Verify 6205-2RS × 8, 6204-ZZ × 2 and A-42 × 7. Enter an unused ID such as H10 and its fictional profile, review each row, preview and save. The ledger reader expects one code and one quantity per line. Correct or remove unreadable rows.
5. Voice stock drafts require the optional local speech model. You must enter the quantity yourself. For direct editing, use manual and re-enter the same holder ID, profile and part code. Set quantity to zero to mark unavailable.

## 6. Test photos and voice before using real material

Your working Tesseract installation can be reused. From the root:

~~~powershell
& 'C:\Program Files\Tesseract-OCR\tesseract.exe' --version
.\.venv\Scripts\python.exe -m tests.run_photo_eval
~~~

If the executable is elsewhere, set TESSERACT_CMD in .env to the full executable path. In Live requests expand **Read a label or a voice note**, upload data/test_photos/label.png, leave cloud processing unchecked and select **Read media**. Check every character. Only then click the send button.

Six synthetic positives and two negatives are included. In the local run, four positives matched and both negatives were rejected. The two ZZ labels looked like 22 to OCR. The bot asks for manual entry in that case. The evaluation command deliberately returns a failure exit status for missed positives. The main unit tests should still pass. No result here establishes field accuracy.

For a field evaluation, collect at least 40 approved photos across different lighting conditions. Create another directory with the photos and a UTF-8 truth.csv with columns filename,expected. Use UNKNOWN for deliberately unsupported or unmarked photos. Keep a separate test set after tuning. Run the evaluator against your new folder.

~~~powershell
.\.venv\Scripts\python.exe -m tests.run_photo_eval .\data\field_photos
~~~

Check top-1, top-3, rejections, unreadable labels and wrong matches. Top-3 here measures whether the correct code appears among the first three OCR matches. The recognizer is not a calibrated confidence model.

**Optional Gemini.** Put your own key in GEMINI_API_KEY only if you want external processing. Verify model access and billing in Google AI Studio. On the dashboard you explicitly select cloud processing. In chat an unmatched photo or unconfigured local speech path offers a separate upload button. Only send authorized, non-sensitive demo media. Free-tier inputs may be reviewed. Cloud input in this version expects JPEG photos or OGG voice notes. An uncertain, missing or unknown code will not authorize a supplier broadcast. A component with no visible code may yield only a category.

**Optional local speech.** Install the separate requirements below on a compatible Python environment and set WHISPER_MODEL to small or a local compatible model directory. The first use of a model name may download weights. Use a short voice note. Spoken digits and letter suffixes can be misread. Always check the returned code.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-speech.txt
~~~

## 7. Connect the Telegram accounts you used earlier

Use only a private test bot and participating teammates. This step sends real messages. Stop the previous bot and both new servers before switching. Telegram permits one polling process for this token. If a webhook is configured, remove it through the provider's documented procedure before choosing polling.

1. In the new .env set MODE=live, CHANNEL=telegram, TELEGRAM_POLL=1 and TELEGRAM_BOT_TOKEN to your own token. Keep DATABASE_URL blank. An existing process environment variable takes precedence over the file. Do not paste credentials into the chat or commit the file.
2. Restart both terminals from Section 4. Check /health for live and telegram. The native version creates a separate live.sqlite3 with an empty supplier registry. The catalogue is available. The demo holders are not copied. Your old account mappings were specific to the previous schema.
3. Sign in to the local dashboard with ADMIN_KEY from .env. In Stock registry, import only listings you are authorized to use. For a closed rehearsal you may import data/demo_stock/stock.csv as a clearly labelled simulated dataset. Addresses remain unlinked until an operator checks them.
4. On the supplier phone, open your bot privately, press Start and send /id. Verify the account with the teammate. In the dashboard select Stock registry → file, scroll to the linking form, enter H1 and the numeric chat ID, and click Link account. The same H1 account covers all H1 stock rows. There is no public /claim. Use a separate teammate for H2.
5. From a different engineer account, privately send LINE DOWN 6205-2RS, or send a clear label photo with line down as its caption. Approve the proposed code. The supplier taps Yes. The engineer should receive the winning profile, area, contact, map link and elapsed time. A second Yes cannot replace the winner.
6. Send a location first if you want to override the configured origin for that chat session. Sessions expire after ten minutes. Check /status followed by a space and the request ID. Use /cancel followed by the same ID to cancel a pending request. To return to simulated data, stop both servers, restore MODE=demo and restart them.
7. Share actual pickup photos and verify handover separately. The software records a sourcing lead. It does not track mechanical installation or payment.

## 8. Read and rebuild the code manually

If you want to learn the code by rebuilding, work in a second folder and keep the downloaded reference unchanged. Create matching directories and copy each file in the order below. Preserve the package files named __init__.py. Run commands at the project root, never inside an individual module directory.

| Build step | Files to trace | Checkpoint |
|---|---|---|
| A. Input and catalogue | app/config.py, data/seed_catalogue.csv, app/knowledge/catalogue.py, decode_bearing.py, equivalence.py | See why A42 is accepted but A44 is different. |
| B. Recognition | app/understanding, app/registry/ledger_ocr.py | Run python -m unittest tests.test_equivalence -v using the project interpreter. |
| C. Persistence | app/db/models.py, migrations, seed, app/registry/importer.py, freshness.py, data/demo_stock | Follow one business ID to multiple stock items. |
| D. Selection | app/matching/geo.py and ranker.py | Run python -m unittest tests.test_ranker -v. Change one demo coordinate in a copy and compare the score. |
| E. Dispatch | app/dispatch, app/kpi, app/sentinel | Run python -m unittest tests.test_end_to_end -v and python offline_demo.py. Trace the pending condition in lock.py. |
| F. Chat | app/channels/base.py, telegram.py, whatsapp.py | Run python -m unittest tests.test_channels -v. Follow an inbound update ID into the deduplication table. |
| G. Integration | app/main.py, dashboard/app.py, .streamlit, requirements.txt | Start the two terminals. Inspect /docs at port 8000. Run the smoke check. |
| H. Packaging | Dockerfile, docker-compose.yml, firmware/sentinel, docs | Add only the deployment and hardware tracks needed for your presentation. |

## 9. Optional deployment tracks

### PostgreSQL using Docker Compose

Native SQLite and Compose are separate launch paths. Stop local processes on ports 8000 and 8501. Install Docker Desktop with Linux container support, start Docker and keep .env in demo mode. Run from the repository root.

~~~powershell
python setup_local.py
docker compose build
docker compose up
~~~

Use the same two localhost URLs from Section 4. Stop with Ctrl+C and run docker compose down to remove the containers while keeping the named database volume. Avoid deleting the volume if you want to preserve records. The mode guard prevents mixing practice data and live channels in a single database. For separate live storage, use a distinct Compose project name, for example docker compose -p setu_live up --build after stopping the previous project and setting live mode.

The default Compose image uses ordinary PostgreSQL. Haversine ranking and string search work without extensions. To try optional PostGIS and pgvector, use a dedicated PostgreSQL server with both extensions installed and a role allowed to initialize them. Set DATABASE_URL in the native .env to that database, install requirements-search.txt, then run python -m app.knowledge.semantic with the virtual environment interpreter. The command initializes the schema and indexes the demo descriptions. Only after it succeeds, set USE_POSTGIS=1 and USE_VECTOR=1 and restart. The optional encoder may download model weights. Vector hints never grant approval for a substitution.

### WhatsApp or Telegram webhooks

Telegram polling is enough for the core demo. Webhook testing requires a public HTTPS address that forwards only the intended callback path to your API. Keep all dashboards, admin routes and keys private. Use a controlled test business, approved recipients and current provider settings. No public endpoint or provider account is created by the project.

- For Telegram set TELEGRAM_POLL=0, restart, register /webhook/telegram with the Bot API setWebhook method and use TELEGRAM_SECRET as secret_token. The adapter checks the Telegram secret header. Do not run an old poller alongside it.
- For WhatsApp select MODE=live and CHANNEL=whatsapp. Use a different database, e.g. set DATABASE_URL=whatsapp.sqlite3 for the native path. Configure WA_PHONE_ID, WA_ACCESS_TOKEN, WA_APP_SECRET, WA_VERIFY_TOKEN and WA_GRAPH_VERSION from the Meta developer console. Use the supported version in vNN.N format. Restart, configure the callback ending in /webhook/whatsapp, enter the matching verification token and subscribe to messages.
- The adapter implements verification, HMAC signature checks and interactive replies. Both test participants should message the business first and use /id before linking. The current sender uses service-window text and interactive buttons. It does not initiate approved templates outside that window. Confirm current Meta requirements, eligibility and costs. Validate the actual channel before including it in a live presentation.

### ESP32 and ADXL345 stretch activity

Try the replay on the running native practice API first. This sends 30 baseline and three high windows. The first replay on a fresh database should generate one urgent motor-01 request. Further alerts are suppressed for 15 minutes. A synthetic deviation does not diagnose bearing damage.

~~~powershell
.\.venv\Scripts\python.exe -m tests.replay_sensor
~~~

For hardware use a separate, stationary, USB-powered ESP32 development board and a 3.3 V compatible ADXL345 breakout. Disconnect power before wiring. Connect VCC to 3V3, GND to GND, SDA to GPIO21, SCL to GPIO22, CS to 3V3 and SDO to GND for 0x53. Confirm your breakout's labels and supply requirements. No mains equipment or moving rig is required.

Open firmware/sentinel/sentinel.ino in Arduino IDE with the ESP32 board package. Copy secrets.example.h to secrets.h beside the sketch. Enter private test Wi-Fi credentials, the practice device key and the laptop's private LAN address in FEATURE_URL. The ESP32 cannot reach the laptop at 127.0.0.1. For this private experiment only, run the native demo API bound to the laptop's specific private IP and update API_URL to that same address for Streamlit. Restore both to 127.0.0.1 afterwards. The sketch uses plain HTTP, so keep real keys and production networks out of this experiment. The dashboard should stay on localhost.

Upload to the correct ESP32 port, open Serial Monitor at 115200 and wait for baseline readings. A small hand movement of the loose sensor board provides a simulation. The sketch reports Z-axis AC RMS and kurtosis over 1,024 samples. The server uses a rolling baseline and RMS deviations. SENSOR_OWNER defaults to blank. Leave it blank in live mode to prevent sensor-triggered external requests.

## 10. Troubleshooting and final rehearsal

| Symptom | What to check |
|---|---|
| Python cannot open a file under Temp or .zip | Extract All, open the inner sparesetu folder and rerun the two Test-Path checks. |
| No module named app | Return to the root and use python -m commands. |
| No module named fastapi or streamlit | Use the same .venv executable for pip, Uvicorn and Streamlit. Run pip check. |
| Address already in use | Stop your earlier instance with Ctrl+C in its own terminal. |
| Dashboard says API unreachable | Open /health, check terminal A and compare the port to API_URL. |
| 403 on an admin route | Check ADMIN_KEY, restart both services and use the X-Admin-Key header. Never post the key in screenshots. |
| No linked stock | Verify the active database, holder ID, account link, positive stock, radius, selected channel and that the engineer has a different account. |
| Telegram polling conflict | Stop duplicate pollers. Check webhook status. |
| No OCR match | Rotate the image, crop to the printed code, check every suffix or enter the complete code manually. |
| Gemini fails | Check model access, key, quota and JPEG/OGG format. A local OCR result or typed input still works. |
| A new listing fails CSV import | Use the exact header, valid coordinates, integer stock and a known catalogue code. |
| Database mode mismatch | Choose a fresh file or separate Compose project. Keep the existing records. |

Rehearse docs/demo_script.md twice. Save one recording and a backup of your code before the event. Stop writers before backing up local SQLite files. Keep database copies and credentials private. Read docs/VERIFICATION.md for exactly what was and was not exercised.

## Primary references

- Python environments — https://docs.python.org/3/library/venv.html
- FastAPI and test client — https://fastapi.tiangolo.com/tutorial/first-steps/ and https://fastapi.tiangolo.com/tutorial/testing/
- Streamlit — https://docs.streamlit.io/get-started/installation/command-line and https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment
- Docker Compose — https://docs.docker.com/compose/how-tos/startup-order/
- Telegram Bot API — https://core.telegram.org/bots/api
- WhatsApp Cloud API — https://developers.facebook.com/docs/whatsapp/cloud-api/guides/send-messages
- Gemini — https://ai.google.dev/api/generate-content and https://ai.google.dev/gemini-api/terms
- Tesseract and Whisper — https://tesseract-ocr.github.io/tessdoc/Installation.html and https://github.com/SYSTRAN/faster-whisper
- PostgreSQL options — https://postgis.net/docs/ST_DWithin.html and https://github.com/pgvector/pgvector
- Sensor datasheet — https://www.analog.com/media/en/technical-documentation/data-sheets/adxl345.pdf
- ESP32 I2C — https://docs.espressif.com/projects/arduino-esp32/en/latest/api/i2c.html
