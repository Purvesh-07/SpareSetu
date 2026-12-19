# SpareSetu • three-minute demo

Before presenting, choose practice mode. Start the API and dashboard. Verify the eight demo businesses. Use a fresh practice database or record starting metrics. Keep the private settings off screen.

| Time | Presenter | Action and evidence |
|---|---|---|
| 0:00–0:20 | “A conveyor is down in Hingna. We need a specific bearing. The problem is finding who can confirm it quickly.” | Show the sample inventory and identify it as simulated. |
| 0:20–0:45 | “Here is the label. The engineer checks the full suffix before we notify anyone.” | Read data/test_photos/label.png. Check 6205-2RS, select line down, send. |
| 0:45–1:15 | “The ranking combines stock evidence, proximity and response history.” | Read the first two holder reasons. Decline one offer. Select Yes on a different exact listing. Show the elapsed clock stopping and the other offers closing. |
| 1:15–1:45 | “A similar marking raises a question.” | Type 6204-2RS. The 6204-ZZ listing is a review candidate. Click Offer, show the difference, then Reject. Cancel if still pending. |
| 1:45–2:10 | “A small dealer can contribute a spreadsheet.” | Preview and save additional.csv. Repeat 6205-2RS. Show H9 in the ranking. |
| 2:10–2:40 | “We can measure the interval from intake to accepted lead.” | Show Performance and Map. State real measured timings only. Explain sample locations, simulation and the limits of OCR. |
| 2:40–3:00 | “Next we would test against authorized local inventory and real label photos.” | Report the test-set size, misses and false matches. Show the optional simulation only if time permits. |

## Recovery

If the internet fails, keep the local API and Streamlit processes running. Use typed input or local Tesseract. Coordinates and the registry work without external map tiles. If the web stack fails, run python offline_demo.py in the extracted folder. That script uses a temporary database and simulated responses. Never describe the scripted time as an actual response from a shop.

## Questions to rehearse

- How are simultaneous confirmations handled? An atomic update checks pending status inside a write transaction. The first valid reply wins. Later responses cannot replace it.
- What if a similar bearing is inappropriate? The alternate is shown with the differing suffix. Acceptance means permission to inspect the lead. The engineer still checks manufacturer specifications and the physical part.
- What happens when no one replies? Urgent requests widen after 20 seconds and expire after five minutes. Normal requests widen after one minute and expire after fifteen minutes. A fully declined batch can widen earlier.
- How strong is the evidence? Synthetic tests exercise software behavior. They cannot establish field accuracy, true stock, actual route time, or savings.
