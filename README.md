# 🚀 AI Sales Agent Platform — Hackathon Prototype

An executive-grade React + TypeScript dashboard prototype built for Futurrizon Technologies' **"AI Sales Agent Platform"** brief.

This platform helps businesses discover high-intent prospects from publicly available requirement sources, understand why each lead is worth contacting (via evidence-backed explainable AI scoring), qualify prospects using an AI voice agent, and seamlessly hand off next-best actions—all from a single unified workspace.

---

## 📌 Executive Summary & Key Highlights

- **Visual Credibility**: Calm, executive light-mode interface (`#F6F7FB` canvas, `#FFFFFF` surface, `#E2E5EE` 1px hairline borders) with IBM Plex Mono for numeric measurement clarity.
- **Vertical Anchor**: IT Services Consultancy offering **SharePoint Online setup**, **Microsoft 365 migration**, **workflow automation**, **custom app development**, and **post-go-live support**.
- **Golden Path Lead**: **Northstar Operations (Elena Carter - Head of Digital Workplace)** asking for a SharePoint Online implementation partner with near-term urgency (**92/100** Opportunity Fit score).
- **Signature Interactions**:
  - **Explainable Score Breakdown Drawer**: 16px radius drawer with animated ring fill (0 to 92/100) in `#0E7C86` evidence color and 4 weighted component bars.
  - **Voice Qualification Simulator**: Maya AI agent with real-time waveform pulse animation, live transcript streaming, and **Human-in-the-Loop Escalation** context handoff.
- **Deterministic & Standalone**: Everything runs on seeded in-memory demo data—100% reproducible for recording without network dependency.
- **Compliance First**: Explicitly uses compliant ingestion copy (*"Ingests publicly available opportunities through compliant connectors..."*—no scraping claims).

---

## 🎬 2-Minute Hackathon Demo Journey (Video Script)

For judges watching your 5-minute hackathon video, follow this exact sequence:

1. **Executive Overview Dashboard (`/dashboard`)**:
   - High-level KPIs: 20 Discovered, 5 High-Intent, 4 Contact Ready, 1 Qualified Call, $140,000 Pipeline.
   - Click **"Continue Demo Journey"** banner to open top lead **Northstar Operations**.

2. **Lead Profile & Verbatim Evidence (`/leads/lead_001`)**:
   - Inspect verbatim requirement text: *"Looking for a reliable and experienced SharePoint implementation partner..."*
   - Review verbatim AI evidence chips: *"Looking for an implementation partner"*, *"Upcoming project"*, *"Move forward quickly"*.

3. **Explainable Score Breakdown Drawer**:
   - Click **"Explain Opportunity Fit Score"**.
   - Watch the animated score ring fill from 0 to **92/100**.
   - Review the 4 weighted criteria: Explicit Buying Intent (34/35), ICP Match (29/30), Urgency (17/20), Freshness (12/15).

4. **Voice Campaign & Voice Simulator (`/campaigns`)**:
   - Review agent **Maya**'s consultative persona, qualifying questions, and language toggle (English / Hindi proof-of-concept).
   - Click **"Launch Qualification Simulator"**. Watch the state machine transition (`connecting` → `active` → `objection` → `human_handoff` → `completed`) with live waveform animation.
   - Observe the **Human Handoff Card** carrying full lead context when an objection regarding legacy data cleanup risk is raised.

5. **Call Outcome & CRM Payload (`/calls/call_001`)**:
   - Review qualification outcome: 4–6 week timeline, Q4 budget approved.
   - Check the **AI Recommended Next-Best Action** with explainable reasoning: *"Schedule a 30-minute technical discovery meeting within two business days."*
   - Click **"View CRM-Ready Payload"** to inspect the formatted JSON webhook output.

6. **Updated Analytics & Roadmap (`/analytics` & `/roadmap`)**:
   - View conversion funnel charts and the 2-column *Built Now vs. Enterprise Roadmap* architecture view.

---

## 🛠 Tech Stack

- **Core**: React 19, TypeScript, Vite
- **Styling**: Tailwind CSS, Custom Tokens (CSS Variables), Lucide Icons
- **Charts**: Recharts (Restrained Business Analytics)
- **Routing**: React Router v6
- **State & Mock Service**: Centralized API Adapter with `localStorage` persistence

---

## 📁 Repository Directory Structure

```text
ai-sales-agent/
├── src/
│   ├── config/          # Brand constants, colors, and vertical anchor data
│   ├── types/           # TypeScript contracts for Lead, Call, Analytics & API
│   ├── mocks/           # 17 seeded benchmark leads & deterministic call scripts
│   ├── services/        # Centralized ApiAdapter with localStorage state
│   ├── components/
│   │   ├── ui/          # Button, Badge, Card, Drawer, Modal, ScoreRing, StatusPill
│   │   ├── layout/      # Sidebar, Header, MainLayout, TopBanner, ScenarioController
│   │   ├── leads/       # LeadTable, LeadFilters, ScoreDrawer, DuplicateWarning
│   │   ├── voice/       # VoiceCallSimulator, ScriptEditor
│   │   └── analytics/   # FunnelChart, ScoreDistribution, SourcePerformance
│   ├── pages/           # All application routes (Overview, Leads, Campaigns, etc.)
│   ├── App.tsx          # Router configuration
│   └── main.tsx         # React root entry point
├── public/              # Static assets & favicons
├── README.md            # Documentation
└── vite.config.ts       # Vite build configuration
```

---

## ⚙️ Getting Started (Local Setup)

### 1. Prerequisites
- Node.js `v18.0.0` or higher
- npm `v9.0.0` or higher

### 2. Installation
Clone the repository and install dependencies:
```bash
git clone https://github.com/Parva-28/AI-Sales-Agent.git
cd AI-Sales-Agent
npm install
```

### 3. Run Development Server
```bash
npm run dev
```
Open your browser at `http://localhost:5173`.

### 4. Build for Production
To verify TypeScript compilation and build the static bundle:
```bash
npm run build
```

---

## 🔌 Connecting a Real Backend (FastAPI Migration Guide)

This prototype is built frontend-first with a clean centralized API adapter (`src/services/apiAdapter.ts`).

To connect a live FastAPI backend:
1. Set Environment Variables in `.env`:
   ```env
   VITE_DEMO_MODE=false
   VITE_API_BASE_URL=https://your-fastapi-backend.com/api/v1
   ```
2. In `src/services/apiAdapter.ts`, replace the `localStorage` fallback logic with standard HTTP `fetch()` / `axios` requests matching the TypeScript interfaces in `src/types/index.ts`.

---

## 🎯 Demo Controller Feature

During presentation or video recording, click the **"Demo Scenario"** button in the top navigation bar to open the preset switcher:
- Reset complete demo
- Start before discovery
- Jump to top lead (Elena Carter)
- Launch voice simulator
- Jump to completed call outcome

---

## 📜 Compliance & Transparency Notice

*Leads are ingested from publicly available tech requirement sources, supported APIs, or customer-authorized data. Contact information depends on public availability. Synthetically seeded demo records are clearly labeled with a "Demo Data" badge.*
