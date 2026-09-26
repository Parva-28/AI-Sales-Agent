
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
   A lead detail page shows the **Contact Discovery** section (below).

## Processing and limits

- **Add lead** accepts a phone or email, or neither when a company name and
  website are given; such a lead is queued for contact discovery at once.
- Every lead saved without an email or phone is queued automatically: discovered,
  imported, added by hand, from a CRM or through the API (`CONTACT_DISCOVERY_ON_SAVE`).
  Existing leads can be queued from the UI.
- Eligibility: a company name, company website or company email address, and at
  least one missing contact field.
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
`tests/test_contact_discovery.py` serves every website, search and Hunter answer
from a fake web (mock transport and fake DNS), so nothing leaves the machine.
Tests use a temporary SQLite database and controlled website responses; they do
not place calls, make payments, or modify the application database. Browser
checks use an isolated API and cover actual Excel downloads, saved-filter
restoration and queue feedback at desktop and 390px phone widths.

## Contact discovery

The **Contact Discovery** section sits at the top of every lead page. It shows
what the lead lacked when it was generated (**Email missing** / **Phone missing**),
what was found afterwards, by which tool, from which page, when, and how far it
is verified. Everything on it is read from the database, so it survives a refresh.

### How a run works

1. **Website.** The lead's own website is used first, unless it is a directory
   or social profile. Otherwise the domain of the lead's company email, then
   candidates from Clearbit's free company autocomplete (exact name only) and,
   when `TAVILY_API_KEY` is set, a Tavily web search. A candidate is used only if
   its homepage matches the company name, its domain, the lead's location or,
   most decisively, a phone or email the lead already has. Two equally good
   matches are shown as **Which of these is the company's website?** instead of
   being guessed between. With no search key and no directory match, the page
   says so and asks for the website.
2. **Website Contact Scraper** (`services/contact_scraper.py`). Plain HTTP and
   HTML parsing, no browser. It reads the homepage plus up to five contact, team,
   about or footer-linked pages, one at a time, and follows a same-site frame.
   It reads `mailto:`/`tel:` links, visible text and schema.org data, normalises
   Indian numbers to +91, and drops placeholders, fax, GSTIN/CIN numbers and
   website-software addresses. Robots.txt is obeyed (RFC 9309). Logins, CAPTCHAs,
   HTTP 401/403 and Cloudflare-protected addresses are reported, never bypassed.
3. **Who it belongs to.** A number in the site footer or on several pages is the
   company's line, even beside a person's name. A contact becomes a **direct
   contact** only when the page ties it to the lead's own person (structured
   data, or listed beside their name and nowhere else). Role mailboxes (`info@`,
   `sales@`, `hr@`, `sports.officer@`) are company email. Another named person's
   address, or one on a different domain, is a candidate for review.
4. **Hunter fallback** (optional, `HUNTER_API_KEY`). Only when the email is still
   missing: Email Finder for a named prospect, else a Domain Search for at most
   `HUNTER_DOMAIN_SEARCH_LIMIT` generic addresses. The free `/account` call is
   checked first, so nothing is spent when credits are gone. Results are labelled
   **Found via Hunter API** and keep Hunter's own verification status.
5. **Writing back.** Only empty fields are filled, one per field. The rest are
   shown under **Other contacts found on the company website**. Provenance goes to
   `Lead.field_sources` (`company_website:<page>` or `hunter_api:<domain>`) and
   every contact's evidence to `discovered_contacts`. Nothing is sent or dialled,
   and campaign auto-enroll skips phones found this way.

States shown: enriched, partially enriched, needs review, no public contact,
**could not inspect this JavaScript-rendered website** (the scraper saw only an
empty page shell, which says nothing about whether contacts are published),
website blocked, website unreachable (retried three times), website not found,
website discovery needs configuration, ambiguous or unconfirmed website, and
not enough identity to search. A **Tools** line at the top of the section says
which tools this server has: the Website Contact Scraper always, Tavily and
Hunter only when their keys are set (otherwise "not configured"). **Discovery activity** lists every step the job
took, which tools ran, the pages read and what each found.

Verification is shown separately and never inferred: a listed email is **Not
verified** (deliverability unknown), a phone is **Format checked only**
(ownership and reachability unknown), and Hunter's status is shown as Hunter's.
**Found in multiple sources** means two tools agreed (scraper and Hunter); a
site repeating its footer is shown as **Seen on N pages**.

### Deploying

1. Deploy the branch. Migration `0020_contact_discovery` adds seven nullable
   columns to `enrichment_jobs` and two tables, `discovered_contacts` and
   `enrichment_cache`. It runs on startup with `RUN_MIGRATIONS_ON_STARTUP=true`,
   or `alembic upgrade head` as a deploy step. Existing rows are not changed.
2. No key is needed for the Website Contact Scraper. Optional: `TAVILY_API_KEY`
   (website search), `HUNTER_API_KEY` (email fallback). Both are backend-only.
3. `RUN_SCHEDULER=true` (or `IN_PROCESS_WORK=true`) starts a queued search at
   once; otherwise the `enrichment` job picks it up within 30 seconds.
4. Roll back by redeploying the previous build; the new columns and tables are
   ignored by it. `CONTACT_DISCOVERY_ON_SAVE=false` stops automatic queueing
   without a deploy.

### Limits

- JavaScript-only sites show no text to a plain HTTP reader. The run says so;
  no headless browser is installed (a renderer such as Crawl4AI would need
  Playwright and Chromium on the host).
- Direct personal contacts are found only when a site publishes them beside the
  person's name, or through Hunter's Email Finder. Most Indian SME sites publish
  company switchboards and role mailboxes, which are labelled as such.
- Tavily's free tier is 1,000 searches a month, Hunter's 50 credits. Searches,
  site readings and Hunter answers are cached (`enrichment_cache`) to spare both.
