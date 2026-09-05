package com.futurrizon.aisalesagent.data

// ── Technical Data Classes ───────────────────────────────────────────

data class OpportunityFit(
    val buyingIntent: Int,   // out of 35 (weighted)
    val icpMatch: Int,        // out of 30
    val urgency: Int,         // out of 20
    val freshness: Int,       // out of 15
    val total: Int,           // out of 100
    val label: String,
    val confidence: Float
) {
    val formulaDisplay: String
        get() = "35% Intent ($buyingIntent/35) + 30% ICP ($icpMatch/30) + 20% Urgency ($urgency/20) + 15% Freshness ($freshness/15) = $total/100"
}

data class OutreachReadiness(
    val score: Int,
    val businessEmailAvailable: Boolean,
    val businessPhoneVerified: Boolean,
    val sourceMessagingAvailable: Boolean,
    val timezoneIdentified: Boolean
)

data class SemanticVector(
    val dimensions: Int = 768,
    val cosineSimilarity: Float = 0.942f,
    val matchedEntities: List<String> = listOf("SharePoint Online", "M365 Migration", "Exchange Modernization", "Workflow Automation"),
    val confidenceInterval: String = "±2.4%"
)

data class VerticalPreset(
    val id: String,
    val name: String,
    val shortName: String,
    val category: String, // tech, medical, fintech, general
    val companyName: String,
    val focus: String,
    val defaultRequirementText: String,
    val targetIndustry: String,
    val topLeadId: String,
    val topLeadName: String,
    val topLeadCompany: String
)

data class CompanyInfo(
    val name: String,
    val industry: String,
    val companySize: String,
    val location: String,
    val techStack: List<String> = emptyList(),
    val hiringSignal: String? = null,
    val fundingSignal: String? = null,
    val website: String? = null
)

data class Lead(
    val id: String,
    val name: String,
    val title: String,
    val company: CompanyInfo,
    val email: String? = null,
    val phone: String? = null,
    val linkedinProfile: String? = null,
    val sourcePlatform: String,
    val discoveryDate: String,
    val requirementText: String,
    val evidenceSnippets: List<String>,
    val opportunityFit: OpportunityFit,
    val outreachReadiness: OutreachReadiness = OutreachReadiness(75, email != null, phone != null, true, true),
    val semanticVector: SemanticVector = SemanticVector(),
    val status: String,
    val dataConfidence: String,
    val isDuplicate: Boolean = false,
    val duplicateOfId: String? = null,
    // Recommended approach
    val openingMessage: String? = null,
    val suggestedQuestions: List<String> = emptyList(),
    val likelyObjections: List<String> = emptyList(),
    val nextAction: String? = null,
    val bestContactTime: String? = null,
    val nextBestAction: String? = null,
    val nextBestActionReasoning: String? = null,
    // Market intelligence
    val currentNeed: String? = null,
    val competitorInsight: List<String> = emptyList()
)

data class TranscriptEntry(
    val speaker: String, // "agent", "prospect", "system"
    val text: String,
    val timestamp: String,
    val isObjection: Boolean = false,
    val objectionTag: String? = null,
    val sttConfidence: Float = 0.985f,
    val latencyMs: Long = 138L
)

data class CallQualification(
    val need: String,
    val timeline: String,
    val budget: String,
    val decisionProcess: String
)

data class CallRecord(
    val callId: String,
    val leadId: String,
    val prospectName: String,
    val companyName: String,
    val status: String,
    val agentName: String,
    val language: String,
    val durationSeconds: Int,
    val outcome: String,
    val sentiment: String,
    val sentimentScore: Float = 0.88f,
    val summary: String,
    val nextBestAction: String,
    val nextBestActionReasoning: String,
    val qualification: CallQualification,
    val transcript: List<TranscriptEntry>,
    val createdAt: String
)

data class OverviewMetrics(
    val opportunitiesDiscovered: Int,
    val highIntentLeads: Int,
    val contactReady: Int,
    val qualifiedCalls: Int,
    val meetingsRecommended: Int
)

data class FunnelStage(
    val label: String,
    val count: Int,
    val percentage: Float
)

data class SourceStat(
    val name: String,
    val leads: Int,
    val avgScore: Int,
    val highIntent: Int
)

data class AiTelemetry(
    val inferenceLatencyMs: Long = 138,
    val ttftMs: Long = 78,
    val tokensPerSec: Int = 840,
    val promptTokens: Int = 412,
    val completionTokens: Int = 186,
    val model: String = "openai/gpt-oss-20b (Groq LPU)",
    val costUsd: Double = 0.00032,
    val sttLatencyMs: Long = 180,
    val ttsLatencyMs: Long = 160,
    val endToEndRoundtripMs: Long = 478
)

data class DiscoveryExecutionLog(
    val timestampMs: Long,
    val stage: String,
    val detail: String,
    val latencyMs: Long,
    val isSuccess: Boolean = true
)

// ── Benchmark Seed Dataset (17 Canonical Leads) ──────────────────────────────

object MockData {

    val defaultTelemetry = AiTelemetry()

    val leads = listOf(
        // 1. TOP LEAD (Golden Path Anchor - Northstar Operations)
        Lead(
            id = "lead_001",
            name = "Elena Carter",
            title = "Head of Digital Workplace",
            company = CompanyInfo(
                name = "Northstar Operations",
                industry = "Business Services & Logistics",
                companySize = "201-500",
                location = "London, UK",
                techStack = listOf("Microsoft 365", "Azure Active Directory", "Legacy Exchange"),
                hiringSignal = "Hiring 3 IT Systems Analysts in Q3",
                fundingSignal = "Series B $24M (Verified 2025)",
                website = "https://northstar-operations.example"
            ),
            email = "elena.carter@northstar-operations.example",
            phone = null,
            linkedinProfile = "https://linkedin.com/in/elena-carter-digitalworkplace",
            sourcePlatform = "Public Tech Forum",
            discoveryDate = "2026-09-01",
            requirementText = "Looking for a reliable and experienced SharePoint implementation partner to support an upcoming project focused on collaboration, document management and workflow automation. Key requirements include SharePoint Online setup, custom application development, Microsoft 365 integration, migration from legacy systems, user training and post-go-live support.",
            evidenceSnippets = listOf(
                "Looking for a reliable and experienced SharePoint implementation partner",
                "Upcoming project focused on collaboration",
                "SharePoint Online setup",
                "Microsoft 365 integration",
                "Move forward quickly"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 34, icpMatch = 29, urgency = 17, freshness = 12,
                total = 92, label = "Excellent Fit", confidence = 0.95f
            ),
            outreachReadiness = OutreachReadiness(
                score = 78,
                businessEmailAvailable = true,
                businessPhoneVerified = false,
                sourceMessagingAvailable = true,
                timezoneIdentified = true
            ),
            semanticVector = SemanticVector(
                dimensions = 768,
                cosineSimilarity = 0.962f,
                matchedEntities = listOf("SharePoint Online", "M365 Integration", "Legacy Exchange", "Workflow Automation"),
                confidenceInterval = "±1.8%"
            ),
            status = "contact_ready",
            dataConfidence = "high",
            openingMessage = "Hi Elena, I saw your requirement regarding your upcoming SharePoint Online and M365 migration project at Northstar. We specialize in M365 architecture, legacy migrations, and custom workflow automation.",
            suggestedQuestions = listOf(
                "What is your target timeline for retiring the legacy document system?",
                "Are there specific compliance requirements for your M365 tenant?",
                "Would a 30-minute technical scope review this week fit your schedule?"
            ),
            likelyObjections = listOf(
                "We are currently comparing proposals from 2 other vendors.",
                "Internal budget is still pending final Q4 approval."
            ),
            nextAction = "Schedule a 30-minute technical discovery meeting within two business days.",
            bestContactTime = "10:00 AM – 2:00 PM GMT",
            currentNeed = "SharePoint Online Modernization & Legacy Migration",
            competitorInsight = listOf(
                "Evaluated local MSPs but cited lack of SharePoint Online depth",
                "Seeking specialized Microsoft partner with post-go-live support"
            )
        ),

        // 2. High Intent - Apex Healthcare Systems
        Lead(
            id = "lead_002",
            name = "Marcus Vance",
            title = "Director of IT Infrastructure",
            company = CompanyInfo(
                name = "Apex Healthcare Systems",
                industry = "Healthcare & Life Sciences",
                companySize = "501-1000",
                location = "Chicago, IL, USA",
                techStack = listOf("SharePoint 2013", "On-Prem Exchange", "Epic EMR"),
                hiringSignal = "Recruiting Cloud Security Engineer",
                fundingSignal = "Series C $45M (2025)",
                website = "https://apex-healthcare.example"
            ),
            email = "m.vance@apex-healthcare.example",
            phone = "+1 (312) 555-0192",
            linkedinProfile = "https://linkedin.com/in/marcusvance-it",
            sourcePlatform = "Public Tender Directory",
            discoveryDate = "2026-08-31",
            requirementText = "RFP Issued: Enterprise document governance & intranet portal migration from on-premise SharePoint 2013 to SharePoint Online. HIPAA compliance validation required. DMs open for qualified vendors.",
            evidenceSnippets = listOf(
                "RFP Issued",
                "On-premise SharePoint 2013 to SharePoint Online",
                "HIPAA compliance validation required",
                "DMs open for qualified vendors"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 33, icpMatch = 28, urgency = 16, freshness = 11,
                total = 88, label = "High Fit", confidence = 0.92f
            ),
            outreachReadiness = OutreachReadiness(
                score = 95,
                businessEmailAvailable = true,
                businessPhoneVerified = true,
                sourceMessagingAvailable = true,
                timezoneIdentified = true
            ),
            semanticVector = SemanticVector(
                dimensions = 768,
                cosineSimilarity = 0.938f,
                matchedEntities = listOf("SharePoint 2013", "HIPAA Compliance", "Intranet Portal", "RFP Document"),
                confidenceInterval = "±2.1%"
            ),
            status = "reviewed",
            dataConfidence = "high",
            openingMessage = "Hi Marcus, I reviewed Apex Healthcare's RFP for migrating SharePoint 2013 to SharePoint Online with HIPAA validation. We have deep healthcare cloud migration credentials.",
            suggestedQuestions = listOf(
                "How many site collections and terabytes of clinical documents are in scope?",
                "Do you have a specific target cutover date before SharePoint 2013 EOS?"
            ),
            likelyObjections = listOf(
                "Our compliance team needs to vet external vendor BAA agreements.",
                "Board approval needed for expenditures exceeding $200K."
            ),
            nextAction = "Deliver HIPAA-compliant migration architecture scope document.",
            bestContactTime = "9:00 AM – 1:00 PM CST",
            currentNeed = "HIPAA-Compliant SharePoint Online Cloud Migration",
            competitorInsight = listOf(
                "Previously used generalist MSP; looking for specialized Microsoft Partner"
            )
        ),

        // 3. High Intent - Meridian Logistics
        Lead(
            id = "lead_003",
            name = "Sophia Chen",
            title = "VP of Enterprise Technology",
            company = CompanyInfo(
                name = "Meridian Freight Solutions",
                industry = "Transportation & Supply Chain",
                companySize = "1001-5000",
                location = "Singapore",
                techStack = listOf("Microsoft 365", "Power Platform", "SAP ERP"),
                hiringSignal = "Expanding APAC Tech Hub",
                website = "https://meridian-freight.example"
            ),
            email = "sophia.chen@meridian-freight.example",
            phone = "+65 6789 0123",
            linkedinProfile = "https://linkedin.com/in/sophiachen-vpitech",
            sourcePlatform = "Company Career Portal",
            discoveryDate = "2026-08-30",
            requirementText = "Seeking Microsoft Gold Partner for complete Microsoft 365 workflow automation and custom SharePoint intranet rollout across 14 regional offices in APAC.",
            evidenceSnippets = listOf(
                "Seeking Microsoft Gold Partner",
                "Custom SharePoint intranet rollout",
                "Workflow automation"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 32, icpMatch = 29, urgency = 15, freshness = 10,
                total = 86, label = "High Fit", confidence = 0.90f
            ),
            outreachReadiness = OutreachReadiness(
                score = 90,
                businessEmailAvailable = true,
                businessPhoneVerified = true,
                sourceMessagingAvailable = true,
                timezoneIdentified = true
            ),
            semanticVector = SemanticVector(
                dimensions = 768,
                cosineSimilarity = 0.915f,
                matchedEntities = listOf("Power Automate", "Intranet Rollout", "APAC Multi-Region", "M365 Automation"),
                confidenceInterval = "±2.5%"
            ),
            status = "new",
            dataConfidence = "high",
            currentNeed = "Multi-Region APAC SharePoint & Power Automate Rollout"
        ),

        // 4. High Intent - Vanguard Asset Management
        Lead(
            id = "lead_004",
            name = "David Miller",
            title = "Chief Information Officer",
            company = CompanyInfo(
                name = "Vanguard Asset Management",
                industry = "Financial Services",
                companySize = "51-200",
                location = "Frankfurt, Germany",
                techStack = listOf("Legacy File Shares", "Windows Server", "Active Directory"),
                fundingSignal = "AUM €1.2B",
                website = "https://vanguard-assets.example"
            ),
            email = null,
            phone = null,
            linkedinProfile = "https://linkedin.com/in/david-miller-cio-vanguard",
            sourcePlatform = "LinkedIn Public Post",
            discoveryDate = "2026-08-29",
            requirementText = "Our team is struggling with legacy file shares and permissions. Need an expert agency to migrate 50TB of data into SharePoint Online with strict audit logging.",
            evidenceSnippets = listOf(
                "Need an expert agency to migrate 50TB of data",
                "Migrate into SharePoint Online",
                "Strict audit logging"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 31, icpMatch = 27, urgency = 14, freshness = 12,
                total = 84, label = "High Fit", confidence = 0.88f
            ),
            outreachReadiness = OutreachReadiness(
                score = 45,
                businessEmailAvailable = false,
                businessPhoneVerified = false,
                sourceMessagingAvailable = true,
                timezoneIdentified = true
            ),
            semanticVector = SemanticVector(
                dimensions = 768,
                cosineSimilarity = 0.895f,
                matchedEntities = listOf("50TB Migration", "Audit Logging", "NTFS Permissions", "Compliance"),
                confidenceInterval = "±3.0%"
            ),
            status = "new",
            dataConfidence = "medium",
            currentNeed = "50TB File Share to SharePoint Online Migration"
        ),

        // 5. High Intent - Pinnacle Retail Group
        Lead(
            id = "lead_005",
            name = "Rachel Taylor",
            title = "Head of IT Operations",
            company = CompanyInfo(
                name = "Pinnacle Retail Group",
                industry = "Retail & E-commerce",
                companySize = "201-500",
                location = "Toronto, Canada",
                techStack = listOf("Shopify Plus", "Office 365", "Zendesk"),
                website = "https://pinnacle-retail.example"
            ),
            email = "rachel.t@pinnacle-retail.example",
            phone = "+1 (416) 555-9831",
            linkedinProfile = "https://linkedin.com/in/racheltaylor-itop",
            sourcePlatform = "Tech Community Forum",
            discoveryDate = "2026-08-28",
            requirementText = "Looking to hire an IT services partner immediately for SharePoint Power Automate integration and user training sessions.",
            evidenceSnippets = listOf(
                "Hire an IT services partner immediately",
                "SharePoint Power Automate integration",
                "User training sessions"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 30, icpMatch = 26, urgency = 14, freshness = 11,
                total = 81, label = "High Fit", confidence = 0.87f
            ),
            outreachReadiness = OutreachReadiness(
                score = 85,
                businessEmailAvailable = true,
                businessPhoneVerified = true,
                sourceMessagingAvailable = true,
                timezoneIdentified = true
            ),
            semanticVector = SemanticVector(
                dimensions = 768,
                cosineSimilarity = 0.880f,
                matchedEntities = listOf("Power Automate", "User Training", "Immediate Hire"),
                confidenceInterval = "±3.2%"
            ),
            status = "in_campaign",
            dataConfidence = "high",
            currentNeed = "Power Automate & SharePoint Team Training"
        ),

        // 6. Moderate Fit - Zenith Software Systems
        Lead(
            id = "lead_006",
            name = "Vikram Patel",
            title = "Senior IT Lead",
            company = CompanyInfo(
                name = "Zenith Software Systems",
                industry = "Information Technology",
                companySize = "11-50",
                location = "Bengaluru, India",
                techStack = listOf("Google Workspace", "AWS", "Jira"),
                website = "https://zenith-soft.example"
            ),
            email = "vikram@zenith-soft.example",
            phone = "+91 98765 43210",
            sourcePlatform = "Public Directory",
            discoveryDate = "2026-08-27",
            requirementText = "Evaluating cloud storage options. Might consider SharePoint Online or Google Workspace depending on pricing.",
            evidenceSnippets = listOf("Evaluating cloud storage options", "Might consider SharePoint Online"),
            opportunityFit = OpportunityFit(
                buyingIntent = 22, icpMatch = 20, urgency = 10, freshness = 9,
                total = 61, label = "Moderate Fit", confidence = 0.72f
            ),
            outreachReadiness = OutreachReadiness(score = 70, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "reviewed",
            dataConfidence = "medium",
            currentNeed = "Cloud Storage Evaluation"
        ),

        // 7. Moderate Fit - Summit Engineering
        Lead(
            id = "lead_007",
            name = "Karen White",
            title = "Operations Manager",
            company = CompanyInfo(
                name = "Summit Engineering",
                industry = "Construction & Engineering",
                companySize = "51-200",
                location = "Denver, CO, USA",
                website = "https://summit-eng.example"
            ),
            email = null,
            phone = null,
            sourcePlatform = "Company Blog",
            discoveryDate = "2026-08-26",
            requirementText = "Planning to upgrade internal communications over the next 6-12 months. Looking into Microsoft 365 licensing.",
            evidenceSnippets = listOf("Next 6-12 months", "Looking into Microsoft 365 licensing"),
            opportunityFit = OpportunityFit(
                buyingIntent = 18, icpMatch = 21, urgency = 8, freshness = 11,
                total = 58, label = "Moderate Fit", confidence = 0.65f
            ),
            outreachReadiness = OutreachReadiness(score = 40, businessEmailAvailable = false, businessPhoneVerified = false, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "reviewed",
            dataConfidence = "medium",
            currentNeed = "Internal Communications Upgrade"
        ),

        // 8. Low-Mid Fit - Pacific Horizon Media
        Lead(
            id = "lead_008",
            name = "Alexander Kim",
            title = "Digital Transformation Lead",
            company = CompanyInfo(
                name = "Pacific Horizon Media",
                industry = "Media & Entertainment",
                companySize = "201-500",
                location = "Los Angeles, CA, USA"
            ),
            email = "a.kim@pac-horizon.example",
            phone = "+1 (310) 555-8820",
            sourcePlatform = "Public Discussion Group",
            discoveryDate = "2026-08-25",
            requirementText = "Has anyone configured custom SharePoint lists for asset tracking? Want to know if standard templates work.",
            evidenceSnippets = listOf("Configured custom SharePoint lists"),
            opportunityFit = OpportunityFit(
                buyingIntent = 15, icpMatch = 24, urgency = 9, freshness = 7,
                total = 55, label = "Low-Mid Fit", confidence = 0.60f
            ),
            outreachReadiness = OutreachReadiness(score = 75, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = false, timezoneIdentified = true),
            status = "new",
            dataConfidence = "medium"
        ),

        // 9. Low Fit (Small Size) - Tardis Consulting
        Lead(
            id = "lead_009",
            name = "Clara Oswald",
            title = "Office Coordinator",
            company = CompanyInfo(
                name = "Tardis Consulting",
                industry = "Management Consulting",
                companySize = "1-10",
                location = "London, UK"
            ),
            email = "clara@tardis-consulting.example",
            phone = "+44 20 7946 0912",
            sourcePlatform = "Public Q&A Forum",
            discoveryDate = "2026-08-24",
            requirementText = "How hard is it to set up SharePoint for a small 5-person consulting business?",
            evidenceSnippets = listOf("Small 5-person consulting business"),
            opportunityFit = OpportunityFit(
                buyingIntent = 16, icpMatch = 10, urgency = 12, freshness = 14,
                total = 52, label = "Low Fit (Small Size)", confidence = 0.70f
            ),
            outreachReadiness = OutreachReadiness(score = 80, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "new",
            dataConfidence = "high"
        ),

        // 10. Low Fit (Licensing Only) - Rio Industrial Corp
        Lead(
            id = "lead_010",
            name = "Gabriel Santos",
            title = "IT Project Coordinator",
            company = CompanyInfo(
                name = "Rio Industrial Corp",
                industry = "Manufacturing",
                companySize = "501-1000",
                location = "Sao Paulo, Brazil"
            ),
            email = "gabriel.s@rio-industrial.example",
            phone = "+55 11 9876-5432",
            sourcePlatform = "Public Tender Board",
            discoveryDate = "2026-08-23",
            requirementText = "RFI: Exploring Microsoft 365 licensing packages for South American branch offices.",
            evidenceSnippets = listOf("RFI: Exploring Microsoft 365 licensing"),
            opportunityFit = OpportunityFit(
                buyingIntent = 14, icpMatch = 20, urgency = 6, freshness = 10,
                total = 50, label = "Low Fit (Licensing Only)", confidence = 0.68f
            ),
            outreachReadiness = OutreachReadiness(score = 70, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "new",
            dataConfidence = "medium"
        ),

        // 11. Unqualified (Venting) - Freelance Developer
        Lead(
            id = "lead_011",
            name = "Jason Bourne",
            title = "Freelance Developer",
            company = CompanyInfo(
                name = "Self-Employed",
                industry = "Software",
                companySize = "1",
                location = "Paris, France"
            ),
            email = "jason@jason-dev.example",
            phone = null,
            sourcePlatform = "Public Social Feed",
            discoveryDate = "2026-08-22",
            requirementText = "Why is SharePoint sync erroring out on Mac again? Super frustrating morning.",
            evidenceSnippets = listOf("Sync erroring out"),
            opportunityFit = OpportunityFit(
                buyingIntent = 5, icpMatch = 5, urgency = 15, freshness = 10,
                total = 35, label = "Unqualified (Venting)", confidence = 0.85f
            ),
            outreachReadiness = OutreachReadiness(score = 30, businessEmailAvailable = true, businessPhoneVerified = false, sourceMessagingAvailable = false, timezoneIdentified = true),
            status = "not_qualified",
            dataConfidence = "low"
        ),

        // 12. Unqualified (Promo) - CloudTools Marketing
        Lead(
            id = "lead_012",
            name = "Samantha Wright",
            title = "Marketing Lead",
            company = CompanyInfo(
                name = "CloudTools Marketing",
                industry = "Marketing",
                companySize = "11-50",
                location = "Austin, TX, USA"
            ),
            email = "sam@cloudtools.example",
            phone = "+1 (512) 555-3344",
            sourcePlatform = "Public Post",
            discoveryDate = "2026-08-21",
            requirementText = "Join our upcoming webinar on SharePoint vs Notion for modern team documentation!",
            evidenceSnippets = listOf("Join our upcoming webinar"),
            opportunityFit = OpportunityFit(
                buyingIntent = 2, icpMatch = 10, urgency = 2, freshness = 12,
                total = 26, label = "Unqualified (Promo)", confidence = 0.92f
            ),
            outreachReadiness = OutreachReadiness(score = 85, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "not_qualified",
            dataConfidence = "high"
        ),

        // 13. Unqualified - Oasis Sound Studio
        Lead(
            id = "lead_013",
            name = "Liam Gallagher",
            title = "Audio Engineer",
            company = CompanyInfo(
                name = "Oasis Sound Studio",
                industry = "Music & Events",
                companySize = "1-10",
                location = "Manchester, UK"
            ),
            email = "liam@oasissound.example",
            phone = null,
            sourcePlatform = "Public Discussion Board",
            discoveryDate = "2026-08-20",
            requirementText = "Does Microsoft OneDrive or SharePoint support 24-bit WAV file streaming?",
            evidenceSnippets = listOf("WAV file streaming"),
            opportunityFit = OpportunityFit(
                buyingIntent = 4, icpMatch = 2, urgency = 5, freshness = 8,
                total = 19, label = "Unqualified", confidence = 0.80f
            ),
            outreachReadiness = OutreachReadiness(score = 40, businessEmailAvailable = true, businessPhoneVerified = false, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "not_qualified",
            dataConfidence = "medium"
        ),

        // 14. Unqualified (Internal Hiring) - Apex Staffing Agency
        Lead(
            id = "lead_014",
            name = "Tanya Sharma",
            title = "HR Executive",
            company = CompanyInfo(
                name = "Apex Staffing Agency",
                industry = "Recruiting",
                companySize = "11-50",
                location = "Mumbai, India"
            ),
            email = "tanya@apexstaffing.example",
            phone = "+91 22 4567 8901",
            sourcePlatform = "Job Board",
            discoveryDate = "2026-08-19",
            requirementText = "Hiring full-time internal SharePoint Administrator for Mumbai office. Salary ₹12 LPA.",
            evidenceSnippets = listOf("Hiring full-time internal SharePoint Administrator"),
            opportunityFit = OpportunityFit(
                buyingIntent = 8, icpMatch = 15, urgency = 5, freshness = 6,
                total = 34, label = "Unqualified (Internal Hiring)", confidence = 0.90f
            ),
            outreachReadiness = OutreachReadiness(score = 80, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "not_qualified",
            dataConfidence = "high"
        ),

        // 15. Unqualified (Student) - University Tech Lab
        Lead(
            id = "lead_015",
            name = "Oliver Twist",
            title = "Student Intern",
            company = CompanyInfo(
                name = "University Tech Lab",
                industry = "Education",
                companySize = "1000+",
                location = "Oxford, UK"
            ),
            email = "otwist@unitech.example",
            phone = null,
            sourcePlatform = "Student Portal",
            discoveryDate = "2026-08-18",
            requirementText = "Looking for free SharePoint tutorials for my computer science assignment.",
            evidenceSnippets = listOf("Free SharePoint tutorials"),
            opportunityFit = OpportunityFit(
                buyingIntent = 1, icpMatch = 1, urgency = 4, freshness = 9,
                total = 15, label = "Unqualified (Student)", confidence = 0.98f
            ),
            outreachReadiness = OutreachReadiness(score = 30, businessEmailAvailable = true, businessPhoneVerified = false, sourceMessagingAvailable = false, timezoneIdentified = true),
            status = "not_qualified",
            dataConfidence = "high"
        ),

        // 16. DUPLICATE FLAGGED RECORD 1
        Lead(
            id = "lead_016",
            name = "E. Carter (Duplicate Record)",
            title = "Digital Workplace Manager",
            company = CompanyInfo(
                name = "Northstar Ops Ltd",
                industry = "Business Services",
                companySize = "201-500",
                location = "London, UK"
            ),
            email = "elena.carter@northstar-operations.example",
            phone = null,
            sourcePlatform = "Aggregated Directory Feed",
            discoveryDate = "2026-09-01",
            requirementText = "SharePoint implementation partner required for document management and Microsoft 365 setup.",
            evidenceSnippets = listOf("SharePoint implementation partner required"),
            opportunityFit = OpportunityFit(
                buyingIntent = 33, icpMatch = 29, urgency = 16, freshness = 12,
                total = 90, label = "Duplicate Risk", confidence = 0.90f
            ),
            outreachReadiness = OutreachReadiness(score = 75, businessEmailAvailable = true, businessPhoneVerified = false, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "reviewed",
            dataConfidence = "medium",
            isDuplicate = true,
            duplicateOfId = "lead_001"
        ),

        // 17. DUPLICATE FLAGGED RECORD 2
        Lead(
            id = "lead_017",
            name = "M. Vance (Duplicate RFP)",
            title = "IT Infrastructure Director",
            company = CompanyInfo(
                name = "Apex Healthcare Systems Corp",
                industry = "Healthcare",
                companySize = "501-1000",
                location = "Chicago, IL, USA"
            ),
            email = "m.vance@apex-healthcare.example",
            phone = "+1 (312) 555-0192",
            sourcePlatform = "Secondary Tender Portal",
            discoveryDate = "2026-08-31",
            requirementText = "RFP: SharePoint 2013 on-prem migration to SharePoint Online with HIPAA verification.",
            evidenceSnippets = listOf("SharePoint 2013 on-prem migration"),
            opportunityFit = OpportunityFit(
                buyingIntent = 32, icpMatch = 28, urgency = 16, freshness = 11,
                total = 87, label = "Duplicate Risk", confidence = 0.89f
            ),
            outreachReadiness = OutreachReadiness(score = 95, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "reviewed",
            dataConfidence = "medium",
            isDuplicate = true,
            duplicateOfId = "lead_002"
        ),

        // 18. TOP HEALTHCARE IT LEAD (Medical Domain Anchor - St. Jude Regional Health)
        Lead(
            id = "lead_med_01",
            name = "Dr. Aris Thorne",
            title = "Chief Medical Information Officer",
            company = CompanyInfo(
                name = "St. Jude Regional Health System",
                industry = "Healthcare & Life Sciences",
                companySize = "1001-5000",
                location = "Boston, MA, USA",
                techStack = listOf("Epic Systems", "Cerner EMR", "HL7 FHIR APIs", "AWS Healthcare"),
                hiringSignal = "Hiring 4 Clinical Systems Analysts & Integration Architects",
                fundingSignal = "Annual Operating Revenue $840M"
            ),
            email = "a.thorne@stjude-regionalhealth.example",
            phone = "+1 (617) 555-0182",
            sourcePlatform = "Healthcare RFP & Tender Board",
            discoveryDate = "2026-09-02",
            requirementText = "RFP Issued: Urgent health system clinical workflow modernization. Seeking certified healthcare IT partner to build bidirectional FHIR and HL7 integration between our Epic Systems EHR and clinical analytics portal under strict HIPAA and HITECH compliance. Must sign BAA and complete security audit within 60 days.",
            evidenceSnippets = listOf(
                "Urgent health system clinical workflow modernization",
                "Bidirectional FHIR and HL7 integration",
                "Epic Systems EHR and clinical analytics portal",
                "Strict HIPAA and HITECH compliance"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 35, icpMatch = 29, urgency = 18, freshness = 14,
                total = 96, label = "Excellent Fit", confidence = 0.96f
            ),
            outreachReadiness = OutreachReadiness(score = 95, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "contact_ready",
            dataConfidence = "high"
        ),

        // 19. TOP CLOUD & DEVOPS LEAD (Tech Domain Anchor - CloudScale Systems)
        Lead(
            id = "lead_tech_01",
            name = "Alex Rivera",
            title = "VP of Cloud Infrastructure",
            company = CompanyInfo(
                name = "CloudScale Systems",
                industry = "Technology & SaaS",
                companySize = "501-1000",
                location = "San Francisco, CA, USA",
                techStack = listOf("AWS EKS", "Kubernetes", "Terraform", "Docker", "Datadog"),
                hiringSignal = "Recruiting 6 Principal Site Reliability Engineers",
                fundingSignal = "Series D $70M (2025)"
            ),
            email = "alex.rivera@cloudscalesystems.example",
            phone = "+1 (415) 555-9014",
            sourcePlatform = "Public Tech Forum / Cloud Advisory Feed",
            discoveryDate = "2026-09-02",
            requirementText = "Seeking an enterprise Cloud Architecture partner to lead our migration from legacy on-premises VMware data centers to AWS EKS with Terraform Infrastructure-as-Code. Must implement automated multi-region failover, Zero-Trust networking, and SOC 2 Type II audit logging across 45 microservices.",
            evidenceSnippets = listOf(
                "Migration from legacy on-premises VMware data centers",
                "AWS EKS with Terraform Infrastructure-as-Code",
                "Automated multi-region failover",
                "Zero-Trust networking"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 34, icpMatch = 29, urgency = 17, freshness = 14,
                total = 94, label = "Excellent Fit", confidence = 0.95f
            ),
            outreachReadiness = OutreachReadiness(score = 95, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "contact_ready",
            dataConfidence = "high"
        ),

        // 20. TOP ENTERPRISE AI LEAD (Tech Domain Anchor - Apex Neural Technologies)
        Lead(
            id = "lead_tech_02",
            name = "Dr. Maya Lin",
            title = "Chief Artificial Intelligence Officer",
            company = CompanyInfo(
                name = "Apex Neural Technologies",
                industry = "Enterprise AI & Machine Learning",
                companySize = "201-500",
                location = "Seattle, WA, USA",
                techStack = listOf("Python", "PyTorch", "vLLM", "Pinecone", "Snowflake", "Groq LPU"),
                hiringSignal = "Hiring 3 Research Engineers & Agentic Systems Specialists",
                fundingSignal = "Series B $32M (Verified 2025)"
            ),
            email = "m.lin@apexneural.example",
            phone = "+1 (206) 555-7731",
            sourcePlatform = "Public AI Engineering Community",
            discoveryDate = "2026-09-03",
            requirementText = "Looking for an applied AI consultancy to build an enterprise-grade agentic knowledge assistant integrated with our proprietary PostgreSQL and Snowflake data lake. Key requirements include sub-200ms latency, high retrieval precision with rerankers, guardrail filtering, and audit logging for sensitive customer records.",
            evidenceSnippets = listOf(
                "Enterprise-grade agentic knowledge assistant",
                "Integrated with PostgreSQL and Snowflake data lake",
                "Sub-200ms latency",
                "High retrieval precision with rerankers"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 35, icpMatch = 28, urgency = 18, freshness = 14,
                total = 95, label = "Excellent Fit", confidence = 0.96f
            ),
            outreachReadiness = OutreachReadiness(score = 92, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "contact_ready",
            dataConfidence = "high"
        ),

        // 21. TOP MEDTECH / DEVICES LEAD (Medical Domain Anchor - BioPulse Diagnostics)
        Lead(
            id = "lead_med_02",
            name = "Sarah Jenkins",
            title = "VP of Medical Software & Regulatory",
            company = CompanyInfo(
                name = "BioPulse Diagnostics",
                industry = "MedTech & Devices",
                companySize = "101-500",
                location = "San Diego, CA, USA",
                techStack = listOf("Embedded C++", "Bluetooth Low Energy", "AWS IoT Core", "IEC 62304"),
                hiringSignal = "Recruiting Regulatory Software QA Lead",
                fundingSignal = "Series B $28M (2025)"
            ),
            email = "s.jenkins@biopulsediagnostics.example",
            phone = "+1 (858) 555-4420",
            sourcePlatform = "MedTech RFP Feed",
            discoveryDate = "2026-09-02",
            requirementText = "RFP: Seeking an accredited medical software engineering firm to develop cloud telemetry firmware update and real-time patient vital sign streaming for a wearable cardiac monitor. Solution must strictly comply with FDA 21 CFR Part 11, IEC 62304 Class B, and ISO 13485 requirements.",
            evidenceSnippets = listOf(
                "Cloud telemetry firmware update",
                "Real-time patient vital sign streaming",
                "Wearable cardiac monitor",
                "FDA 21 CFR Part 11"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 33, icpMatch = 28, urgency = 16, freshness = 14,
                total = 91, label = "Excellent Fit", confidence = 0.94f
            ),
            outreachReadiness = OutreachReadiness(score = 90, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "contact_ready",
            dataConfidence = "high"
        ),

        // 22. TOP FINTECH / BANKING LEAD (FinTech Domain Anchor - Horizon Financial Global)
        Lead(
            id = "lead_fin_01",
            name = "Vikram Malhotra",
            title = "Head of Core Banking Architecture",
            company = CompanyInfo(
                name = "Horizon Financial Global",
                industry = "Financial Services & Banking",
                companySize = "1001-5000",
                location = "New York, NY, USA",
                techStack = listOf("Kafka", "Java Spring Boot", "PostgreSQL", "FedNow Rails", "PCI-DSS"),
                hiringSignal = "Hiring 5 Senior Payment Engineers & Core Ledger Specialists",
                fundingSignal = "Assets Under Custody $14B"
            ),
            email = "v.malhotra@horizonfinancial.example",
            phone = "+1 (212) 555-8833",
            sourcePlatform = "Public Banking Technology RFP Portal",
            discoveryDate = "2026-09-02",
            requirementText = "RFP: Modernizing our retail banking core transaction ledger to a real-time event-driven microservices architecture. Requirements include full ISO 20022 messaging compliance, FedNow real-time rails integration, sub-30ms authorization latency, and PCI-DSS Level 1 certified tokenization.",
            evidenceSnippets = listOf(
                "Modernizing retail banking core transaction ledger",
                "Real-time event-driven microservices architecture",
                "Full ISO 20022 messaging compliance",
                "FedNow real-time rails integration"
            ),
            opportunityFit = OpportunityFit(
                buyingIntent = 34, icpMatch = 28, urgency = 17, freshness = 14,
                total = 93, label = "Excellent Fit", confidence = 0.95f
            ),
            outreachReadiness = OutreachReadiness(score = 95, businessEmailAvailable = true, businessPhoneVerified = true, sourceMessagingAvailable = true, timezoneIdentified = true),
            status = "contact_ready",
            dataConfidence = "high"
        )
    )

    val verticalPresets = listOf(
        VerticalPreset(
            id = "sharepoint",
            name = "SharePoint & Modern Workplace",
            shortName = "SharePoint / M365",
            category = "general",
            companyName = "Futurrizon IT Solutions",
            focus = "SharePoint & Microsoft 365 Enterprise Solutions",
            defaultRequirementText = "Looking for a reliable and experienced SharePoint implementation partner to support an upcoming project focused on collaboration, document management and workflow automation. Key requirements include SharePoint Online setup, custom application development, Microsoft 365 integration, migration from legacy systems, user training and post-go-live support.",
            targetIndustry = "Business Services & Healthcare",
            topLeadId = "lead_001",
            topLeadName = "Elena Carter",
            topLeadCompany = "Northstar Operations"
        ),
        VerticalPreset(
            id = "healthcare_it",
            name = "Healthcare IT & EHR/EMR Integration",
            shortName = "Healthcare IT & EHR",
            category = "medical",
            companyName = "MedVantage Health Informatics",
            focus = "Clinical EHR Integration & HIPAA-Compliant Healthcare Cloud",
            defaultRequirementText = "RFP Issued: Urgent health system clinical workflow modernization. Seeking certified healthcare IT partner to build bidirectional FHIR and HL7 integration between our Epic Systems EHR and clinical analytics portal under strict HIPAA and HITECH compliance. Must sign BAA and complete security audit within 60 days.",
            targetIndustry = "Hospital Networks & Health Systems",
            topLeadId = "lead_med_01",
            topLeadName = "Dr. Aris Thorne",
            topLeadCompany = "St. Jude Regional Health System"
        ),
        VerticalPreset(
            id = "cloud_devops",
            name = "Cloud Architecture & DevOps",
            shortName = "Cloud & DevOps",
            category = "tech",
            companyName = "StratusScale Cloud Advisory",
            focus = "Multi-Cloud Migration, Kubernetes & Infrastructure as Code",
            defaultRequirementText = "Seeking an enterprise Cloud Architecture partner to lead our migration from legacy on-premises VMware data centers to AWS EKS with Terraform Infrastructure-as-Code. Must implement automated multi-region failover, Zero-Trust networking, and SOC 2 Type II audit logging across 45 microservices.",
            targetIndustry = "SaaS & Cloud Infrastructure",
            topLeadId = "lead_tech_01",
            topLeadName = "Alex Rivera",
            topLeadCompany = "CloudScale Systems"
        ),
        VerticalPreset(
            id = "enterprise_ai",
            name = "Enterprise AI & Agentic Systems",
            shortName = "AI / ML Systems",
            category = "tech",
            companyName = "Synthetix AI Solutions",
            focus = "Enterprise LLM Engineering, RAG Pipelines & Multi-Agent Workflows",
            defaultRequirementText = "Looking for an applied AI consultancy to build an enterprise-grade agentic knowledge assistant integrated with our proprietary PostgreSQL and Snowflake data lake. Key requirements include sub-200ms latency, high retrieval precision with rerankers, guardrail filtering, and audit logging for sensitive customer records.",
            targetIndustry = "Enterprise AI & Machine Learning",
            topLeadId = "lead_tech_02",
            topLeadName = "Dr. Maya Lin",
            topLeadCompany = "Apex Neural Technologies"
        ),
        VerticalPreset(
            id = "medtech_fda",
            name = "MedTech & FDA Medical Software",
            shortName = "MedTech & Devices",
            category = "medical",
            companyName = "BioPulse Regulatory Engineering",
            focus = "FDA SaMD Compliance, IoMT Telemetry & ISO 13485 Quality Systems",
            defaultRequirementText = "RFP: Seeking an accredited medical software engineering firm to develop cloud telemetry firmware update and real-time patient vital sign streaming for a wearable cardiac monitor. Solution must strictly comply with FDA 21 CFR Part 11, IEC 62304 Class B, and ISO 13485 requirements.",
            targetIndustry = "Medical Device Manufacturers & BioTech",
            topLeadId = "lead_med_02",
            topLeadName = "Sarah Jenkins",
            topLeadCompany = "BioPulse Diagnostics"
        ),
        VerticalPreset(
            id = "fintech_banking",
            name = "FinTech & Core Banking Modernization",
            shortName = "FinTech & Banking",
            category = "fintech",
            companyName = "Axiom FinTech Consulting",
            focus = "ISO 20022 Real-Time Payment Ledgers, Fraud AI & Core Banking",
            defaultRequirementText = "RFP: Modernizing our retail banking core transaction ledger to a real-time event-driven microservices architecture. Requirements include full ISO 20022 messaging compliance, FedNow real-time rails integration, sub-30ms authorization latency, and PCI-DSS Level 1 certified tokenization.",
            targetIndustry = "Commercial Banking & Payments",
            topLeadId = "lead_fin_01",
            topLeadName = "Vikram Malhotra",
            topLeadCompany = "Horizon Financial Global"
        )
    )

    val metrics = OverviewMetrics(
        opportunitiesDiscovered = 20,
        highIntentLeads = 5,
        contactReady = 4,
        qualifiedCalls = 1,
        meetingsRecommended = 1
    )

    val callRecord = CallRecord(
        callId = "call_001",
        leadId = "lead_001",
        prospectName = "Elena Carter",
        companyName = "Northstar Operations",
        status = "completed",
        agentName = "Aria (AI Voice Agent)",
        language = "en",
        durationSeconds = 134,
        outcome = "Qualified — Meeting Requested",
        sentiment = "Positive",
        sentimentScore = 0.92f,
        summary = "Elena confirmed Northstar's active requirement for SharePoint Online setup and Microsoft 365 integration. The legacy Exchange migration is a top priority for Q4. She expressed strong interest in a technical scoping session and requested a follow-up meeting on Thursday.",
        nextBestAction = "Schedule a 30-minute technical discovery meeting for Thursday 10 AM GMT.",
        nextBestActionReasoning = "Prospect confirmed budget allocation, stated urgency due to end-of-support timelines, and explicitly requested a technical consultation. High buying intent with clear decision-making authority.",
        qualification = CallQualification(
            need = "SharePoint Online setup, M365 integration, legacy Exchange migration",
            timeline = "Q4 2026 — wants to begin within 6 weeks",
            budget = "Allocated $150K–$300K for digital workplace modernization",
            decisionProcess = "Elena is the primary decision-maker with CTO sign-off required for contracts > $200K"
        ),
        transcript = listOf(
            TranscriptEntry("system", "Call connected · Encrypted WebRTC Session", "00:00", false, null, 1.0f, 24),
            TranscriptEntry("agent", "Hi Elena, this is Aria calling from Futurrizon IT Solutions. Thank you for taking my call. I noticed Northstar Operations posted a requirement for a SharePoint implementation partner — I'd love to understand your needs better.", "00:03", false, null, 0.99f, 138),
            TranscriptEntry("prospect", "Hi Aria, yes — we're actively looking. We have a big project coming up around collaboration and document management. Our current setup on legacy Exchange is really showing its age.", "00:18", false, null, 0.98f, 182),
            TranscriptEntry("agent", "I completely understand. Many of our clients have been in similar situations with legacy systems. Could you tell me about your key priorities for the migration?", "00:32", false, null, 0.99f, 142),
            TranscriptEntry("prospect", "Sure. The main priorities are SharePoint Online setup, integrating with our existing Microsoft 365 environment, and migrating off our legacy Exchange platform. We also need custom workflow automation and post-go-live support.", "00:45", false, null, 0.97f, 195),
            TranscriptEntry("agent", "That aligns perfectly with our core expertise. We've delivered similar projects for companies in the 200-500 employee range. What's your target timeline for getting this project started?", "01:02", false, null, 0.99f, 135),
            TranscriptEntry("prospect", "We're looking at Q4 this year. Ideally we'd begin the technical scoping within the next 6 weeks. Budget has already been allocated internally.", "01:15", false, null, 0.98f, 178),
            TranscriptEntry("prospect", "I should mention — we are currently comparing proposals from 2 other vendors as well.", "01:25", true, "OBJECTION_COMPETITOR_EVALUATION", 0.99f, 160),
            TranscriptEntry("agent", "That's absolutely fair. Competition keeps everyone sharp. What I can offer is a no-commitment technical scoping session where we map your current environment and propose a phased migration plan. Would a 30-minute meeting on Thursday work for you?", "01:32", false, null, 0.99f, 140),
            TranscriptEntry("prospect", "Thursday at 10 AM would work perfectly. Can you send over a calendar invite?", "01:50", false, null, 0.98f, 170),
            TranscriptEntry("agent", "Absolutely, I'll send that over right away. Elena, thank you for your time — I'm looking forward to our conversation on Thursday.", "01:58", false, null, 0.99f, 130),
            TranscriptEntry("prospect", "Great, thanks Aria. Talk to you then.", "02:08", false, null, 0.99f, 155),
            TranscriptEntry("system", "Call completed — Qualified · CRM Webhook Dispatched", "02:14", false, null, 1.0f, 18)
        ),
        createdAt = "2026-09-01T14:30:00Z"
    )

    val discoverySteps = listOf(
        "Ingesting requirement text & calculating 768-dim semantic embedding…",
        "Groq LPU (openai/gpt-oss-20b): Extracting intent, tech stack & urgency entities…",
        "Matching offerings against Ideal Customer Profile (SharePoint / M365 IT Consulting)…",
        "Executing multi-factor scoring: Intent (35%) + ICP (30%) + Urgency (20%) + Freshness (15%)…",
        "Verifying Outreach Readiness (Business Email, Direct Phone, LinkedIn, Timezone)…",
        "Synthesizing customized opening messages & objection mitigation strategies…",
        "Discovery complete — Ranked leads populated to workspace."
    )

    val funnelData = listOf(
        FunnelStage("Scanned", 20, 1.0f),
        FunnelStage("Relevant", 17, 0.85f),
        FunnelStage("High Intent (≥80)", 5, 0.25f),
        FunnelStage("Contact Ready", 4, 0.20f),
        FunnelStage("Voice Qualified", 1, 0.05f),
        FunnelStage("Meeting Set", 1, 0.05f)
    )

    val scoreDistribution = listOf(
        Pair("90-100", 2),
        Pair("80-89", 3),
        Pair("70-79", 4),
        Pair("60-69", 3),
        Pair("50-59", 2),
        Pair("40-49", 2),
        Pair("< 40", 1)
    )

    val sourcePerformance = listOf(
        SourceStat("Public Tech Forum", 5, 82, 3),
        SourceStat("LinkedIn Job Post", 4, 74, 1),
        SourceStat("Public RFP Board", 3, 68, 1),
        SourceStat("Company Blog", 3, 55, 0),
        SourceStat("Trade Conference", 2, 48, 0)
    )

    fun getLeadById(id: String): Lead? = leads.find { it.id == id }
}
