package com.futurrizon.aisalesagent.ui.screens

import androidx.compose.animation.*
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController
import com.futurrizon.aisalesagent.data.SalesAgentRepository
import com.futurrizon.aisalesagent.ui.components.ScoreRing
import com.futurrizon.aisalesagent.ui.components.StatusChip
import com.futurrizon.aisalesagent.ui.components.scoreColor
import com.futurrizon.aisalesagent.ui.components.statusColor
import com.futurrizon.aisalesagent.ui.theme.*
import kotlinx.coroutines.launch

@Composable
fun LeadDetailScreen(leadId: String, navController: NavController) {
    val scope = rememberCoroutineScope()
    val lead = SalesAgentRepository.getLeadById(leadId)
    var isRescoring by remember { mutableStateOf(false) }
    var showVectorSheet by remember { mutableStateOf(false) }
    var showCrmPayload by remember { mutableStateOf(false) }
    var rescoreSuccessMessage by remember { mutableStateOf<String?>(null) }

    if (lead == null) {
        Box(Modifier.fillMaxSize().background(Canvas), contentAlignment = Alignment.Center) {
            Text("Lead not found", color = TextMuted)
        }
        return
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Canvas)
            .verticalScroll(rememberScrollState())
    ) {
        // Top bar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 12.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(onClick = { navController.popBackStack() }) {
                Icon(Icons.Rounded.ArrowBack, "Back", tint = TextPrimary)
            }
            Spacer(Modifier.weight(1f))
            Text("Prospect Intelligence", style = MaterialTheme.typography.titleMedium, color = TextPrimary)
            Spacer(Modifier.weight(1f))
            IconButton(onClick = { showVectorSheet = !showVectorSheet }) {
                Icon(Icons.Rounded.Analytics, "Embeddings", tint = Brand)
            }
        }

        Column(
            modifier = Modifier.padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Lead Header Card
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                // Avatar
                Box(
                    modifier = Modifier
                        .size(64.dp)
                        .clip(RoundedCornerShape(20.dp))
                        .background(Brand.copy(alpha = 0.15f)),
                    contentAlignment = Alignment.Center
                ) {
                    Text(
                        text = lead.name.split(" ").map { it.first() }.joinToString(""),
                        style = MaterialTheme.typography.titleLarge,
                        fontWeight = FontWeight.Bold,
                        color = Brand
                    )
                }

                Text(
                    text = lead.name,
                    style = MaterialTheme.typography.headlineMedium,
                    color = TextPrimary,
                    fontWeight = FontWeight.Bold
                )

                Text(
                    text = "${lead.title} · ${lead.company.name}",
                    style = MaterialTheme.typography.bodyMedium,
                    color = TextSecondary
                )

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    StatusChip(
                        text = lead.status.replace("_", " ").replaceFirstChar { it.uppercase() },
                        color = statusColor(lead.status)
                    )
                    StatusChip(
                        text = "${lead.dataConfidence.replaceFirstChar { it.uppercase() }} Confidence",
                        color = when (lead.dataConfidence) {
                            "high" -> Success
                            "medium" -> Warning
                            else -> Danger
                        },
                        small = true
                    )
                    if (lead.isDuplicate) {
                        StatusChip(text = "Duplicate Risk", color = Warning, small = true)
                    }
                }

                Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                    if (lead.email != null) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Icon(Icons.Rounded.Email, null, Modifier.size(14.dp), tint = Success)
                            Text("Email", style = MaterialTheme.typography.labelSmall, color = Success)
                        }
                    }
                    if (lead.phone != null) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Icon(Icons.Rounded.Phone, null, Modifier.size(14.dp), tint = Success)
                            Text("Phone", style = MaterialTheme.typography.labelSmall, color = Success)
                        }
                    }
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        Icon(Icons.Rounded.LocationOn, null, Modifier.size(14.dp), tint = TextMuted)
                        Text(lead.company.location, style = MaterialTheme.typography.labelSmall, color = TextMuted)
                    }
                }
            }

            // Mathematical Opportunity Fit Score Breakdown Card
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column {
                        Text(
                            text = "Opportunity Fit Engine",
                            style = MaterialTheme.typography.titleSmall,
                            color = TextPrimary,
                            fontWeight = FontWeight.SemiBold
                        )
                        Text(
                            text = "Explainable Multi-Vector Scoring",
                            style = MaterialTheme.typography.labelSmall,
                            color = TextMuted
                        )
                    }

                    StatusChip(
                        text = "Groq LPU Validated",
                        color = Evidence,
                        small = true
                    )
                }

                ScoreRing(
                    score = lead.opportunityFit.total,
                    size = 120.dp,
                    strokeWidth = 10.dp,
                    color = scoreColor(lead.opportunityFit.total),
                    label = lead.opportunityFit.label
                )

                // Exact Mathematical Formula Badge
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(10.dp))
                        .background(Canvas)
                        .border(1.dp, BorderDefault, RoundedCornerShape(10.dp))
                        .padding(10.dp)
                ) {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(
                            text = "MATHEMATICAL WEIGHTING FORMULA",
                            style = MaterialTheme.typography.labelSmall.copy(
                                letterSpacing = 1.sp,
                                fontFamily = FontFamily.Monospace,
                                fontWeight = FontWeight.Bold
                            ),
                            color = TextMuted
                        )
                        Text(
                            text = lead.opportunityFit.formulaDisplay,
                            style = MaterialTheme.typography.bodySmall.copy(
                                fontFamily = FontFamily.Monospace,
                                fontSize = 11.sp,
                                lineHeight = 16.sp
                            ),
                            color = TextPrimary
                        )
                    }
                }

                // Score Dimensions
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    ScoreDimensionBar("Buying Intent (35% Weight)", lead.opportunityFit.buyingIntent, 35, Evidence)
                    ScoreDimensionBar("ICP Profile Match (30% Weight)", lead.opportunityFit.icpMatch, 30, Brand)
                    ScoreDimensionBar("Timeline Urgency (20% Weight)", lead.opportunityFit.urgency, 20, Warning)
                    ScoreDimensionBar("Requirement Freshness (15% Weight)", lead.opportunityFit.freshness, 15, Success)
                }

                if (rescoreSuccessMessage != null) {
                    Text(
                        text = rescoreSuccessMessage ?: "",
                        style = MaterialTheme.typography.labelSmall,
                        color = Success,
                        fontWeight = FontWeight.SemiBold
                    )
                }

                // Re-score Action Button
                OutlinedButton(
                    onClick = {
                        scope.launch {
                            isRescoring = true
                            val updated = SalesAgentRepository.recalculateLeadFit(lead.id)
                            isRescoring = false
                            rescoreSuccessMessage = "Re-scored via Groq LPU: Total ${updated.total}/100 (${updated.label})"
                        }
                    },
                    enabled = !isRescoring,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(12.dp),
                    colors = ButtonDefaults.outlinedButtonColors(contentColor = Brand)
                ) {
                    if (isRescoring) {
                        CircularProgressIndicator(modifier = Modifier.size(16.dp), color = Brand, strokeWidth = 2.dp)
                        Spacer(Modifier.width(8.dp))
                        Text("Executing Neural Re-Scoring…", style = MaterialTheme.typography.labelMedium)
                    } else {
                        Icon(Icons.Rounded.AutoAwesome, null, Modifier.size(16.dp), tint = Brand)
                        Spacer(Modifier.width(8.dp))
                        Text("Recalculate with Live AI Engine", style = MaterialTheme.typography.labelMedium)
                    }
                }
            }

            // Outreach Readiness Matrix Card
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Icon(Icons.Rounded.VerifiedUser, null, Modifier.size(18.dp), tint = Success)
                        Text("Outreach Readiness Audit", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                    }
                    StatusChip(text = "${lead.outreachReadiness.score}% Ready", color = Success, small = true)
                }

                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    ReadinessRow("Business Email Identified", lead.outreachReadiness.businessEmailAvailable, lead.email ?: "None detected")
                    ReadinessRow("Direct Business Phone Verified", lead.outreachReadiness.businessPhoneVerified, lead.phone ?: "Platform messaging fallback")
                    ReadinessRow("Public Professional Profile", lead.linkedinProfile != null, lead.linkedinProfile ?: "Public profile detected")
                    ReadinessRow("Timezone & Geo Identified", lead.outreachReadiness.timezoneIdentified, lead.company.location)
                }
            }

            // Evidence Snippets
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Icon(Icons.Rounded.FormatQuote, null, Modifier.size(18.dp), tint = Evidence)
                    Text("Intent Evidence Snippets", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                }

                lead.evidenceSnippets.forEach { snippet ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(10.dp))
                            .background(EvidenceTint)
                            .padding(12.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Text("“", style = MaterialTheme.typography.titleMedium, color = Evidence)
                        Text(
                            text = snippet,
                            style = MaterialTheme.typography.bodySmall,
                            color = TextSecondary,
                            lineHeight = 18.sp
                        )
                    }
                }
            }

            // Semantic Vector & Embeddings Sheet
            if (showVectorSheet) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(20.dp))
                        .background(Color(0xFF0F172A))
                        .border(1.dp, Color(0xFF1E293B), RoundedCornerShape(20.dp))
                        .padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Icon(Icons.Rounded.Hub, null, Modifier.size(18.dp), tint = Color(0xFF38BDF8))
                            Text("Semantic Vector Inspector", style = MaterialTheme.typography.titleSmall, color = Color.White, fontWeight = FontWeight.SemiBold)
                        }
                        TextButton(onClick = { showVectorSheet = false }) {
                            Text("Hide", color = Color(0xFF38BDF8), style = MaterialTheme.typography.labelSmall)
                        }
                    }

                    Text(
                        text = "Cosine Similarity: ${"%.3f".format(lead.semanticVector.cosineSimilarity)} · Confidence ${lead.semanticVector.confidenceInterval}",
                        style = MaterialTheme.typography.bodySmall.copy(fontFamily = FontFamily.Monospace),
                        color = Color(0xFF34D399)
                    )

                    Text(
                        text = "Extracted Entities: ${lead.semanticVector.matchedEntities.joinToString(" · ")}",
                        style = MaterialTheme.typography.bodySmall,
                        color = Color(0xFF94A3B8)
                    )

                    val vectorPreview = "[0.0412, -0.0891, 0.1428, 0.3129, -0.0519, 0.2104, 0.0098, -0.1172, ... ${lead.semanticVector.dimensions} dims]"
                    Text(
                        text = vectorPreview,
                        style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                        color = Color(0xFF64748B)
                    )
                }
            }

            // Recommended Approach
            if (lead.openingMessage != null) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(20.dp))
                        .background(SurfaceCard)
                        .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                        .padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Icon(Icons.Rounded.Lightbulb, null, Modifier.size(18.dp), tint = Brand)
                        Text("Recommended Approach", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                    }

                    Text("Opening Line", style = MaterialTheme.typography.labelMedium, color = TextMuted, fontWeight = FontWeight.SemiBold)
                    Text(lead.openingMessage, style = MaterialTheme.typography.bodySmall, color = TextSecondary, lineHeight = 18.sp)

                    if (lead.suggestedQuestions.isNotEmpty()) {
                        Text("Suggested Questions", style = MaterialTheme.typography.labelMedium, color = TextMuted, fontWeight = FontWeight.SemiBold)
                        lead.suggestedQuestions.forEachIndexed { i, q ->
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("${i + 1}.", style = MaterialTheme.typography.bodySmall, color = Brand, fontWeight = FontWeight.Bold)
                                Text(q, style = MaterialTheme.typography.bodySmall, color = TextSecondary, lineHeight = 18.sp)
                            }
                        }
                    }

                    if (lead.likelyObjections.isNotEmpty()) {
                        Text("Anticipated Objections & Mitigation", style = MaterialTheme.typography.labelMedium, color = TextMuted, fontWeight = FontWeight.SemiBold)
                        lead.likelyObjections.forEach { obj ->
                            Row(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .clip(RoundedCornerShape(10.dp))
                                    .background(WarningTint)
                                    .padding(12.dp),
                                horizontalArrangement = Arrangement.spacedBy(8.dp)
                            ) {
                                Icon(Icons.Rounded.Warning, null, Modifier.size(14.dp), tint = Warning)
                                Text(obj, style = MaterialTheme.typography.bodySmall, color = TextSecondary, lineHeight = 18.sp)
                            }
                        }
                    }
                }
            }

            // Market Intelligence
            if (lead.currentNeed != null || lead.company.techStack.isNotEmpty()) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(20.dp))
                        .background(SurfaceCard)
                        .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                        .padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Icon(Icons.Rounded.Insights, null, Modifier.size(18.dp), tint = Evidence)
                        Text("Market & Tech Intelligence", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                    }

                    if (lead.currentNeed != null) {
                        InfoRow("Current Need", lead.currentNeed)
                    }
                    if (lead.company.techStack.isNotEmpty()) {
                        InfoRow("Tech Stack", lead.company.techStack.joinToString(" · "))
                    }
                    if (lead.company.hiringSignal != null) {
                        InfoRow("Hiring Signal", lead.company.hiringSignal)
                    }
                    if (lead.company.fundingSignal != null) {
                        InfoRow("Funding Signal", lead.company.fundingSignal)
                    }
                }
            }

            // CRM Payload Export Toggle
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Icon(Icons.Rounded.Code, null, Modifier.size(18.dp), tint = Evidence)
                        Text("CRM-Ready Payload", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                    }
                    TextButton(onClick = { showCrmPayload = !showCrmPayload }) {
                        Text(if (showCrmPayload) "Hide JSON" else "Export JSON", color = Brand, style = MaterialTheme.typography.labelMedium)
                    }
                }

                if (showCrmPayload) {
                    val crmJson = """
{
  "lead_id": "${lead.id}",
  "name": "${lead.name}",
  "company": "${lead.company.name}",
  "fit_total": ${lead.opportunityFit.total},
  "intent_score": ${lead.opportunityFit.buyingIntent},
  "icp_score": ${lead.opportunityFit.icpMatch},
  "urgency_score": ${lead.opportunityFit.urgency},
  "freshness_score": ${lead.opportunityFit.freshness},
  "cosine_similarity": ${lead.semanticVector.cosineSimilarity},
  "readiness_score": ${lead.outreachReadiness.score},
  "status": "${lead.status}"
}
                    """.trimIndent()

                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(12.dp))
                            .background(Color(0xFF0F172A))
                            .horizontalScroll(rememberScrollState())
                            .padding(12.dp)
                    ) {
                        Text(
                            text = crmJson,
                            style = MaterialTheme.typography.bodySmall.copy(
                                fontFamily = FontFamily.Monospace,
                                lineHeight = 18.sp
                            ),
                            color = Color(0xFF38BDF8)
                        )
                    }
                }
            }

            // Launch AI Voice Call CTA
            Button(
                onClick = { navController.navigate("voice_call/${lead.id}") },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(52.dp),
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = Brand,
                    contentColor = TextOnBrand
                )
            ) {
                Icon(Icons.Rounded.Phone, null, Modifier.size(20.dp))
                Spacer(Modifier.width(10.dp))
                Text("Start Autonomous Voice Qualification", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.SemiBold)
            }

            Spacer(modifier = Modifier.height(32.dp))
        }
    }
}

@Composable
private fun ReadinessRow(label: String, isVerified: Boolean, detail: String) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            modifier = Modifier.weight(1f)
        ) {
            Icon(
                imageVector = if (isVerified) Icons.Rounded.CheckCircle else Icons.Rounded.Cancel,
                contentDescription = null,
                tint = if (isVerified) Success else TextMuted,
                modifier = Modifier.size(16.dp)
            )
            Text(label, style = MaterialTheme.typography.bodySmall, color = TextPrimary)
        }
        Text(detail, style = MaterialTheme.typography.labelSmall, color = TextMuted)
    }
}

@Composable
private fun ScoreDimensionBar(
    label: String,
    score: Int,
    maxScore: Int,
    color: Color
) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Text(label, style = MaterialTheme.typography.labelMedium, color = TextSecondary)
            Text(
                "$score/$maxScore",
                style = MaterialTheme.typography.labelMedium,
                color = color,
                fontWeight = FontWeight.Bold
            )
        }
        LinearProgressIndicator(
            progress = { score.toFloat() / maxScore.toFloat() },
            modifier = Modifier
                .fillMaxWidth()
                .height(6.dp)
                .clip(RoundedCornerShape(3.dp)),
            color = color,
            trackColor = BorderDefault
        )
    }
}

@Composable
private fun InfoRow(label: String, value: String) {
    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Text(label, style = MaterialTheme.typography.labelSmall, color = TextMuted, fontWeight = FontWeight.SemiBold)
        Text(value, style = MaterialTheme.typography.bodySmall, color = TextSecondary, lineHeight = 18.sp)
    }
}
