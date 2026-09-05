import type { Lead } from '../types';

export const INITIAL_LEADS: Lead[] = [
  // 1. TOP LEAD (Golden Path Anchor - Northstar Operations)
  {
    id: "lead_001",
    name: "Elena Carter",
    title: "Head of Digital Workplace",
    company: {
      name: "Northstar Operations",
      website: "https://northstar-operations.example",
      industry: "Business Services & Logistics",
      companySize: "201-500",
      location: "London, United Kingdom",
      headquarters: "London, UK",
      techStack: ["Microsoft 365", "Azure Active Directory", "Legacy Exchange"],
      hiringSignal: "Hiring 3 IT Systems Analysts in Q3",
      fundingSignal: "Series B $24M (Verified 2025)"
    },
    email: "elena.carter@northstar-operations.example",
    phone: undefined, // Demonstrates safe missing phone fallback while email/platform message exists
    linkedinProfile: "https://linkedin.com/in/elena-carter-digitalworkplace",
    sourcePlatform: "Public Tech Forum / Requirement Board",
    originalRequirementUrl: "https://techboard.example/posts/sharepoint-partner-req-904",
    discoveryDate: "2026-09-01",
    requirementText:
      "Looking for a reliable and experienced SharePoint implementation partner to support an upcoming project focused on collaboration, document management and workflow automation. Key requirements include SharePoint Online setup, custom application development, Microsoft 365 integration, migration from legacy systems, user training and post-go-live support. We are looking to move forward quickly.",
    evidenceSnippets: [
      "Looking for a reliable and experienced SharePoint implementation partner",
      "Upcoming project focused on collaboration",
      "SharePoint Online setup",
      "Microsoft 365 integration",
      "Move forward quickly"
    ],
    opportunityFit: {
      buyingIntent: 34, // out of 35
      icpMatch: 29,     // out of 30
      urgency: 17,      // out of 20
      freshness: 12,    // out of 15
      total: 92,
      label: "Excellent Fit",
      confidence: 0.95
    },
    outreachReadiness: {
      score: 78,
      business_email_available: true,
      business_phone_verified: false,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "contact_ready",
    demo_data: true,
    recommendedApproach: {
      openingMessage:
        "Hi Elena, I saw your requirement regarding your upcoming SharePoint Online and Microsoft 365 migration project at Northstar. We specialize in M365 architecture, legacy migrations, and custom workflow automation.",
      suggestedQuestions: [
        "What is your target timeline for retiring the legacy document system?",
        "Are there specific compliance or security requirements for your M365 tenant?",
        "Would a 30-minute technical scope review this week fit your schedule?"
      ],
      likelyObjections: [
        "We are currently comparing proposals from 2 other vendors.",
        "Internal budget is still pending final Q4 approval."
      ],
      nextAction: "Schedule a 30-minute technical discovery meeting within two business days.",
      bestContactTime: "10:00 AM - 2:00 PM GMT"
    },
    marketIntelligence: {
      techStack: ["Microsoft 365", "Azure Active Directory", "SharePoint Server 2016"],
      currentNeed: "SharePoint Online Modernization & Legacy Migration",
      hiringSignal: "Recruiting Workplace Experience Specialist",
      fundingSignal: "Internal Capital Allocation $150k-$300k",
      competitorInsight: [
        "Evaluated local MSPs but cited lack of SharePoint Online depth",
        "Seeking specialized Microsoft partner with post-go-live support"
      ],
      lastVerifiedDate: "2026-09-01"
    }
  },

  // 2. High Intent - Apex Healthcare Systems
  {
    id: "lead_002",
    name: "Marcus Vance",
    title: "Director of IT Infrastructure",
    company: {
      name: "Apex Healthcare Systems",
      website: "https://apex-healthcare.example",
      industry: "Healthcare & Life Sciences",
      companySize: "501-1000",
      location: "Chicago, IL, USA"
    },
    email: "m.vance@apex-healthcare.example",
    phone: "+1 (312) 555-0192",
    linkedinProfile: "https://linkedin.com/in/marcusvance-it",
    sourcePlatform: "Public Tender Directory",
    originalRequirementUrl: "https://publictenders.example/rfp-2026-8812",
    discoveryDate: "2026-08-31",
    requirementText:
      "RFP Issued: Enterprise document governance & intranet portal migration from on-premise SharePoint 2013 to SharePoint Online. HIPAA compliance validation required. DMs open for qualified vendors.",
    evidenceSnippets: [
      "RFP Issued",
      "On-premise SharePoint 2013 to SharePoint Online",
      "HIPAA compliance validation required",
      "DMs open for qualified vendors"
    ],
    opportunityFit: {
      buyingIntent: 33,
      icpMatch: 28,
      urgency: 16,
      freshness: 11,
      total: 88,
      label: "High Fit",
      confidence: 0.92
    },
    outreachReadiness: {
      score: 95,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "new",
    demo_data: true
  },

  // 3. High Intent - Meridian Logistics
  {
    id: "lead_003",
    name: "Sophia Chen",
    title: "VP of Enterprise Technology",
    company: {
      name: "Meridian Freight Solutions",
      website: "https://meridian-freight.example",
      industry: "Transportation & Supply Chain",
      companySize: "1001-5000",
      location: "Singapore"
    },
    email: "sophia.chen@meridian-freight.example",
    phone: "+65 6789 0123",
    linkedinProfile: "https://linkedin.com/in/sophiachen-vpitech",
    sourcePlatform: "Company Career & RFP Portal",
    originalRequirementUrl: "https://meridian-freight.example/rfp/m365-partner",
    discoveryDate: "2026-08-30",
    requirementText:
      "Seeking Microsoft Gold Partner for complete Microsoft 365 workflow automation and custom SharePoint intranet rollout across 14 regional offices in APAC.",
    evidenceSnippets: [
      "Seeking Microsoft Gold Partner",
      "Custom SharePoint intranet rollout",
      "Workflow automation"
    ],
    opportunityFit: {
      buyingIntent: 32,
      icpMatch: 29,
      urgency: 15,
      freshness: 10,
      total: 86,
      label: "High Fit",
      confidence: 0.90
    },
    outreachReadiness: {
      score: 90,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "new",
    demo_data: true
  },

  // 4. High Intent (Missing Phone - Platform Messaging Only) - Vanguard Financial
  {
    id: "lead_004",
    name: "David Miller",
    title: "Chief Information Officer",
    company: {
      name: "Vanguard Asset Management",
      website: "https://vanguard-assets.example",
      industry: "Financial Services",
      companySize: "51-200",
      location: "Frankfurt, Germany"
    },
    email: undefined, // Demonstrates missing contact info fallback
    phone: undefined, // Demonstrates platform messaging only
    linkedinProfile: "https://linkedin.com/in/david-miller-cio-vanguard",
    sourcePlatform: "LinkedIn Public Post",
    originalRequirementUrl: "https://linkedin.com/posts/davidmiller-m365-upgrade",
    discoveryDate: "2026-08-29",
    requirementText:
      "Our team is struggling with legacy file shares and permissions. Need an expert agency to migrate 50TB of data into SharePoint Online with strict audit logging.",
    evidenceSnippets: [
      "Need an expert agency to migrate 50TB of data",
      "Migrate into SharePoint Online",
      "Strict audit logging"
    ],
    opportunityFit: {
      buyingIntent: 31,
      icpMatch: 27,
      urgency: 14,
      freshness: 12,
      total: 84,
      label: "High Fit",
      confidence: 0.88
    },
    outreachReadiness: {
      score: 45,
      business_email_available: false,
      business_phone_verified: false,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "medium",
    status: "new",
    demo_data: true
  },

  // 5. High Intent - Pinnacle Retail Group
  {
    id: "lead_005",
    name: "Rachel Taylor",
    title: "Head of IT Operations",
    company: {
      name: "Pinnacle Retail Group",
      website: "https://pinnacle-retail.example",
      industry: "Retail & E-commerce",
      companySize: "201-500",
      location: "Toronto, Canada"
    },
    email: "rachel.t@pinnacle-retail.example",
    phone: "+1 (416) 555-9831",
    linkedinProfile: "https://linkedin.com/in/racheltaylor-itop",
    sourcePlatform: "Tech Community Forum",
    originalRequirementUrl: "https://forum.sysadmin.example/t/sharepoint-automation/552",
    discoveryDate: "2026-08-28",
    requirementText:
      "Looking to hire an IT services partner immediately for SharePoint Power Automate integration and user training sessions.",
    evidenceSnippets: [
      "Hire an IT services partner immediately",
      "SharePoint Power Automate integration",
      "User training sessions"
    ],
    opportunityFit: {
      buyingIntent: 30,
      icpMatch: 26,
      urgency: 14,
      freshness: 11,
      total: 81,
      label: "High Fit",
      confidence: 0.87
    },
    outreachReadiness: {
      score: 85,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "new",
    demo_data: true
  },

  // 6-10: Relevant but Ambiguous (Mid Scores 50-75)
  {
    id: "lead_006",
    name: "Vikram Patel",
    title: "Senior IT Lead",
    company: {
      name: "Zenith Software Systems",
      website: "https://zenith-soft.example",
      industry: "Information Technology",
      companySize: "11-50",
      location: "Bengaluru, India"
    },
    email: "vikram@zenith-soft.example",
    phone: "+91 98765 43210",
    sourcePlatform: "Public Directory",
    originalRequirementUrl: "https://inditech.example/listings/zenith",
    discoveryDate: "2026-08-27",
    requirementText:
      "Evaluating cloud storage options. Might consider SharePoint Online or Google Workspace depending on pricing.",
    evidenceSnippets: ["Evaluating cloud storage options", "Might consider SharePoint Online"],
    opportunityFit: {
      buyingIntent: 22,
      icpMatch: 20,
      urgency: 10,
      freshness: 9,
      total: 61,
      label: "Moderate Fit",
      confidence: 0.72
    },
    outreachReadiness: {
      score: 70,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "medium",
    status: "reviewed",
    demo_data: true
  },

  {
    id: "lead_007",
    name: "Karen White",
    title: "Operations Manager",
    company: {
      name: "Summit Engineering",
      website: "https://summit-eng.example",
      industry: "Construction & Engineering",
      companySize: "51-200",
      location: "Denver, CO, USA"
    },
    email: undefined,
    phone: undefined,
    sourcePlatform: "Company Blog",
    originalRequirementUrl: "https://summit-eng.example/blog/digital-transformation-2026",
    discoveryDate: "2026-08-26",
    requirementText:
      "Planning to upgrade internal communications over the next 6-12 months. Looking into Microsoft 365 licensing.",
    evidenceSnippets: ["Next 6-12 months", "Looking into Microsoft 365 licensing"],
    opportunityFit: {
      buyingIntent: 18,
      icpMatch: 21,
      urgency: 8,
      freshness: 11,
      total: 58,
      label: "Moderate Fit",
      confidence: 0.65
    },
    outreachReadiness: {
      score: 40,
      business_email_available: false,
      business_phone_verified: false,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "medium",
    status: "reviewed",
    demo_data: true
  },

  {
    id: "lead_008",
    name: "Alexander Kim",
    title: "Digital Transformation Lead",
    company: {
      name: "Pacific Horizon Media",
      website: "https://pac-horizon.example",
      industry: "Media & Entertainment",
      companySize: "201-500",
      location: "Los Angeles, CA, USA"
    },
    email: "a.kim@pac-horizon.example",
    phone: "+1 (310) 555-8820",
    sourcePlatform: "Public Discussion Group",
    originalRequirementUrl: "https://reddit.example/r/sysadmin/comments/m365_advice",
    discoveryDate: "2026-08-25",
    requirementText:
      "Has anyone configured custom SharePoint lists for asset tracking? Want to know if standard templates work.",
    evidenceSnippets: ["Configured custom SharePoint lists"],
    opportunityFit: {
      buyingIntent: 15,
      icpMatch: 24,
      urgency: 9,
      freshness: 7,
      total: 55,
      label: "Low-Mid Fit",
      confidence: 0.60
    },
    outreachReadiness: {
      score: 75,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: false,
      timezone_identified: true
    },
    dataConfidence: "medium",
    status: "new",
    demo_data: true
  },

  {
    id: "lead_009",
    name: "Clara Oswald",
    title: "Office Coordinator",
    company: {
      name: "Tardis Consulting",
      website: "https://tardis-consulting.example",
      industry: "Management Consulting",
      companySize: "1-10",
      location: "London, UK"
    },
    email: "clara@tardis-consulting.example",
    phone: "+44 20 7946 0912",
    sourcePlatform: "Public Q&A Forum",
    originalRequirementUrl: "https://quora.example/how-to-setup-sharepoint",
    discoveryDate: "2026-08-24",
    requirementText:
      "How hard is it to set up SharePoint for a small 5-person consulting business?",
    evidenceSnippets: ["Small 5-person consulting business"],
    opportunityFit: {
      buyingIntent: 16,
      icpMatch: 10,
      urgency: 12,
      freshness: 14,
      total: 52,
      label: "Low Fit (Small Size)",
      confidence: 0.70
    },
    outreachReadiness: {
      score: 80,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "new",
    demo_data: true
  },

  {
    id: "lead_010",
    name: "Gabriel Santos",
    title: "IT Project Coordinator",
    company: {
      name: "Rio Industrial Corp",
      website: "https://rio-industrial.example",
      industry: "Manufacturing",
      companySize: "501-1000",
      location: "Sao Paulo, Brazil"
    },
    email: "gabriel.s@rio-industrial.example",
    phone: "+55 11 9876-5432",
    sourcePlatform: "Public Tender Board",
    originalRequirementUrl: "https://br-tenders.example/notice/991",
    discoveryDate: "2026-08-23",
    requirementText:
      "RFI: Exploring Microsoft 365 licensing packages for South American branch offices.",
    evidenceSnippets: ["RFI: Exploring Microsoft 365 licensing"],
    opportunityFit: {
      buyingIntent: 14,
      icpMatch: 20,
      urgency: 6,
      freshness: 10,
      total: 50,
      label: "Low Fit (Licensing Only)",
      confidence: 0.68
    },
    outreachReadiness: {
      score: 70,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "medium",
    status: "new",
    demo_data: true
  },

  // 11-15: Low Intent (Venting, Generic, Promotional - Scores 20-40)
  {
    id: "lead_011",
    name: "Jason Bourne",
    title: "Freelance Developer",
    company: {
      name: "Self-Employed",
      website: "https://jason-dev.example",
      industry: "Software",
      companySize: "1",
      location: "Paris, France"
    },
    email: "jason@jason-dev.example",
    phone: undefined,
    sourcePlatform: "X (Public Feed)",
    originalRequirementUrl: "https://x.example/post/19928371",
    discoveryDate: "2026-08-22",
    requirementText:
      "Why is SharePoint sync erroring out on Mac again? Super frustrating morning.",
    evidenceSnippets: ["Sync erroring out"],
    opportunityFit: {
      buyingIntent: 5,
      icpMatch: 5,
      urgency: 15,
      freshness: 10,
      total: 35,
      label: "Unqualified (Venting)",
      confidence: 0.85
    },
    outreachReadiness: {
      score: 30,
      business_email_available: true,
      business_phone_verified: false,
      source_messaging_available: false,
      timezone_identified: true
    },
    dataConfidence: "low",
    status: "not_qualified",
    demo_data: true
  },

  {
    id: "lead_012",
    name: "Samantha Wright",
    title: "Marketing Lead",
    company: {
      name: "CloudTools Marketing",
      website: "https://cloudtools.example",
      industry: "Marketing",
      companySize: "11-50",
      location: "Austin, TX, USA"
    },
    email: "sam@cloudtools.example",
    phone: "+1 (512) 555-3344",
    sourcePlatform: "LinkedIn Public Post",
    originalRequirementUrl: "https://linkedin.com/posts/sam-cloudtools-webinar",
    discoveryDate: "2026-08-21",
    requirementText:
      "Join our upcoming webinar on SharePoint vs Notion for modern team documentation!",
    evidenceSnippets: ["Join our upcoming webinar"],
    opportunityFit: {
      buyingIntent: 2,
      icpMatch: 10,
      urgency: 2,
      freshness: 12,
      total: 26,
      label: "Unqualified (Promo)",
      confidence: 0.92
    },
    outreachReadiness: {
      score: 85,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "not_qualified",
    demo_data: true
  },

  {
    id: "lead_013",
    name: "Liam Gallagher",
    title: "Audio Engineer",
    company: {
      name: "Oasis Sound Studio",
      website: "https://oasissound.example",
      industry: "Music & Events",
      companySize: "1-10",
      location: "Manchester, UK"
    },
    email: "liam@oasissound.example",
    phone: undefined,
    sourcePlatform: "Public Discussion Board",
    originalRequirementUrl: "https://forum.music.example/thread/401",
    discoveryDate: "2026-08-20",
    requirementText: "Does Microsoft OneDrive or SharePoint support 24-bit WAV file streaming?",
    evidenceSnippets: ["WAV file streaming"],
    opportunityFit: {
      buyingIntent: 4,
      icpMatch: 2,
      urgency: 5,
      freshness: 8,
      total: 19,
      label: "Unqualified",
      confidence: 0.80
    },
    outreachReadiness: {
      score: 40,
      business_email_available: true,
      business_phone_verified: false,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "medium",
    status: "not_qualified",
    demo_data: true
  },

  {
    id: "lead_014",
    name: "Tanya Sharma",
    title: "HR Executive",
    company: {
      name: "Apex Staffing Agency",
      website: "https://apexstaffing.example",
      industry: "Recruiting",
      companySize: "11-50",
      location: "Mumbai, India"
    },
    email: "tanya@apexstaffing.example",
    phone: "+91 22 4567 8901",
    sourcePlatform: "Job Board",
    originalRequirementUrl: "https://naukri.example/job/sharepoint-admin-mumbai",
    discoveryDate: "2026-08-19",
    requirementText:
      "Hiring full-time internal SharePoint Administrator for Mumbai office. Salary ₹12 LPA.",
    evidenceSnippets: ["Hiring full-time internal SharePoint Administrator"],
    opportunityFit: {
      buyingIntent: 8,
      icpMatch: 15,
      urgency: 5,
      freshness: 6,
      total: 34,
      label: "Unqualified (Internal Hiring)",
      confidence: 0.90
    },
    outreachReadiness: {
      score: 80,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "not_qualified",
    demo_data: true
  },

  {
    id: "lead_015",
    name: "Oliver Twist",
    title: "Student Intern",
    company: {
      name: "University Tech Lab",
      website: "https://unitech.example",
      industry: "Education",
      companySize: "1000+",
      location: "Oxford, UK"
    },
    email: "otwist@unitech.example",
    phone: undefined,
    sourcePlatform: "Student Portal",
    originalRequirementUrl: "https://unitech.example/forum/sp-help",
    discoveryDate: "2026-08-18",
    requirementText: "Looking for free SharePoint tutorials for my computer science assignment.",
    evidenceSnippets: ["Free SharePoint tutorials"],
    opportunityFit: {
      buyingIntent: 1,
      icpMatch: 1,
      urgency: 4,
      freshness: 9,
      total: 15,
      label: "Unqualified (Student)",
      confidence: 0.98
    },
    outreachReadiness: {
      score: 30,
      business_email_available: true,
      business_phone_verified: false,
      source_messaging_available: false,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "not_qualified",
    demo_data: true
  },

  // 16-17: DUPLICATE FLAGGED RECORDS (Requires explicit user confirmation before outreach)
  {
    id: "lead_016",
    name: "E. Carter (Duplicate Record)",
    title: "Digital Workplace Manager",
    company: {
      name: "Northstar Ops Ltd",
      website: "https://northstar-operations.example",
      industry: "Business Services",
      companySize: "201-500",
      location: "London, UK"
    },
    email: "elena.carter@northstar-operations.example",
    phone: undefined,
    sourcePlatform: "Aggregated Directory Feed",
    originalRequirementUrl: "https://directory.example/northstar-lead",
    discoveryDate: "2026-09-01",
    requirementText:
      "SharePoint implementation partner required for document management and Microsoft 365 setup.",
    evidenceSnippets: ["SharePoint implementation partner required"],
    opportunityFit: {
      buyingIntent: 33,
      icpMatch: 29,
      urgency: 16,
      freshness: 12,
      total: 90,
      label: "Duplicate Risk",
      confidence: 0.90
    },
    outreachReadiness: {
      score: 75,
      business_email_available: true,
      business_phone_verified: false,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "medium",
    status: "duplicate_review",
    isDuplicate: true,
    duplicateOfId: "lead_001",
    demo_data: true
  },

  {
    id: "lead_017",
    name: "M. Vance (Duplicate RFP)",
    title: "IT Infrastructure Director",
    company: {
      name: "Apex Healthcare Systems Corp",
      website: "https://apex-healthcare.example",
      industry: "Healthcare",
      companySize: "501-1000",
      location: "Chicago, IL, USA"
    },
    email: "m.vance@apex-healthcare.example",
    phone: "+1 (312) 555-0192",
    sourcePlatform: "Secondary Tender Portal",
    originalRequirementUrl: "https://tender-aggregator.example/apex-rfp",
    discoveryDate: "2026-08-31",
    requirementText:
      "RFP: SharePoint 2013 on-prem migration to SharePoint Online with HIPAA verification.",
    evidenceSnippets: ["SharePoint 2013 on-prem migration"],
    opportunityFit: {
      buyingIntent: 32,
      icpMatch: 28,
      urgency: 16,
      freshness: 11,
      total: 87,
      label: "Duplicate Risk",
      confidence: 0.89
    },
    outreachReadiness: {
      score: 95,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "medium",
    status: "duplicate_review",
    isDuplicate: true,
    duplicateOfId: "lead_002",
    demo_data: true
  },

  // 18. TOP HEALTHCARE IT LEAD (Medical Domain Anchor - St. Jude Regional Health)
  {
    id: "lead_med_01",
    name: "Dr. Aris Thorne",
    title: "Chief Medical Information Officer",
    company: {
      name: "St. Jude Regional Health System",
      website: "https://stjude-regionalhealth.example",
      industry: "Healthcare & Life Sciences",
      companySize: "1001-5000",
      location: "Boston, MA, USA",
      headquarters: "Boston, MA",
      techStack: ["Epic Systems", "Cerner EMR", "HL7 FHIR APIs", "AWS Healthcare"],
      hiringSignal: "Hiring 4 Clinical Systems Analysts & Integration Architects",
      fundingSignal: "Annual Operating Revenue $840M"
    },
    email: "a.thorne@stjude-regionalhealth.example",
    phone: "+1 (617) 555-0182",
    linkedinProfile: "https://linkedin.com/in/aristhorne-cmio",
    sourcePlatform: "Healthcare RFP & Tender Board",
    originalRequirementUrl: "https://healthtenders.example/rfp/stjude-ehr-modernization",
    discoveryDate: "2026-09-02",
    requirementText:
      "RFP Issued: Urgent health system clinical workflow modernization. Seeking certified healthcare IT partner to build bidirectional FHIR and HL7 integration between our Epic Systems EHR and clinical analytics portal under strict HIPAA and HITECH compliance. Must sign BAA and complete security audit within 60 days.",
    evidenceSnippets: [
      "Urgent health system clinical workflow modernization",
      "Bidirectional FHIR and HL7 integration",
      "Epic Systems EHR and clinical analytics portal",
      "Strict HIPAA and HITECH compliance",
      "Must sign BAA and complete audit within 60 days"
    ],
    opportunityFit: {
      buyingIntent: 35,
      icpMatch: 29,
      urgency: 18,
      freshness: 14,
      total: 96,
      label: "Excellent Fit",
      confidence: 0.96
    },
    outreachReadiness: {
      score: 95,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "contact_ready",
    demo_data: true,
    recommendedApproach: {
      openingMessage:
        "Hello Dr. Thorne, I saw St. Jude Regional Health's RFP regarding your Epic Systems FHIR and HL7 integration project. We specialize in accredited clinical health data pipelines and pre-audited HIPAA BAA compliant architectures.",
      suggestedQuestions: [
        "What is your target go-live date for the bidirectional FHIR analytics bridge?",
        "Are there specific clinical department workflows (e.g. Oncology, Radiology) prioritized in Phase 1?",
        "Would a 25-minute technical architecture review this Thursday fit your clinical schedule?"
      ],
      likelyObjections: [
        "Compliance team requires rigorous BAA and SOC 2 Type II validation.",
        "Clinical staff change management concerns during EHR bridge cutover."
      ],
      nextAction: "Deliver HIPAA BAA compliance scope document and schedule technical scoping session.",
      bestContactTime: "8:30 AM - 11:30 AM EST"
    },
    marketIntelligence: {
      techStack: ["Epic Systems EHR", "FHIR APIs", "HL7 v2/v3", "AWS GovCloud"],
      currentNeed: "Epic Systems Bidirectional FHIR Bridge & HIPAA Cloud",
      hiringSignal: "Recruiting Clinical Informatics Director",
      fundingSignal: "Board Allocated Capital $400k-$650k",
      competitorInsight: [
        "Incumbent healthcare MSP struggled with complex custom FHIR mappings"
      ],
      lastVerifiedDate: "2026-09-02"
    }
  },

  // 19. TOP CLOUD & DEVOPS LEAD (Tech Domain Anchor - CloudScale Systems)
  {
    id: "lead_tech_01",
    name: "Alex Rivera",
    title: "VP of Cloud Infrastructure",
    company: {
      name: "CloudScale Systems",
      website: "https://cloudscalesystems.example",
      industry: "Technology & SaaS",
      companySize: "501-1000",
      location: "San Francisco, CA, USA",
      headquarters: "San Francisco, CA",
      techStack: ["AWS EKS", "Kubernetes", "Terraform", "Docker", "Datadog"],
      hiringSignal: "Recruiting 6 Principal Site Reliability Engineers",
      fundingSignal: "Series D $70M (2025)"
    },
    email: "alex.rivera@cloudscalesystems.example",
    phone: "+1 (415) 555-9014",
    linkedinProfile: "https://linkedin.com/in/alexrivera-cloud",
    sourcePlatform: "Public Tech Forum / Cloud Advisory Feed",
    originalRequirementUrl: "https://techforum.example/posts/cloudscale-eks-migration",
    discoveryDate: "2026-09-02",
    requirementText:
      "Seeking an enterprise Cloud Architecture partner to lead our migration from legacy on-premises VMware data centers to AWS EKS with Terraform Infrastructure-as-Code. Must implement automated multi-region failover, Zero-Trust networking, and SOC 2 Type II audit logging across 45 microservices.",
    evidenceSnippets: [
      "Migration from legacy on-premises VMware data centers",
      "AWS EKS with Terraform Infrastructure-as-Code",
      "Automated multi-region failover",
      "Zero-Trust networking",
      "SOC 2 Type II audit logging across 45 microservices"
    ],
    opportunityFit: {
      buyingIntent: 34,
      icpMatch: 29,
      urgency: 17,
      freshness: 14,
      total: 94,
      label: "Excellent Fit",
      confidence: 0.95
    },
    outreachReadiness: {
      score: 95,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "contact_ready",
    demo_data: true,
    recommendedApproach: {
      openingMessage:
        "Hi Alex, I noticed CloudScale Systems is planning an enterprise migration from on-prem VMware to AWS EKS with Terraform. We specialize in zero-downtime multi-region Kubernetes migrations and SOC 2 hardened architectures.",
      suggestedQuestions: [
        "What is your target cutover timeline across the 45 microservices?",
        "Are you utilizing Istio or Linkerd for your service mesh architecture?",
        "Would a 30-minute infrastructure scope review this week work for your team?"
      ],
      likelyObjections: [
        "Must guarantee zero-downtime cutover during live production transactions.",
        "Comparing proposals against AWS Professional Services."
      ],
      nextAction: "Deliver 1-page EKS migration and disaster recovery playbook.",
      bestContactTime: "10:00 AM - 2:00 PM PST"
    },
    marketIntelligence: {
      techStack: ["AWS EKS", "Terraform", "Kubernetes", "VMware vSphere"],
      currentNeed: "AWS EKS Multi-Region Migration & Zero-Trust Infrastructure",
      hiringSignal: "Rapid SRE hiring spree in Q3",
      fundingSignal: "Series D Capital Allocated $300k-$500k",
      competitorInsight: [
        "Evaluated AWS ProServe but seeking specialized hands-on partner with lower overhead"
      ],
      lastVerifiedDate: "2026-09-02"
    }
  },

  // 20. TOP ENTERPRISE AI LEAD (Tech Domain Anchor - Apex Neural Technologies)
  {
    id: "lead_tech_02",
    name: "Dr. Maya Lin",
    title: "Chief Artificial Intelligence Officer",
    company: {
      name: "Apex Neural Technologies",
      website: "https://apexneural.example",
      industry: "Enterprise AI & Machine Learning",
      companySize: "201-500",
      location: "Seattle, WA, USA",
      headquarters: "Seattle, WA",
      techStack: ["Python", "PyTorch", "vLLM", "Pinecone", "Snowflake", "Groq LPU"],
      hiringSignal: "Hiring 3 Research Engineers & Agentic Systems Specialists",
      fundingSignal: "Series B $32M (Verified 2025)"
    },
    email: "m.lin@apexneural.example",
    phone: "+1 (206) 555-7731",
    linkedinProfile: "https://linkedin.com/in/mayalin-ai",
    sourcePlatform: "Public AI Engineering Community",
    originalRequirementUrl: "https://ai-network.example/posts/enterprise-rag-consultancy",
    discoveryDate: "2026-09-03",
    requirementText:
      "Looking for an applied AI consultancy to build an enterprise-grade agentic knowledge assistant integrated with our proprietary PostgreSQL and Snowflake data lake. Key requirements include sub-200ms latency, high retrieval precision with rerankers, guardrail filtering, and audit logging for sensitive customer records.",
    evidenceSnippets: [
      "Enterprise-grade agentic knowledge assistant",
      "Integrated with PostgreSQL and Snowflake data lake",
      "Sub-200ms latency",
      "High retrieval precision with rerankers",
      "Guardrail filtering and audit logging"
    ],
    opportunityFit: {
      buyingIntent: 35,
      icpMatch: 28,
      urgency: 18,
      freshness: 14,
      total: 95,
      label: "Excellent Fit",
      confidence: 0.96
    },
    outreachReadiness: {
      score: 92,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "contact_ready",
    demo_data: true,
    recommendedApproach: {
      openingMessage:
        "Hi Dr. Lin, I saw your requirement regarding an enterprise agentic assistant over Snowflake and Postgres. We specialize in sub-200ms high-precision RAG pipelines, fine-tuned agentic workflows, and Groq LPU accelerated inference.",
      suggestedQuestions: [
        "What is your target throughput and concurrent user concurrency?",
        "Are you planning on-premise VPC inference or managed model endpoints?",
        "Would a 20-minute technical architecture demonstration fit your schedule this week?"
      ],
      likelyObjections: [
        "Data governance and hallucinations risk in production.",
        "Latency constraints on complex multi-step reasoning agents."
      ],
      nextAction: "Demonstrate high-throughput sub-200ms RAG benchmark demo.",
      bestContactTime: "11:00 AM - 3:00 PM PST"
    },
    marketIntelligence: {
      techStack: ["Snowflake", "PostgreSQL", "vLLM", "Pinecone Vector DB"],
      currentNeed: "High-Performance Agentic RAG Pipeline with Strict Governance",
      hiringSignal: "Recruiting Applied AI Researchers",
      fundingSignal: "Series B Growth Budget $200k-$400k",
      competitorInsight: [
        "Evaluated LangChain prototypes; needing hardened production-grade architecture"
      ],
      lastVerifiedDate: "2026-09-03"
    }
  },

  // 21. TOP MEDTECH / DEVICES LEAD (Medical Domain Anchor - BioPulse Diagnostics)
  {
    id: "lead_med_02",
    name: "Sarah Jenkins",
    title: "VP of Medical Software & Regulatory",
    company: {
      name: "BioPulse Diagnostics",
      website: "https://biopulsediagnostics.example",
      industry: "MedTech & Devices",
      companySize: "101-500",
      location: "San Diego, CA, USA",
      headquarters: "San Diego, CA",
      techStack: ["Embedded C++", "Bluetooth Low Energy", "AWS IoT Core", "IEC 62304"],
      hiringSignal: "Recruiting Regulatory Software QA Lead",
      fundingSignal: "Series B $28M (2025)"
    },
    email: "s.jenkins@biopulsediagnostics.example",
    phone: "+1 (858) 555-4420",
    linkedinProfile: "https://linkedin.com/in/sarahjenkins-medtech",
    sourcePlatform: "MedTech RFP Feed",
    originalRequirementUrl: "https://medtechboard.example/rfp/biopulse-telemetry",
    discoveryDate: "2026-09-02",
    requirementText:
      "RFP: Seeking an accredited medical software engineering firm to develop cloud telemetry firmware update and real-time patient vital sign streaming for a wearable cardiac monitor. Solution must strictly comply with FDA 21 CFR Part 11, IEC 62304 Class B, and ISO 13485 requirements.",
    evidenceSnippets: [
      "Cloud telemetry firmware update",
      "Real-time patient vital sign streaming",
      "Wearable cardiac monitor",
      "FDA 21 CFR Part 11",
      "IEC 62304 Class B and ISO 13485"
    ],
    opportunityFit: {
      buyingIntent: 33,
      icpMatch: 28,
      urgency: 16,
      freshness: 14,
      total: 91,
      label: "Excellent Fit",
      confidence: 0.94
    },
    outreachReadiness: {
      score: 90,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "contact_ready",
    demo_data: true,
    recommendedApproach: {
      openingMessage:
        "Hello Sarah, I noticed BioPulse's requirement for IEC 62304 and FDA 21 CFR Part 11 compliant cardiac telemetry. We specialize in IoMT device architectures with full regulatory clearance traceability.",
      suggestedQuestions: [
        "What is your target FDA 510(k) submission timeline?",
        "Are there specific Bluetooth Low Energy gateway protocols in scope?",
        "Would a 25-minute regulatory engineering consult this week fit your schedule?"
      ],
      likelyObjections: [
        "Strict audit trails and verification & validation (V&V) deliverables required.",
        "Fixed-price contract preference with milestone gates."
      ],
      nextAction: "Send IEC 62304 compliance credentials and audit verification sample.",
      bestContactTime: "9:00 AM - 1:00 PM PST"
    },
    marketIntelligence: {
      techStack: ["AWS IoT", "Bluetooth LE", "IEC 62304 Software", "FDA 21 CFR Part 11"],
      currentNeed: "FDA-Compliant Cardiac Telemetry Pipeline & Firmware Over-the-Air",
      hiringSignal: "Expanding Medical Software Testing Team",
      fundingSignal: "Series B Commercialization Allocation $250k-$400k",
      competitorInsight: [
        "Previous firmware agency failed FDA Class B documentation audit"
      ],
      lastVerifiedDate: "2026-09-02"
    }
  },

  // 22. TOP FINTECH / BANKING LEAD (FinTech Domain Anchor - Horizon Financial Global)
  {
    id: "lead_fin_01",
    name: "Vikram Malhotra",
    title: "Head of Core Banking Architecture",
    company: {
      name: "Horizon Financial Global",
      website: "https://horizonfinancial.example",
      industry: "Financial Services & Banking",
      companySize: "1001-5000",
      location: "New York, NY, USA",
      headquarters: "New York, NY",
      techStack: ["Kafka", "Java Spring Boot", "PostgreSQL", "FedNow Rails", "PCI-DSS"],
      hiringSignal: "Hiring 5 Senior Payment Engineers & Core Ledger Specialists",
      fundingSignal: "Assets Under Custody $14B"
    },
    email: "v.malhotra@horizonfinancial.example",
    phone: "+1 (212) 555-8833",
    linkedinProfile: "https://linkedin.com/in/vikrammalhotra-fintech",
    sourcePlatform: "Public Banking Technology RFP Portal",
    originalRequirementUrl: "https://bankingtech.example/rfp/horizon-core-ledger",
    discoveryDate: "2026-09-02",
    requirementText:
      "RFP: Modernizing our retail banking core transaction ledger to a real-time event-driven microservices architecture. Requirements include full ISO 20022 messaging compliance, FedNow real-time rails integration, sub-30ms authorization latency, and PCI-DSS Level 1 certified tokenization.",
    evidenceSnippets: [
      "Modernizing retail banking core transaction ledger",
      "Real-time event-driven microservices architecture",
      "Full ISO 20022 messaging compliance",
      "FedNow real-time rails integration",
      "Sub-30ms authorization latency",
      "PCI-DSS Level 1 certified tokenization"
    ],
    opportunityFit: {
      buyingIntent: 34,
      icpMatch: 28,
      urgency: 17,
      freshness: 14,
      total: 93,
      label: "Excellent Fit",
      confidence: 0.95
    },
    outreachReadiness: {
      score: 95,
      business_email_available: true,
      business_phone_verified: true,
      source_messaging_available: true,
      timezone_identified: true
    },
    dataConfidence: "high",
    status: "contact_ready",
    demo_data: true,
    recommendedApproach: {
      openingMessage:
        "Hi Vikram, I saw Horizon Financial's core ledger modernization RFP for ISO 20022 and FedNow integration. We specialize in high-throughput, low-latency financial event streams with PCI-DSS Level 1 certification.",
      suggestedQuestions: [
        "What is your target TPS (transactions per second) during peak settlement windows?",
        "Are you deploying on private cloud VPC or hybrid mainframe infrastructure?",
        "Would a 30-minute architecture review this Thursday fit your schedule?"
      ],
      likelyObjections: [
        "Rigorous financial regulatory compliance and disaster recovery SLAs.",
        "Integration complexity with legacy core accounting mainframes."
      ],
      nextAction: "Provide ISO 20022 payment orchestration architecture whitepaper.",
      bestContactTime: "9:30 AM - 1:30 PM EST"
    },
    marketIntelligence: {
      techStack: ["Apache Kafka", "Java Spring Boot", "ISO 20022 Rails", "PCI-DSS Level 1"],
      currentNeed: "ISO 20022 Event-Driven Real-Time Banking Ledger Migration",
      hiringSignal: "Recruiting High-Throughput Distributed Systems Engineers",
      fundingSignal: "Modernization Budget Approved $500k-$1M",
      competitorInsight: [
        "Evaluated legacy vendor but rejected due to high licensing and slow deployment"
      ],
      lastVerifiedDate: "2026-09-02"
    }
  }
];

