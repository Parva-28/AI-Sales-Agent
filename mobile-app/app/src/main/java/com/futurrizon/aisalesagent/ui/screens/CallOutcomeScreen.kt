package com.futurrizon.aisalesagent.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController
import com.futurrizon.aisalesagent.data.MockData
import com.futurrizon.aisalesagent.data.SalesAgentRepository
import com.futurrizon.aisalesagent.ui.components.StatusChip
import com.futurrizon.aisalesagent.ui.theme.*

@Composable
fun CallOutcomeScreen(navController: NavController) {
    val call = SalesAgentRepository.activeCallRecord
    var showCrmPayload by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Canvas)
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
            Text("Call Outcome", style = MaterialTheme.typography.titleMedium, color = TextPrimary)
            Spacer(Modifier.weight(1f))
            Spacer(Modifier.size(48.dp))
        }

        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Outcome Header
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(
                        Brush.linearGradient(
                            colors = listOf(Success.copy(alpha = 0.1f), SurfaceCard)
                        )
                    )
                    .border(1.dp, Success.copy(alpha = 0.25f), RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column {
                        Text(call.prospectName, style = MaterialTheme.typography.titleMedium, color = TextPrimary, fontWeight = FontWeight.Bold)
                        Text(call.companyName, style = MaterialTheme.typography.bodySmall, color = TextSecondary)
                    }
                    StatusChip(text = call.sentiment, color = Success)
                }

                HorizontalDivider(color = BorderDefault)

                Row(horizontalArrangement = Arrangement.spacedBy(24.dp)) {
                    Column {
                        Text("Duration", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                        val m = call.durationSeconds / 60
                        val s = call.durationSeconds % 60
                        Text("${m}m ${s}s", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.Bold)
                    }
                    Column {
                        Text("Agent", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                        Text(call.agentName, style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.Bold)
                    }
                    Column {
                        Text("Language", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                        Text(call.language.uppercase(), style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.Bold)
                    }
                }

                // Qualification Result Banner (Qualified / Not Qualified)
                val isQualified = call.outcome.contains("Qualified", ignoreCase = true)
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(12.dp))
                        .background(if (isQualified) SuccessTint else Danger.copy(alpha = 0.1f))
                        .border(1.dp, if (isQualified) Success.copy(alpha = 0.4f) else Danger.copy(alpha = 0.4f), RoundedCornerShape(12.dp))
                        .padding(14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Icon(
                        imageVector = if (isQualified) Icons.Rounded.CheckCircle else Icons.Rounded.Cancel,
                        contentDescription = null,
                        modifier = Modifier.size(24.dp),
                        tint = if (isQualified) Success else Danger
                    )
                    Column {
                        Text(
                            text = if (isQualified) "CALL RESULT: QUALIFIED" else "CALL RESULT: NOT QUALIFIED",
                            style = MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold, letterSpacing = 1.2.sp),
                            color = if (isQualified) Success else Danger
                        )
                        Text(
                            text = call.outcome,
                            style = MaterialTheme.typography.titleSmall,
                            color = TextPrimary,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
            }

            // General Conversation Summary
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
                    Icon(Icons.Rounded.AutoAwesome, null, Modifier.size(18.dp), tint = Brand)
                    Text("General Conversation Summary", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.Bold)
                }

                Text(
                    text = call.summary,
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary,
                    lineHeight = 20.sp
                )
            }

            // Next Best Action
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, Brand.copy(alpha = 0.25f), RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Icon(Icons.Rounded.RocketLaunch, null, Modifier.size(18.dp), tint = Brand)
                    Text("Next Best Action", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                }

                Text(
                    text = call.nextBestAction,
                    style = MaterialTheme.typography.bodyMedium,
                    color = Brand,
                    fontWeight = FontWeight.SemiBold,
                    lineHeight = 22.sp
                )

                Text(
                    text = call.nextBestActionReasoning,
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary,
                    lineHeight = 18.sp
                )
            }

            // Qualification (BANT)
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
                    Icon(Icons.Rounded.Checklist, null, Modifier.size(18.dp), tint = Evidence)
                    Text("BANT Qualification", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                }

                QualRow("Need", call.qualification.need, Icons.Rounded.Assignment)
                QualRow("Timeline", call.qualification.timeline, Icons.Rounded.Schedule)
                QualRow("Budget", call.qualification.budget, Icons.Rounded.AttachMoney)
                QualRow("Decision", call.qualification.decisionProcess, Icons.Rounded.Groups)
            }

            // Transcript
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Icon(Icons.Rounded.Description, null, Modifier.size(18.dp), tint = TextSecondary)
                    Text("Call Transcript", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                    Spacer(Modifier.weight(1f))
                    Text("${call.transcript.size} turns", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                }

                call.transcript.forEach { entry ->
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Text(
                            text = entry.timestamp,
                            style = MaterialTheme.typography.labelSmall,
                            color = TextMuted,
                            modifier = Modifier.width(40.dp)
                        )
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = when (entry.speaker) {
                                    "agent" -> "Aria (AI)"
                                    "prospect" -> call.prospectName
                                    else -> "System"
                                },
                                style = MaterialTheme.typography.labelSmall,
                                color = when (entry.speaker) {
                                    "agent" -> Brand
                                    "prospect" -> Evidence
                                    else -> TextMuted
                                },
                                fontWeight = FontWeight.SemiBold
                            )
                            Text(
                                text = entry.text,
                                style = MaterialTheme.typography.bodySmall,
                                color = TextSecondary,
                                lineHeight = 18.sp
                            )
                        }
                    }
                    if (entry != call.transcript.last()) {
                        HorizontalDivider(color = BorderSubtle)
                    }
                }
            }

            // CRM Payload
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
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Icon(Icons.Rounded.Code, null, Modifier.size(18.dp), tint = Evidence)
                        Text("CRM-Ready Payload", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                    }
                    TextButton(onClick = { showCrmPayload = !showCrmPayload }) {
                        Text(if (showCrmPayload) "Hide" else "Show", color = Brand, style = MaterialTheme.typography.labelMedium)
                    }
                }

                if (showCrmPayload) {
                    val crmJson = """
{
  "lead_id": "${call.leadId}",
  "prospect_name": "${call.prospectName}",
  "company": "${call.companyName}",
  "outcome": "${call.outcome}",
  "sentiment": "${call.sentiment}",
  "qualification": {
    "need": "${call.qualification.need}",
    "timeline": "${call.qualification.timeline}",
    "budget": "${call.qualification.budget}",
    "decision": "${call.qualification.decisionProcess}"
  },
  "next_action": "${call.nextBestAction}",
  "duration_seconds": ${call.durationSeconds},
  "agent": "${call.agentName}",
  "created_at": "${call.createdAt}"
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
                                fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace,
                                lineHeight = 18.sp
                            ),
                            color = Color(0xFF38BDF8)
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(32.dp))
        }
    }
}

@Composable
private fun QualRow(
    label: String,
    value: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(Canvas)
            .border(1.dp, BorderDefault, RoundedCornerShape(12.dp))
            .padding(12.dp),
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        verticalAlignment = Alignment.Top
    ) {
        Icon(icon, null, Modifier.size(16.dp), tint = Evidence)
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(label, style = MaterialTheme.typography.labelSmall, color = TextMuted, fontWeight = FontWeight.SemiBold)
            Text(value, style = MaterialTheme.typography.bodySmall, color = TextSecondary, lineHeight = 18.sp)
        }
    }
}
