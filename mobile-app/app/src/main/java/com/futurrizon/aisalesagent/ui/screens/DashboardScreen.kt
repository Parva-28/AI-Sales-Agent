package com.futurrizon.aisalesagent.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyRow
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
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.navigation.NavController
import com.futurrizon.aisalesagent.data.SalesAgentRepository
import com.futurrizon.aisalesagent.ui.components.KpiCard
import com.futurrizon.aisalesagent.ui.components.PerformanceHudModal
import com.futurrizon.aisalesagent.ui.components.StatusChip
import com.futurrizon.aisalesagent.ui.theme.*

@Composable
fun DashboardScreen(navController: NavController) {
    val metrics = SalesAgentRepository.metrics
    val topLead = SalesAgentRepository.leads.firstOrNull()
    var showHudModal by remember { mutableStateOf(false) }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Canvas)
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Header with Diagnostics trigger
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Column {
                Text(
                    text = "Dashboard",
                    style = MaterialTheme.typography.headlineMedium,
                    color = TextPrimary,
                    fontWeight = FontWeight.Bold
                )
                Text(
                    text = "AI Sales Agent Platform · Groq + Sarvam Engine",
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary
                )
            }
            Box(
                modifier = Modifier
                    .size(40.dp)
                    .clip(RoundedCornerShape(12.dp))
                    .background(BrandTint)
                    .clickable { showHudModal = true },
                contentAlignment = Alignment.Center
            ) {
                Icon(
                    imageVector = Icons.Rounded.Speed,
                    contentDescription = "System Diagnostics",
                    tint = Brand,
                    modifier = Modifier.size(20.dp)
                )
            }
        }

        // Golden Path Demo Journey
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(20.dp))
                .background(
                    Brush.linearGradient(
                        colors = listOf(BrandTint, EvidenceTint)
                    )
                )
                .border(1.dp, Brand.copy(alpha = 0.25f), RoundedCornerShape(20.dp))
                .padding(20.dp)
        ) {
            Column(
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(
                        imageVector = Icons.Rounded.AutoAwesome,
                        contentDescription = null,
                        tint = Brand,
                        modifier = Modifier.size(20.dp)
                    )
                    Text(
                        text = "Golden Path Demo Journey",
                        style = MaterialTheme.typography.titleSmall,
                        color = TextPrimary,
                        fontWeight = FontWeight.SemiBold
                    )
                    StatusChip(
                        text = "5-Min Ready",
                        color = Evidence,
                        small = true
                    )
                }

                Text(
                    text = "Target: SharePoint & M365 Partner. Top anchor: ${topLead?.company?.name ?: "Northstar Operations"} (${topLead?.name ?: "Elena Carter"}) — Fit Score ${topLead?.opportunityFit?.total ?: 92}/100.",
                    style = MaterialTheme.typography.bodySmall,
                    color = TextSecondary,
                    lineHeight = 18.sp
                )

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(
                        onClick = {
                            topLead?.let { navController.navigate("lead_detail/${it.id}") }
                        },
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Brand,
                            contentColor = TextOnBrand
                        ),
                        contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp)
                    ) {
                        Text("Inspect Lead Profile", style = MaterialTheme.typography.labelLarge)
                        Spacer(modifier = Modifier.width(6.dp))
                        Icon(Icons.Rounded.ArrowForward, null, Modifier.size(16.dp))
                    }

                    OutlinedButton(
                        onClick = {
                            topLead?.let { navController.navigate("voice_call/${it.id}") }
                        },
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.outlinedButtonColors(contentColor = Brand),
                        contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp)
                    ) {
                        Icon(Icons.Rounded.Phone, null, Modifier.size(16.dp), tint = Brand)
                        Spacer(modifier = Modifier.width(6.dp))
                        Text("Launch AI Call", style = MaterialTheme.typography.labelLarge)
                    }
                }
            }
        }

        // Reactive Dynamic KPI Cards
        Text(
            text = "LIVE PIPELINE METRICS (${SalesAgentRepository.leads.size} LEADS)",
            style = MaterialTheme.typography.labelSmall.copy(letterSpacing = 1.5.sp),
            color = TextMuted,
            fontWeight = FontWeight.SemiBold
        )

        LazyRow(
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            item {
                KpiCard(
                    title = "Discovered",
                    value = "${metrics.opportunitiesDiscovered}",
                    badge = "${SalesAgentRepository.leads.size} in DB",
                    modifier = Modifier.width(160.dp)
                )
            }
            item {
                KpiCard(
                    title = "High-Intent",
                    value = "${metrics.highIntentLeads}",
                    badge = "Fit ≥ 80",
                    valueColor = Evidence,
                    badgeColor = Evidence,
                    modifier = Modifier.width(160.dp)
                )
            }
            item {
                KpiCard(
                    title = "Contact Ready",
                    value = "${metrics.contactReady}",
                    badge = "Enriched",
                    valueColor = Brand,
                    badgeColor = Brand,
                    modifier = Modifier.width(160.dp)
                )
            }
            item {
                KpiCard(
                    title = "Qualified Calls",
                    value = "${metrics.qualifiedCalls}",
                    badge = "100% Qual Rate",
                    valueColor = Success,
                    badgeColor = Success,
                    modifier = Modifier.width(160.dp)
                )
            }
            item {
                KpiCard(
                    title = "Meetings Set",
                    value = "${metrics.meetingsRecommended}",
                    badge = "Thu 10 AM GMT",
                    valueColor = TextPrimary,
                    badgeColor = Success,
                    modifier = Modifier.width(160.dp)
                )
            }
        }

        // Priority Action Cards
        Column(
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = "Top Opportunities by AI Fit",
                    style = MaterialTheme.typography.titleSmall,
                    color = TextPrimary,
                    fontWeight = FontWeight.SemiBold
                )
                TextButton(onClick = { navController.navigate("leads") }) {
                    Text("View All (${SalesAgentRepository.leads.size})", color = Brand, style = MaterialTheme.typography.labelMedium)
                    Icon(Icons.Rounded.ArrowForward, null, Modifier.size(14.dp), tint = Brand)
                }
            }

            // Top 4 ranked leads from repository
            SalesAgentRepository.leads.take(4).forEach { lead ->
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(14.dp))
                        .background(SurfaceCard)
                        .border(1.dp, BorderDefault, RoundedCornerShape(14.dp))
                        .clickable { navController.navigate("lead_detail/${lead.id}") }
                        .padding(14.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp)
                ) {
                    // Score badge
                    Box(
                        modifier = Modifier
                            .size(44.dp)
                            .clip(RoundedCornerShape(12.dp))
                            .background(
                                com.futurrizon.aisalesagent.ui.components.scoreColor(lead.opportunityFit.total)
                                    .copy(alpha = 0.15f)
                            ),
                        contentAlignment = Alignment.Center
                    ) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                            Text(
                                text = "${lead.opportunityFit.total}",
                                style = MaterialTheme.typography.labelLarge,
                                fontWeight = FontWeight.Bold,
                                color = com.futurrizon.aisalesagent.ui.components.scoreColor(lead.opportunityFit.total)
                            )
                        }
                    }

                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = lead.name,
                            style = MaterialTheme.typography.titleSmall,
                            color = TextPrimary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                        Text(
                            text = "${lead.title} · ${lead.company.name}",
                            style = MaterialTheme.typography.bodySmall,
                            color = TextSecondary,
                            maxLines = 1
                        )
                        Row(
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            StatusChip(
                                text = lead.status.replace("_", " ").replaceFirstChar { it.uppercase() },
                                color = com.futurrizon.aisalesagent.ui.components.statusColor(lead.status),
                                small = true
                            )
                            if (lead.email != null) {
                                Icon(Icons.Rounded.Email, "Email", Modifier.size(12.dp), tint = Success)
                            }
                            if (lead.phone != null) {
                                Icon(Icons.Rounded.Phone, "Phone", Modifier.size(12.dp), tint = Success)
                            }
                        }
                    }

                    Icon(Icons.Rounded.ChevronRight, null, Modifier.size(18.dp), tint = TextMuted)
                }
            }
        }

        // Recent Voice Outcome Banner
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
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(Icons.Rounded.Phone, null, Modifier.size(16.dp), tint = Brand)
                    Text(
                        text = "Recent AI Voice Call Qualification",
                        style = MaterialTheme.typography.titleSmall,
                        color = TextPrimary
                    )
                }
                StatusChip(text = "Qualified (Sub-500ms)", color = Success, small = true)
            }

            HorizontalDivider(color = BorderDefault)

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = "Elena Carter (Northstar Operations)",
                    style = MaterialTheme.typography.labelLarge,
                    color = TextPrimary,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = "2m 14s · 478ms Latency",
                    style = MaterialTheme.typography.labelMedium,
                    color = TextMuted
                )
            }

            Text(
                text = "Autonomous qualification complete: confirmed active requirement for SharePoint Online setup and M365 migration. Objection handled gracefully.",
                style = MaterialTheme.typography.bodySmall,
                color = TextSecondary,
                lineHeight = 18.sp
            )

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "CRM Webhook Dispatched",
                    style = MaterialTheme.typography.labelSmall,
                    color = Success
                )
                TextButton(
                    onClick = { navController.navigate("call_outcome") },
                    contentPadding = PaddingValues(horizontal = 8.dp, vertical = 4.dp)
                ) {
                    Text(
                        text = "View Transcript & BANT →",
                        style = MaterialTheme.typography.labelMedium,
                        color = Brand
                    )
                }
            }
        }

        Spacer(modifier = Modifier.height(16.dp))
    }

    // Diagnostics Bottom Sheet
    PerformanceHudModal(
        isOpen = showHudModal,
        onDismiss = { showHudModal = false }
    )
}
