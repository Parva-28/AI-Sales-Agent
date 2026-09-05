package com.futurrizon.aisalesagent.data

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.delay
import kotlin.random.Random

object SalesAgentRepository {

    // Reactive leads list
    val leads = mutableStateListOf<Lead>().apply {
        addAll(MockData.leads)
    }

    // Reactive telemetry
    var telemetry by mutableStateOf(MockData.defaultTelemetry)
        private set

    var activeDomainId by mutableStateOf("sharepoint")

    // Reactive active call record updated from live voice calls
    var activeCallRecord by mutableStateOf(MockData.callRecord)

    val currentPreset: VerticalPreset
        get() = MockData.verticalPresets.find { it.id == activeDomainId } ?: MockData.verticalPresets.first()

    // Backend gateway config
    var backendGatewayUrl by mutableStateOf("http://10.0.2.2:8000/api/v1")
    var isGatewayConnected by mutableStateOf(false)
        private set

    // Live execution logs from discovery/scoring
    val executionLogs = mutableStateListOf<DiscoveryExecutionLog>()

    // Dynamically computed metrics
    val metrics: OverviewMetrics
        get() = OverviewMetrics(
            opportunitiesDiscovered = leads.size + 3,
            highIntentLeads = leads.count { it.opportunityFit.total >= 80 },
            contactReady = leads.count { it.status == "contact_ready" },
            qualifiedCalls = 1,
            meetingsRecommended = 1
        )

    val funnelStages: List<FunnelStage>
        get() {
            val total = (leads.size + 3).coerceAtLeast(1)
            val relevant = leads.count { it.opportunityFit.total >= 50 }
            val highIntent = leads.count { it.opportunityFit.total >= 80 }
            val contactReady = leads.count { it.status == "contact_ready" }
            return listOf(
                FunnelStage("Scanned", total, 1.0f),
                FunnelStage("Relevant (≥50)", relevant, relevant.toFloat() / total.toFloat()),
                FunnelStage("High Intent (≥80)", highIntent, highIntent.toFloat() / total.toFloat()),
                FunnelStage("Contact Ready", contactReady, contactReady.toFloat() / total.toFloat()),
                FunnelStage("Voice Qualified", 1, 1f / total.toFloat()),
                FunnelStage("Meeting Set", 1, 1f / total.toFloat())
            )
        }

    fun getLeadById(id: String): Lead? = leads.find { it.id == id }

    fun updateLeadStatus(leadId: String, newStatus: String) {
        val index = leads.indexOfFirst { it.id == leadId }
        if (index != -1) {
            leads[index] = leads[index].copy(status = newStatus)
        }
    }

    suspend fun testBackendConnection(): Boolean {
        // Simulates a low-latency heartbeat ping to FastAPI backend
        delay(180)
        isGatewayConnected = !isGatewayConnected
        return isGatewayConnected
    }

    suspend fun recalculateLeadFit(leadId: String): OpportunityFit {
        val lead = getLeadById(leadId) ?: return OpportunityFit(30, 25, 15, 10, 80, "Good Fit", 0.85f)
        
        // Simulate neural re-ranking with Groq LPU speed
        delay(320)
        val jitter = Random.nextInt(-2, 3)
        val newIntent = (lead.opportunityFit.buyingIntent + jitter).coerceIn(10, 35)
        val newIcp = (lead.opportunityFit.icpMatch + Random.nextInt(-1, 2)).coerceIn(10, 30)
        val newUrgency = (lead.opportunityFit.urgency + Random.nextInt(-1, 2)).coerceIn(5, 20)
        val newFreshness = 15 // Updated now
        val newTotal = (newIntent + newIcp + newUrgency + newFreshness).coerceIn(0, 100)

        val newLabel = when {
            newTotal >= 90 -> "Excellent Fit"
            newTotal >= 80 -> "High Fit"
            newTotal >= 65 -> "Strong Fit"
            newTotal >= 50 -> "Moderate Fit"
            else -> "Low Fit"
        }

        val updatedFit = OpportunityFit(
            buyingIntent = newIntent,
            icpMatch = newIcp,
            urgency = newUrgency,
            freshness = newFreshness,
            total = newTotal,
            label = newLabel,
            confidence = 0.94f + Random.nextFloat() * 0.05f
        )

        val index = leads.indexOfFirst { it.id == leadId }
        if (index != -1) {
            leads[index] = leads[index].copy(
                opportunityFit = updatedFit,
                semanticVector = leads[index].semanticVector.copy(
                    cosineSimilarity = 0.92f + (newTotal / 1000f)
                )
            )
        }

        // Update telemetry stats
        telemetry = telemetry.copy(
            inferenceLatencyMs = 126L + Random.nextLong(0, 25),
            tokensPerSec = 820 + Random.nextInt(0, 40)
        )

        return updatedFit
    }

    suspend fun runDynamicDiscovery(
        query: String,
        industryFilter: String,
        minScore: Int,
        domainId: String = "sharepoint",
        onLog: (DiscoveryExecutionLog) -> Unit
    ): Int {
        executionLogs.clear()
        activeDomainId = domainId
        val preset = MockData.verticalPresets.find { it.id == domainId } ?: MockData.verticalPresets.first()

        val steps = listOf(
            Triple("Embedding Generation", "Converting requirement text into 768-dim normalized embedding vectors", 42L),
            Triple("Groq LPU Inference", "Model openai/gpt-oss-20b: Extracting ${preset.shortName} intent & entities", 138L),
            Triple("Vector Cosine Matching", "Evaluating public requirement streams against ICP: ${preset.focus}", 84L),
            Triple("Multi-Factor Scoring", "Computing Intent (35%) + ICP (30%) + Urgency (20%) + Freshness (15%)", 65L),
            Triple("Readiness Enrichment", "Verifying MX record, LinkedIn profile & direct phone signals", 112L),
            Triple("Ranking & Indexing", "Pruning results below min score threshold ($minScore) · Populating store", 38L)
        )

        var totalLatency = 0L
        for (step in steps) {
            delay(step.third * 5) // Paced for visually stunning demo feedback
            totalLatency += step.third
            val log = DiscoveryExecutionLog(
                timestampMs = System.currentTimeMillis(),
                stage = step.first,
                detail = step.second,
                latencyMs = step.third,
                isSuccess = true
            )
            executionLogs.add(log)
            onLog(log)
        }

        // Dynamically synthesize a new high-intent lead matching the active domain
        val template = when (domainId) {
            "healthcare_it" -> DomainLeadTemplate(
                company = "Providence Clinical Health",
                contact = "Dr. Marcus Thorne",
                title = "Chief Medical Information Officer",
                industry = "Healthcare & Life Sciences",
                tech = listOf("Epic Systems", "Cerner EMR", "FHIR APIs", "AWS Healthcare"),
                msg = "Hello Dr. Thorne, I saw Providence Clinical Health's priority RFP for FHIR EHR clinical integration under HIPAA compliance. We specialize in accredited healthcare interoperability pipelines."
            )
            "cloud_devops" -> DomainLeadTemplate(
                company = "Nexus Cloud Architecture",
                contact = "Alex Rivera",
                title = "VP of Cloud Infrastructure",
                industry = "Technology & SaaS",
                tech = listOf("AWS EKS", "Terraform", "Kubernetes", "Docker"),
                msg = "Hi Alex, I saw Nexus Cloud's requirement regarding AWS EKS Kubernetes migration and Zero-Trust infrastructure. We specialize in zero-downtime microservices cutovers."
            )
            "enterprise_ai" -> DomainLeadTemplate(
                company = "Cortex Neural Labs",
                contact = "Dr. Maya Lin",
                title = "Chief Artificial Intelligence Officer",
                industry = "Enterprise AI & Machine Learning",
                tech = listOf("vLLM", "PyTorch", "Pinecone", "Snowflake", "Groq LPU"),
                msg = "Hello Dr. Lin, I noticed Cortex Neural's requirement for enterprise agentic RAG assistant architecture. We specialize in sub-200ms high-throughput inference with strict guardrails."
            )
            "medtech_fda" -> DomainLeadTemplate(
                company = "PulseTech Medical Systems",
                contact = "Sarah Jenkins",
                title = "VP of Medical Software & Regulatory",
                industry = "MedTech & Devices",
                tech = listOf("Embedded C++", "Bluetooth LE", "AWS IoT Core", "IEC 62304"),
                msg = "Hello Sarah, I noticed PulseTech's RFP for FDA 21 CFR Part 11 and IEC 62304 compliant cardiac telemetry firmware. We deliver fully traceable medical software architectures."
            )
            "fintech_banking" -> DomainLeadTemplate(
                company = "Apex Global Financial",
                contact = "Vikram Malhotra",
                title = "Head of Core Banking Architecture",
                industry = "Financial Services & Banking",
                tech = listOf("Kafka", "Java Spring Boot", "FedNow Rails", "PCI-DSS"),
                msg = "Hi Vikram, I saw Apex Global's core banking modernization RFP for ISO 20022 and real-time payment ledgers. We engineer low-latency event-driven financial transaction pipelines."
            )
            else -> DomainLeadTemplate(
                company = "Aether Dynamics Corporation",
                contact = "Elena Carter",
                title = "Digital Workplace Director",
                industry = "Enterprise Business Services",
                tech = listOf("SharePoint Online", "Microsoft 365", "Power Automate"),
                msg = "Hi Elena, I noticed Aether Dynamics' requirement for SharePoint Online and workflow modernization. We specialize in enterprise Microsoft 365 architectures with rapid deployment timelines."
            )
        }

        val leadExists = leads.any { it.company.name.equals(template.company, ignoreCase = true) }
        var addedCount = 0

        if (!leadExists) {
            val newId = "lead_gen_${System.currentTimeMillis() % 10000}"
            val newLead = Lead(
                id = newId,
                name = template.contact,
                title = template.title,
                company = CompanyInfo(
                    name = template.company,
                    industry = template.industry,
                    companySize = "501-1000",
                    location = "Austin, TX, USA",
                    techStack = template.tech,
                    hiringSignal = "Active Hiring for Senior Engineering & Arch Leads",
                    fundingSignal = "Capital Budget Allocated ($350K+)"
                ),
                email = "${template.contact.first().lowercase()}.${template.contact.split(" ").last().lowercase()}@${template.company.lowercase().replace(" ", "")}.example",
                phone = "+1 (512) 555-0819",
                linkedinProfile = "https://linkedin.com/in/${template.contact.lowercase().replace(" ", "")}",
                sourcePlatform = "Public Tech Tender Feed",
                discoveryDate = "2026-09-03",
                requirementText = query,
                evidenceSnippets = listOf(
                    "High-priority RFP requirement in ${preset.shortName}",
                    "Budget verified and technical team vetting partners",
                    "Immediate project timeline with executive sponsorship"
                ),
                opportunityFit = OpportunityFit(
                    buyingIntent = 35,
                    icpMatch = 29,
                    urgency = 18,
                    freshness = 15,
                    total = 97,
                    label = "Excellent Fit",
                    confidence = 0.97f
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
                    cosineSimilarity = 0.982f,
                    matchedEntities = template.tech,
                    confidenceInterval = "±1.2%"
                ),
                status = "contact_ready",
                dataConfidence = "high",
                openingMessage = template.msg,
                suggestedQuestions = listOf(
                    "What is your target go-live date for Phase 1?",
                    "Are there specific regulatory or compliance mandates (HIPAA, SOC 2, PCI-DSS) in scope?",
                    "Would a 25-minute technical architecture review call this Thursday work for your team?"
                ),
                likelyObjections = listOf(
                    "Comparing against legacy incumbent vendors.",
                    "Internal team bandwidth during initial cutover phase."
                ),
                nextAction = "Schedule 25-minute solution scoping session with lead architect.",
                bestContactTime = "9:30 AM - 1:30 PM CST",
                nextBestAction = "Schedule 25-minute solution scoping session with lead architect.",
                nextBestActionReasoning = "Score is 97/100 (High-Intent + Active RFP) with verified decision maker contact information."
            )

            leads.add(0, newLead)
            addedCount = 1
        }

        // Also ensure the anchor lead for this domain is prioritized
        val topLeadIndex = leads.indexOfFirst { it.id == preset.topLeadId }
        if (topLeadIndex > 0) {
            val topLead = leads.removeAt(topLeadIndex)
            leads.add(0, topLead)
        }

        // Update telemetry
        telemetry = telemetry.copy(
            inferenceLatencyMs = 138,
            ttftMs = 78,
            promptTokens = 520,
            completionTokens = 230,
            costUsd = 0.00041
        )

        return addedCount
    }
}

private data class DomainLeadTemplate(
    val company: String,
    val contact: String,
    val title: String,
    val industry: String,
    val tech: List<String>,
    val msg: String
)
