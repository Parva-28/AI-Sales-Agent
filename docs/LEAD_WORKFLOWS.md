
# Lead exports, segments and enrichment

Restart the backend after updating: startup creates the new `lead_segments` and
`enrichment_jobs` tables without changing existing tables. Refresh the web app.

## Check in the UI

1. Open **Lead Management**, set filters such as **Has phone**, and choose
   **Export Excel**. Open the `.xlsx` file: it includes all matching leads across
   pages, their source links and field provenance. CSV uses the same filters.
2. Enter a **Segment name** and choose **Save as new**. Change your filters,
   refresh the page, then select the saved segment. Its filters return. Use
   **Update segment** to save changed filters, or **Delete segment** to remove
   only the saved view. Select matching leads to add them to a campaign.
3. Choose **Enrich filtered leads**, or select rows and choose **Enrich selected**.
   **Workspace enrichment** shows counts; expand **Recent outcomes** for details.
   A lead detail page also shows its job status and provides an **Enrich** action.

## Processing and limits

- Discovery automatically queues every eligible new lead, replacing the old
  eight-lead limit. Imported/existing leads can be queued using the UI.
- Eligibility: a company name or website and at least one missing contact field.
  Already pending jobs are not duplicated; previously checked jobs require an
  explicit retry from Recent outcomes or the lead detail page.
- The scheduler processes up to four jobs concurrently every 30 seconds.
  `RUN_SCHEDULER=true` must be set on the running API worker. If disabled, the UI
  explains that jobs are saved but waiting. Keep one scheduler instance for now.
- Jobs are persisted. Interrupted work becomes eligible again when its five-minute
  lease expires. Failed website reads retry after two and four minutes, stopping
  after three attempts. Completed checks with no new contacts say **no contacts**.
- Only published website contacts are extracted. Their exact page is recorded in
  field provenance. Existing contacts and edits made during a job are preserved.
  This does **not** verify email deliverability or ownership of a phone number.
- New tables are tenant-scoped and removed when the workspace is deleted.

## Verification

From `backend`, run `.venv/Scripts/python -m unittest discover -s tests -v`.
Tests use a temporary SQLite database and controlled website responses; they do
not place calls, make payments, or modify the application database. Browser
checks use an isolated API and cover actual Excel downloads, saved-filter
restoration and queue feedback at desktop and 390px phone widths.
