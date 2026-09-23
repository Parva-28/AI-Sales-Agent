# KHOJ.AI — demo video runbook

How to read this file:

- SAY: — speak this out loud, roughly word for word. These are the only lines you say.
- DO: — do this on screen. Don't say it.
- NOTE: — background for you. Never spoken, never shown.

Goal: one cut, about 4½ minutes, built around the feature that wins the room — an AI voice agent that calls a real prospect about a real public requirement, qualifies them, and books the follow-up.

The story in one line: KHOJ.AI finds real buying signals published in public, works out why each one fits, and then calls the prospect itself — in the prospect's language — and hands your team a qualified, scheduled follow-up.

NOTE: Everything in this video is real: real posts, real links, a real phone call. Nothing is seeded.

NOTE: The workspace starts empty. There are no leads, no calls and no discovery history in the Futurrizon account — every row a judge sees is created on camera by a real discovery run. That is the strongest answer to "is this mock data?" there is, and it costs you one cut: the run takes two to three minutes, so you keep recording and trim the wait in editing.

---

## 1. Before you press record

Work down this list. It takes about 15 minutes and removes every failure we have hit so far. Nothing in section 1 is spoken.

### 1.1 Put the server on the public internet

Twilio has to reach your laptop, or the prospect hears "we could not reach your server".

```bash
# 1. start a tunnel (keep this window open for the whole recording)
cloudflared tunnel --url http://localhost:8000
#    download once from:
#    https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe

# 2. copy the https://<something>.trycloudflare.com line it prints into backend/.env
#    PUBLIC_BASE_URL=https://<something>.trycloudflare.com

# 3. restart the backend — settings are read once at startup, --reload does NOT pick up .env
#    Ctrl+C, then:
python -m uvicorn app.main:app --reload --port 8000

# 4. verify
curl http://localhost:8000/api/v1/health     # expect "status":"healthy", ai_configured:true
```

NOTE: If your own browser cannot open the tunnel URL, ignore it. Some home routers fail to resolve fresh trycloudflare.com names. Twilio uses public DNS and reaches it fine. The local health check above is the one that matters.

- [ ] Tunnel running, URL pasted into `backend/.env`
- [ ] Backend restarted after saving `.env`
- [ ] `/api/v1/health` returns 200

### 1.2 Empty the workspace

The account keeps its login, its business profile and its approval — only the discovered data goes.

```bash
cd backend
PYTHONPATH=. .venv/Scripts/python scripts/reset_demo_workspace.py --email <your Futurrizon login>
#   prints what it would delete and changes nothing
PYTHONPATH=. .venv/Scripts/python scripts/reset_demo_workspace.py --email <your Futurrizon login> --yes
```

It removes leads, calls, discovery runs, enrichment jobs and the notifications and usage counters that pointed at them. Run it again between takes — that is what it is for. Copy `backend/ai_sales_agent.db` somewhere safe first; a delete cannot be undone.

- [ ] Lead Management shows the empty state: "No leads match — run a discovery, import your own list…"
- [ ] Lead Discovery shows no history and no progress card
- [ ] Voice Agents is empty
- [ ] Dashboard reads 0/100 leads used
- [ ] Settings → the offering still says approved. The reset does not touch it, but if it does not say approved, stop: "Call now with AI" stays greyed out.

### 1.3 Have the phone number ready

A discovered lead only carries a phone when the number is printed in the post itself, and Twilio's trial only dials verified numbers. So you type the number in, on camera, at 2:00.

- [ ] The verified demo number is in `PLATFORM_CALL_ALLOWLIST` in `backend/.env`
- [ ] The same number is on your clipboard, in E.164 form, `+91…`
- [ ] The phone itself is next to you

NOTE: Typing it in is not a workaround you have to hide. The field records that a human edited it, and the grey `edited` badge next to it is the point: the product never invents a contact detail.

### 1.4 Prepare the stage

- [ ] Browser at 100% zoom, bookmarks bar hidden (Ctrl+Shift+B), only one tab open
- [ ] Signed in to the Futurrizon workspace at `http://localhost:5173`, sitting on Lead Management
- [ ] Screen recorder set to the browser window, not the whole desktop
- [ ] Phone: Do Not Disturb off, ringer on, speakerphone, good signal
- [ ] Record the phone audio too — hold the phone near the laptop mic, or record the room
- [ ] Have this file open on a second screen or your phone

NOTE: The first ~10 seconds after you answer is Twilio saying "You have a trial account…". Wait it out, then Rizzon speaks. Cut those seconds in editing.

---

## 2. The shot list

| Time | Screen | What you do | What you say |
|---|---|---|---|
| 0:00–0:20 | Lead Management, empty | nothing | the hook |
| 0:20–0:55 | Lead Discovery | Run discovery, then scroll to Sources | where leads come from |
| 0:55–1:15 | Discovery progress → result | View new leads | qualification, not scraping |
| 1:15–1:35 | Lead detail | open the top lead, click Original post | proof it is real |
| 1:35–2:00 | Lead detail | scroll: fit → approach → market intelligence | why it fits |
| 2:00–2:15 | Lead detail | paste the number into Phone, Save | contact provenance |
| 2:15–2:25 | Lead detail | Call now with AI → Place call | hand over to the agent |
| 2:25–3:50 | Phone + screen | speak the script in section 3 | the call itself |
| 3:50–4:25 | Call detail | scroll the whole page | what the AI captured |
| 4:25–4:40 | Header, mobile | switch EN → HI, narrow the window | breadth |
| 4:40–4:50 | Lead Management | nothing | the close |

NOTE: The one cut sits inside 0:55. You press Run discovery, the run takes two to three minutes, and you trim it down to the progress card and the result. Keep the camera rolling through it — a speed-ramp over the live progress card reads as honest; a hard jump reads as an edit.

NOTE: If you are over time, drop market intelligence (1:35) and the mobile shot (4:25) before anything else.

---

### 0:00–0:20 · Open on an empty screen

DO: Sit on Lead Management with the empty state showing. Don't click anything.

SAY: "This is KHOJ.AI, and I'm starting with nothing. No leads, no calls, no history — this workspace is empty."

SAY: "In the next minute the AI is going to go and find real requirements that people published in public today, and then phone one of them."

NOTE: Do not show the login page. Judges do not need to watch you type a password.

---

### 0:20–0:55 · Send it looking

DO: Click sidebar → Lead Discovery.

DO: Leave Keywords empty. Point at the grey hint that says it falls back to the search phrases the AI wrote from Futurrizon's own website.

SAY: "It already knows what Futurrizon sells — it built those search phrases from the company's own website during onboarding."

DO: Click Run discovery.

DO: While it runs, scroll down to the Sources panel.

SAY: "It searches public sources — EU tenders, UK contracts, Freelancer, job boards, Hacker News, Reddit threads, LinkedIn and X posts through web search. Only public posts and official APIs."

DO: Scroll back up to the progress card, which is counting posts scanned, relevant and already known, live.

SAY: "Every post it pulls has to survive a qualification pass before it becomes a lead."

---

### 0:55–1:15 · The run lands

NOTE: Cut the wait here in editing. Come back on the completed card: "N new opportunities found", with the counts underneath and a chip per source.

DO: Let the completed card sit on screen for a beat.

SAY: "It scanned over a hundred public posts and kept a handful. The rest were filtered out — this is qualification, not scraping."

DO: Click View new leads.

SAY: "Those are leads that did not exist ninety seconds ago."

---

### 1:15–1:35 · Proof that the lead is real

DO: Open the top lead — the highest fit score in the list.

NOTE: Whatever the run returned is your lead. The script in section 3 fits any of them.

DO: Click the Original post button, top right of the Requirement card. Let the source page load in the new tab for two seconds, then come back.

SAY: "Every lead links to the post it came from. That is a real organisation asking for exactly what Futurrizon builds."

DO: Point at the quoted lines under the title.

SAY: "These quotes are lifted from the post itself. The AI has to prove why it flagged the lead."

---

### 1:35–2:00 · Why the AI thinks it fits

DO: Scroll to "Why this lead — opportunity fit".

SAY: "Buying intent, fit with what we sell, urgency, and how fresh the post is — weighted into one score, with the AI's reasoning underneath."

DO: Scroll to Recommended approach, then Market intelligence.

SAY: "It writes the opening, the questions and the objection handling for this specific prospect."

SAY: "Market intelligence is tagged observed with a source link, or inferred — we never pass a guess off as fact."

---

### 2:00–2:15 · Give it a number to call

DO: Scroll to Contact & company. Point at the grey provenance labels — from post, company site.

SAY: "Contact details are only stored when they appear in the post itself or on the company's public website, and each one records which."

SAY: "This post didn't publish a phone number — so the AI doesn't have one, and it won't invent one."

DO: Paste the verified number into Phone and click Save. The `edited` badge appears next to the field.

SAY: "I'm putting in a number I'm allowed to call — we're on a Twilio trial, so it only dials verified numbers. And it marks the field as edited by a human."

NOTE: If the lead did arrive with a phone from the post, swap the second SAY line for "this one came with a number, straight from the post" while pointing at the from post badge — then replace it anyway, because the trial can only reach the verified number.

---

### 2:15–2:25 · Hand over to the agent

DO: Click Call now with AI. The modal "Call now with the AI agent" appears. Click Place call.

SAY: "I'm pressing call. While the phone rings, the AI is already writing its opening line and generating the voice, so it can speak the moment I answer."

DO: Pick up the phone. Wait for the Twilio trial notice to finish.

---

### 2:25–3:50 · The call

DO: Follow the script in section 3. Keep the screen on the lead page, or switch to the call page — either works.

NOTE: Everything you say here is in section 3. Say nothing else over the call.

---

### 3:50–4:25 · What 85 seconds bought you

DO: Click sidebar → Voice Agents, then open the call that just ended (or the toast that appears).

DO: Scroll slowly through the page, pausing on each block as you name it.

SAY: "The whole conversation, transcribed."

SAY: "What happened, in one line."

SAY: "Need, timeline, budget, decision-maker, current solution — the BANT the brief asks for, pulled out of speech."

SAY: "Scored, so a team knows who to ring first."

SAY: "A follow-up email, written for the human to send. We draft it; we never send mail on your behalf."

SAY: "And it captured the exact time the prospect asked to be called back."

NOTE: The six lines above map, in order, to Transcript, AI summary, Qualification, Interest score, Follow-up email draft, and "Callback requested for …". Scroll to each one before you say its line.

DO: Stay on this page for the next line — there is nothing to click for it.

SAY: "And when nobody picks up, the agent recognises the voicemail greeting, leaves a message naming the next attempt, and schedules that attempt inside working hours."

---

### 4:25–4:40 · Breadth, fast

DO: Click the HI button in the header.

SAY: "The interface is multilingual, and so is the agent — it holds the call in Hindi and Gujarati too."

DO: Switch back to EN.

DO: If you have a phone-sized window ready, drag the browser narrow, or show the Android build.

SAY: "Same product on mobile."

---

### 4:40–4:50 · Close

DO: Go back to Lead Management — the list that was empty when you started.

SAY: "Empty workspace, four minutes ago. Public signal in, qualified conversation out, follow-up booked — with a link back to the original post at every step."

SAY: "That's KHOJ.AI."

---

## 3. The call script

Language: English (India). Target length: about 85 seconds.

NOTE: The lead is whatever the live run found, so the script is written in slots. Read the requirement title on the lead page before you dial and decide your two sentences for turn 2 — that is the only answer that has to fit the specific lead.

NOTE: In the table below, every line in the right-hand column is a SAY line. The left column is what you listen for, not something you repeat.

| # | Rizzon says, roughly | You say |
|---|---|---|
| 1 | Greets you by name, says it is an AI calling for Futurrizon Technologies, names the requirement, asks if now is a good time | "Yes, I have a couple of minutes. Go ahead." |
| 2 | Asks what is driving the requirement | your two sentences — see below |
| 3 | Acknowledges, asks the timeline | "We want the first version live within two months. I'd like to lock the plan by the end of this month." |
| 4 | Asks budget and who decides | "There's a budget of around eight to ten lakh for phase one. I decide it with our IT head." |
| 5 | Summarises and proposes the next step | "I'm travelling this week. Can you call me back next Monday at eleven in the morning?" |
| 6 | Confirms the time, thanks you, hangs up | nothing — let it end |

Turn 2, worked example for a SharePoint or intranet requirement. Rewrite it to match the lead you actually get:

SAY: "Right now everything is scattered — documents in email, OneDrive and a shared drive. People can't find the latest version, and approvals get stuck in email. We want one place for documents, brand assets and onboarding."

NOTE: For a migration requirement, talk about the old system nobody can search. For a training or Copilot requirement, talk about licences nobody uses. Keep it to two sentences either way.

### Rules while speaking

- Wait for Rizzon to finish. It only starts listening when its line ends.
- Keep each answer under 12 seconds, then stop clearly — the pause is what ends your turn.
- Never say "send me a proposal", "a quote", "pricing" or "book a meeting" before turn 5. The agent is built to stop qualifying the instant it hears a buying signal and hand you to a human, so the call would end early. That behaviour is correct — just not what this script is showing.
- Never say "leave a message", "after the tone" or "trying to reach". That is the voicemail detector's vocabulary, and the agent will end the call and leave a message.
- If it mishears you, repeat a shorter version. Don't fight it.

---

## 4. What you may claim, and what you may not

NOTE: None of section 4 is scripted speech. It is for the questions afterwards.

Judges test claims. Keep to these.

True, say it freely:

- Every lead comes from a public post, with its original link. No seeded data anywhere — and this video starts from an empty workspace to prove it.
- The agent says it is an AI in its first sentence, every time.
- It qualifies need, timeline, budget and decision-maker from speech, scores interest, and drafts the follow-up email.
- When nobody answers it recognises the voicemail greeting, leaves a message naming the next attempt, and schedules that attempt inside working hours.
- The interface and the agent both work in English, Hindi, Gujarati and Spanish.
- Contact details are stored only when they appear in the post or on the company's public website, with the source recorded.

Be careful:

- Follow-up emails are drafted, not sent. That is deliberate: the brief hands communication back to the client once a prospect responds.
- We are on a Twilio trial, so calls only reach verified numbers, and Twilio's own recording and machine detection are unavailable. Say "we placed live calls", not "we run call campaigns at scale".
- The number you dial was typed in by you, not discovered. Say so — it is on screen with an edited badge. The claim is that contact details are never invented, not that every lead arrives callable.
- The callback from a "Call now" call is captured and handed to the team, not auto-dialled. Automatic redialling exists for campaign calls and for unanswered calls. If a judge asks whether Rizzon rings back by itself next Monday, the honest answer today is "the campaign engine does that; this one is handed to the team".
- The voicemail flow is not on screen in this cut — the workspace starts empty, so there is no earlier unanswered call to open. It works and it is fair to describe, but say "when nobody answers it leaves a message and schedules the retry", not "here it is". If a judge wants to see it, offer to run one live.
- Market intelligence is observed where it carries a source link and inferred where it doesn't. The badges say which.

---

## 5. If something goes wrong

| Symptom | Cause | Fix |
|---|---|---|
| Phone says "we could not reach your server" | Tunnel dead or `.env` stale | Restart the tunnel, update `PUBLIC_BASE_URL`, restart the backend |
| "Cannot reach the server" banner in the app | Backend restarting or stopped | Check `curl http://localhost:8000/api/v1/health` |
| The run returns 0 leads | Sources were quiet, or the fit floor is too high | Lower Minimum fit, tick more sources, or add one keyword — then run again. Never seed a lead to fill the gap |
| The run takes longer than three minutes | Several sources are slow | Keep recording; it is one cut either way |
| Lead shows "No public email or phone was found" | Normal — the post had neither | That is the 2:00 beat. Type the verified number in |
| "Call now with AI" is greyed out | Lead has no phone yet, or the offering is not approved | Save the number first; check Settings says approved |
| Twilio refuses the call, "from number isn't assigned…" | Trial pairs each verified number with one trial number | Use the number whose From matches `TWILIO_PHONE_NUMBER` |
| "This number is not on the platform allow-list" | Number missing from `PLATFORM_CALL_ALLOWLIST` | Add it to `backend/.env` and restart the backend |
| Silence after you answer, then it hangs up | Rare — speech synthesis was slow | Redial; the greeting is pre-generated and the webhook answers to a 4-second budget |
| The agent ends the call at turn 2 | You said a buying-signal phrase | Stick to the script; save the ask for turn 5 |

---

## 6. Take tips

- Reset between takes. `scripts/reset_demo_workspace.py --email … --yes` puts the workspace back to empty in a second, so take two opens on the same clean screen as take one.
- Rehearse the call once with the browser test call, Live Call Demo in the sidebar. It uses the same agent, needs no lead and costs nothing.
- Record video and phone audio separately if you can, then line them up. Phone speaker into a laptop mic sounds thin.
- Don't narrate while Rizzon is talking. Let the agent speak; your voice-over goes over the scrolling afterwards.
- Cut: the discovery wait, the Twilio trial notice, any dead air over three seconds, and the page loads.
- If a take goes wrong, finish it anyway. It is usually easier to cut one bad take than to restart.
- Watch the quotas on the Dashboard across takes: 100 leads and 30 voice minutes a month. Each run spends a handful of leads, each call about a minute and a half.

---

Verified against the running build on 20 September 2026: 147 backend tests green, a live call placed and answered, a voicemail left and a retry scheduled. The Futurrizon workspace was emptied the same day — 0 leads, 0 calls, 0 discovery runs — and is waiting for the run you record.
