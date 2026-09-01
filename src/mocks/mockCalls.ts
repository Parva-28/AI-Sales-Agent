import type { CallRecord } from '../types';

export const COMPLETED_DEMO_CALL: CallRecord = {
  call_id: "call_001",
  lead_id: "lead_001",
  prospect_name: "Elena Carter",
  company_name: "Northstar Operations",
  status: "completed",
  agent_name: "Maya",
  language: "en",
  duration_seconds: 134,
  outcome: "Qualified - follow-up requested",
  sentiment: "Positive",
  created_at: "2026-09-01T11:00:00Z",
  qualification: {
    need: "SharePoint Online implementation, Microsoft 365 integration, and legacy document migration",
    timeline: "4–6 weeks (looking to move forward quickly)",
    budget: "Under internal review (allocated within Q4 digital workplace budget)",
    decisionProcess: "Technical consultation followed by executive management sign-off"
  },
  summary:
    "The prospect confirmed an active SharePoint Online implementation requirement and requested a technical consultation with the solutions architecture team.",
  next_best_action: "Schedule a 30-minute technical discovery meeting within two business days.",
  next_best_action_reasoning:
    "Elena confirmed explicit project budget and urgency for SharePoint migration. Direct technical engagement is recommended while decision-maker interest is high.",
  follow_up_required: true,
  transcript: [
    {
      speaker: "agent",
      text: "Hello Elena, this is Maya calling from Futurrizon Technologies regarding your public requirement for a SharePoint implementation and Microsoft 365 migration partner. Is now a good time for a 2-minute call?",
      timestamp: "00:05"
    },
    {
      speaker: "prospect",
      text: "Hi Maya. Yes, we are actively looking for an experienced partner right now to move our file shares to SharePoint Online. What does your migration scope usually cover?",
      timestamp: "00:18"
    },
    {
      speaker: "agent",
      text: "We specialize in end-to-end SharePoint Online configuration, automated workflow integration, legacy system migration, user training, and post-go-live support. What is your ideal timeline for rollout?",
      timestamp: "00:36"
    },
    {
      speaker: "prospect",
      text: "We are aiming for 4 to 6 weeks. However, we've had issues in the past with vendors overpromising on legacy data cleanup before migration.",
      timestamp: "00:54",
      isObjection: true
    },
    {
      speaker: "agent",
      text: "I completely understand that concern. We execute pre-migration data audits with strict permissions validation before moving a single record. Would you be open to a 30-minute technical discovery session with our lead SharePoint architect this Thursday?",
      timestamp: "01:15"
    },
    {
      speaker: "prospect",
      text: "That sounds sensible. Thursday afternoon works for me. Please send over an invite and your migration case studies.",
      timestamp: "01:30"
    },
    {
      speaker: "agent",
      text: "Excellent. I have noted Thursday afternoon. You will receive an invitation along with our compliance and case study package shortly. Thank you for your time, Elena!",
      timestamp: "01:45"
    }
  ],
  crmPayload: {
    event: "lead.qualified",
    lead_id: "lead_001",
    prospect_name: "Elena Carter",
    company_name: "Northstar Operations",
    job_title: "Head of Digital Workplace",
    email: "elena.carter@northstar-operations.example",
    opportunity_fit_score: 92,
    qualification_data: {
      need: "SharePoint Online & M365 Migration",
      timeline: "4-6 weeks",
      budget_status: "Approved in Q4 budget",
      decision_maker: "Elena Carter (Head of Digital Workplace)"
    },
    voice_agent_summary: "Confirmed requirement and scheduled architect discovery call for Thursday.",
    next_action: "Schedule 30-min Technical Discovery",
    sync_status: "CRM-Ready (Demo Payload)",
    timestamp: "2026-09-01T11:02:14Z"
  }
};

// Simulated Call Steps for Live Call Simulator
export const DEMO_SIMULATED_CALL_STEPS = [
  {
    status: "connecting",
    label: "Dialing +44 (20) 7946 0912...",
    agentSpeech: "",
    prospectSpeech: "",
    duration: 5
  },
  {
    status: "active",
    label: "Connected · Agent Introducing",
    agentSpeech: "Hello Elena, this is Maya calling from Futurrizon Technologies regarding your public requirement for a SharePoint implementation partner...",
    prospectSpeech: "Hi Maya! Yes, we are looking for a partner to migrate file shares to SharePoint Online.",
    duration: 22
  },
  {
    status: "active",
    label: "Qualifying Scope & Timeline",
    agentSpeech: "We specialize in end-to-end SharePoint Online setup, Power Automate workflows, and legacy migration. What is your target timeline?",
    prospectSpeech: "We want to move forward quickly within 4 to 6 weeks.",
    duration: 58
  },
  {
    status: "objection",
    label: "Objection Detected · Vendor Risk Concern",
    agentSpeech: "We run full pre-migration data audits and permissions mapping before cutover.",
    prospectSpeech: "We've had vendors overpromise on legacy migration in the past. How do you handle data integrity?",
    duration: 94
  },
  {
    status: "human_handoff",
    label: "Human Control Available · Context Preserved",
    agentSpeech: "I'd love to connect you directly with our Principal Solutions Architect for a detailed technical audit.",
    prospectSpeech: "Thursday afternoon works for me. Please send over an invite.",
    duration: 118
  },
  {
    status: "completed",
    label: "Call Completed · Generating Outcome",
    agentSpeech: "Thank you Elena. Invitation sent for Thursday!",
    prospectSpeech: "Thanks Maya, talk Thursday.",
    duration: 134
  }
];

// Hindi Proof of Concept Transcript
export const HINDI_DEMO_TRANSCRIPT = [
  {
    speaker: "agent" as const,
    text: "नमस्ते एलिना, मैं फ़्यूचरिज़ॉन टेक्नोलॉजीज से माया बोल रही हूँ। क्या आपके पास 2 मिनट का समय है शेयरपॉइंट प्रोजेक्ट पर बात करने के लिए?",
    timestamp: "00:05"
  },
  {
    speaker: "prospect" as const,
    text: "हाँ माया, हम अभी शेयरपॉइंट ऑनलाइन माइग्रेशन के लिए पार्टनर ढूंढ रहे हैं।",
    timestamp: "00:18"
  },
  {
    speaker: "agent" as const,
    text: "हम शेयरपॉइंट सेटअप, डेटा माइग्रेशन और ट्रेनिंग पूरी तरह से संभालते हैं। क्या हम इस गुरुवार को 30 मिनट की मीटिंग शेड्यूल करें?",
    timestamp: "00:45"
  },
  {
    speaker: "prospect" as const,
    text: "हाँ, गुरुवार दोपहर का समय सही रहेगा। कृपया इनवाइट भेज दें।",
    timestamp: "01:10"
  }
];
