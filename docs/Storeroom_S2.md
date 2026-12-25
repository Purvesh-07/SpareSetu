# SpareSetu | Storeroom handover

**JUNCTION 2027 · Metro Buildathon · PS 02 · Twist S2**

The storekeeper retired without leaving a list. Start with an empty register. A physical count builds the first record. Nobody has to remember the part number before recording an unknown item.

## Try it in one minute

1. Open **space/index.html** locally in Chrome or Edge. Choose **Storeroom**. Eight suppliers exist in the simulation, but the local register starts empty.
2. Select **Try a sample find**. Clear the part code, leave the description “Conveyor motor 01”, keep three units at Main store → Rack A → Shelf 2 → Bin 04 and save without ticking the check box.
3. Search for **conveyor**. The row needs a check and cannot issue stock. Choose **Check or edit**, enter **6205-2RS**, enter a shift ID and simulate a physical verification by ticking the box. Save.
4. Open **Sourcing** with **6205-2RS** selected. The local bin appears before the supplier request button. Choose **Locate or issue stock**, then **Issue one**, enter the issuing shift and confirm. Check the remaining two units and expand **History**.
5. Use **Recount or move** when the whole lot changes bins. Record the new count and verify again. Save a handover file, then open it in a different browser with an empty register using **Load handover**. You can also print the full current register.
6. Check **6205-ZZ** in Sourcing. A different suffix never counts as an exact local hit. A missing recorded match means the shelf may need checking. Supplier requests are still available.

## Use at shift change

- Physically label each room, rack, shelf and bin. Use the same short identifiers on the form. Include a machine name or common nickname in the description. Record unknown items separately with a distinctive clue.
- Verify the whole marking, location and count at the shelf. Zero keeps the location on record and removes it from available matches. Keep unconfirmed items out of the issue queue.
- To split a lot, recount the original bin and add the remaining physical stock at its new location. Each entry describes one item in one bin. The history records operator-provided names and times, not independently verified staff identities.
- Stock here is internal. Issuing one unit records a physical withdrawal. It never orders a part, contacts a supplier or changes supplier stock.

## Two ways to run it

**Single-file demo.** Only upload the file inside the space folder as the root index.html of the existing static Hugging Face Space. Use fictional data. This browser stores records locally where allowed. Requests reset on refresh. Reset leaves the register intact. Download JSON before clearing browser storage or switching devices. Restore into an empty register only. Store changes are local to that browser. There is no server sync. If browser storage is blocked, the page warns you to export before closing. Keep backup files private.

**Shared project.** Use the README steps for FastAPI and Streamlit. Choose **Storeroom** in the sidebar. Enter physical counts or choose an existing record to verify, move, issue or inspect its history. The dashboard offers a CSV handover of current records. The API applies the additive migration at startup. It keeps revisions in the project database. Back up the database before upgrading. Demo and live databases remain separate. The browser demo's JSON and dashboard's CSV are distinct formats.

In demo mode the request form displays verified exact matches. The operator also sees matching internal counts on pending requests. The existing chat and Sentinel dispatch paths stay unchanged. No internal location is sent through supplier messages. The feature does not prevent a deliberate external request or guarantee stock that has not been physically checked.

## Updating the existing checkout

Use the complete source folder as a separate install, or apply the provided patch to the clean project based on eb0203a. Stop the application, back up your database and keep the configuration private. With the patch saved to Downloads, run these commands in Windows PowerShell.

~~~powershell
Set-Location C:\Metro_Hack\sparesetu
git status --short
git apply --check "$HOME\Downloads\SpareSetu_S2.patch"
if ($LASTEXITCODE -eq 0) { git apply "$HOME\Downloads\SpareSetu_S2.patch" }
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
~~~

Restart FastAPI and Streamlit. Do not copy private settings or databases into the public Space.

## API for operators

Every route uses the existing X-Admin-Key. The register is separate from the supplier catalogue.

| Route | Result |
| --- | --- |
| GET /storeroom?q=conveyor | Search by marking, descriptive clues, location or operator |
| GET /storeroom?q=6205-2RS&exact=true | Only verified positive counts of that exact code |
| POST /storeroom | Add a count, update with id and revision, or issue one unit |
| GET /storeroom/{entry_id}/history | All versions of a bin entry, newest first |

Count fields are room, rack, shelf, bin, code, description, qty, operator and verified. Leave code blank only for an unverified find with a description. For an issue, send action "issue", id, revision and operator. Stale revisions are rejected. Refresh after a conflict and check the current count before trying again.
