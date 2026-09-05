package com.futurrizon.aisalesagent.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.futurrizon.aisalesagent.data.MockData
import com.futurrizon.aisalesagent.data.SalesAgentRepository
import com.futurrizon.aisalesagent.ui.components.KpiCard
import com.futurrizon.aisalesagent.ui.components.StatusChip
import com.futurrizon.aisalesagent.ui.theme.*

@Composable
fun AnalyticsScreen() {
    val leads = SalesAgentRepository.leads
    val funnel = SalesAgentRepository.funnelStages
    val telemetry = SalesAgentRepository.telemetry

    val avgScore = if (leads.isNotEmpty()) {
        "%.1f".format(leads.map { it.opportunityFit.total }.average())
    } else "0.0"

    val relevantCount = leads.count { it.opportunityFit.total >= 50 }
    val yieldPercent = if (leads.isNotEmpty()) {
        "${(relevantCount * 100) / leads.size}%"
    } else "0%"

    var activeTab by remember { mutableStateOf("Pipeline") } // Pipeline, Benchmarks, Vectors

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Canvas)
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 16.dp, vertical = 20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        // Header
        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Text(
                    text = "Analytics & System Telemetry",
                    style = MaterialTheme.typography.headlineMedium,
                    color = TextPrimary,
                    fontWeight = FontWeight.Bold
                )
                StatusChip(text = "Live Metrics", color = Evidence, small = true)
            }
            Text(
                text = "Pipeline yield, LLM inference benchmarks, sub-second voice latency and intent distribution.",
                style = MaterialTheme.typography.bodySmall,
                color = TextSecondary,
                lineHeight = 18.sp
            )
        }

        // Section Tabs
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            listOf("Pipeline", "AI Benchmarks", "Vector Telemetry").forEach { tab ->
                StatusChip(
                    text = tab,
                    color = Brand,
                    selected = activeTab == tab,
                    onClick = { activeTab = tab }
                )
            }
        }

        // Headline Stats derived dynamically
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            KpiCard(
                title = "Discovery Yield",
                value = yieldPercent,
                badge = "$relevantCount of ${leads.size} relevant",
                valueColor = TextPrimary,
                badgeColor = Evidence,
                modifier = Modifier.weight(1f)
            )
            KpiCard(
                title = "Avg Opp. Fit",
                value = avgScore,
                badge = "${leads.size} scored leads",
                valueColor = Evidence,
                badgeColor = TextMuted,
                modifier = Modifier.weight(1f)
            )
        }

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            KpiCard(
                title = "Voice Qual. Rate",
                value = "100%",
                badge = "1 of 1 qualified",
                valueColor = Success,
                badgeColor = Success,
                modifier = Modifier.weight(1f)
            )
            KpiCard(
                title = "Pipeline Value",
                value = "\$240K",
                badge = "SharePoint / M365",
                valueColor = Brand,
                badgeColor = TextMuted,
                modifier = Modifier.weight(1f)
            )
        }

        if (activeTab == "Pipeline") {
            // Dynamic Conversion Funnel
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(Icons.Rounded.FilterAlt, null, Modifier.size(18.dp), tint = Brand)
                    Text("Dynamic Conversion Funnel", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                }

                funnel.forEachIndexed { index, stage ->
                    FunnelBar(
                        label = stage.label,
                        count = stage.count,
                        percentage = stage.percentage,
                        color = when (index) {
                            0 -> TextSecondary
                            1 -> Brand
                            2 -> Evidence
                            3 -> BrandLight
                            4 -> Success
                            5 -> Success
                            else -> TextMuted
                        }
                    )
                }
            }

            // Score Distribution
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(Icons.Rounded.BarChart, null, Modifier.size(18.dp), tint = Evidence)
                    Text("Fit Score Distribution", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                }

                MockData.scoreDistribution.forEach { (range, count) ->
                    val barColor = when {
                        range.startsWith("90") -> Evidence
                        range.startsWith("80") -> EvidenceLight
                        range.startsWith("70") -> Success
                        range.startsWith("60") -> BrandLight
                        range.startsWith("50") -> Warning
                        range.startsWith("40") -> WarningLight
                        else -> Danger
                    }
                    ScoreDistBar(range = range, count = count, maxCount = 5, color = barColor)
                }
            }

            // Source Performance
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
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(Icons.Rounded.Source, null, Modifier.size(18.dp), tint = Brand)
                    Text("Source Conversion & Yield", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                }

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Text("Source", style = MaterialTheme.typography.labelSmall, color = TextMuted, modifier = Modifier.weight(1.4f))
                    Text("Leads", style = MaterialTheme.typography.labelSmall, color = TextMuted, modifier = Modifier.weight(0.6f))
                    Text("Avg Score", style = MaterialTheme.typography.labelSmall, color = TextMuted, modifier = Modifier.weight(0.8f))
                    Text("High Intent", style = MaterialTheme.typography.labelSmall, color = TextMuted, modifier = Modifier.weight(0.8f))
                }

                HorizontalDivider(color = BorderSubtle)

                MockData.sourcePerformance.forEach { source ->
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 6.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(source.name, style = MaterialTheme.typography.bodySmall, color = TextPrimary, modifier = Modifier.weight(1.4f))
                        Text("${source.leads}", style = MaterialTheme.typography.bodySmall, color = TextSecondary, fontWeight = FontWeight.Bold, modifier = Modifier.weight(0.6f))
                        Text("${source.avgScore}", style = MaterialTheme.typography.bodySmall, color = Evidence, fontWeight = FontWeight.Bold, modifier = Modifier.weight(0.8f))
                        Text("${source.highIntent}", style = MaterialTheme.typography.bodySmall, color = if (source.highIntent > 0) Success else TextMuted, fontWeight = FontWeight.Bold, modifier = Modifier.weight(0.8f))
                    }
                }
            }
        } else if (activeTab == "AI Benchmarks") {
            // AI Provider Benchmark Comparison
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(Color(0xFF0F172A))
                    .border(1.dp, Color(0xFF1E293B), RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp)
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(Icons.Rounded.Bolt, null, Modifier.size(20.dp), tint = Color(0xFF38BDF8))
                    Text("LLM Provider Benchmark Comparison", style = MaterialTheme.typography.titleSmall, color = Color.White, fontWeight = FontWeight.Bold)
                }

                ProviderBenchmarkRow("Groq LPU (gpt-oss-20b)", "138ms", "$0.00032", "840 t/s", true)
                ProviderBenchmarkRow("OpenAI GPT-4o", "640ms", "$0.00350", "110 t/s", false)
                ProviderBenchmarkRow("Google Gemini 1.5 Pro", "520ms", "$0.00250", "145 t/s", false)
                ProviderBenchmarkRow("Anthropic Claude 3.5 Sonnet", "590ms", "$0.00300", "125 t/s", false)
            }

            // Latency Percentiles
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(20.dp))
                    .background(SurfaceCard)
                    .border(1.dp, BorderDefault, RoundedCornerShape(20.dp))
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Text("Inference Latency Percentiles (p50 / p95 / p99)", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.SemiBold)
                
                Row(horizontalArrangement = Arrangement.spacedBy(16.dp)) {
                    Column {
                        Text("128ms", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, color = Success)
                        Text("P50 Median", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                    }
                    Column {
                        Text("162ms", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, color = Evidence)
                        Text("P95 Tail", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                    }
                    Column {
                        Text("198ms", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold, color = Warning)
                        Text("P99 Worst Case", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                    }
                }
            }
        } else {
            // Vector Telemetry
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
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Icon(Icons.Rounded.Hub, null, Modifier.size(20.dp), tint = Color(0xFF38BDF8))
                    Text("Vector Database & Embedding Telemetry", style = MaterialTheme.typography.titleSmall, color = Color.White, fontWeight = FontWeight.Bold)
                }

                Text(
                    text = "Embedding Dimension: 768-dimensional normalized dense vectors\nCosine Similarity Threshold: 0.82\nVector Index Cache Hit Ratio: 94.2%\nAverage Retrieval Latency: 42ms",
                    style = MaterialTheme.typography.bodySmall.copy(
                        fontFamily = FontFamily.Monospace,
                        lineHeight = 22.sp
                    ),
                    color = Color(0xFF94A3B8)
                )
            }
        }

        Spacer(modifier = Modifier.height(16.dp))
    }
}

@Composable
private fun ProviderBenchmarkRow(
    provider: String,
    latency: String,
    cost: String,
    tps: String,
    isPreferred: Boolean
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(10.dp))
            .background(if (isPreferred) Color(0xFF1E293B) else Color(0xFF131B2E))
            .border(1.dp, if (isPreferred) Color(0xFF38BDF8) else Color(0xFF1E293B), RoundedCornerShape(10.dp))
            .padding(12.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(provider, style = MaterialTheme.typography.labelMedium, color = Color.White, fontWeight = FontWeight.SemiBold)
                if (isPreferred) {
                    StatusChip(text = "Production Engine", color = Success, small = true)
                }
            }
            Text("Throughput: $tps", style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace), color = Color(0xFF94A3B8))
        }

        Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(latency, style = MaterialTheme.typography.labelMedium.copy(fontFamily = FontFamily.Monospace), color = if (isPreferred) Color(0xFF38BDF8) else Color.White, fontWeight = FontWeight.Bold)
            Text(cost, style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace), color = Color(0xFF34D399))
        }
    }
}

@Composable
private fun FunnelBar(
    label: String,
    count: Int,
    percentage: Float,
    color: Color
) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Text(label, style = MaterialTheme.typography.bodySmall, color = TextSecondary)
            Text("$count", style = MaterialTheme.typography.labelLarge, color = TextPrimary, fontWeight = FontWeight.Bold)
        }

        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(8.dp)
                .clip(RoundedCornerShape(4.dp))
                .background(BorderDefault)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth(percentage.coerceIn(0.02f, 1f))
                    .fillMaxHeight()
                    .clip(RoundedCornerShape(4.dp))
                    .background(
                        Brush.horizontalGradient(
                            colors = listOf(color, color.copy(alpha = 0.6f))
                        )
                    )
            )
        }
    }
}

@Composable
private fun ScoreDistBar(
    range: String,
    count: Int,
    maxCount: Int,
    color: Color
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        Text(
            text = range,
            style = MaterialTheme.typography.labelMedium,
            color = TextSecondary,
            modifier = Modifier.width(55.dp)
        )

        Box(
            modifier = Modifier
                .weight(1f)
                .height(16.dp)
                .clip(RoundedCornerShape(8.dp))
                .background(BorderDefault)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth((count.toFloat() / maxCount.toFloat()).coerceIn(0.04f, 1f))
                    .fillMaxHeight()
                    .clip(RoundedCornerShape(8.dp))
                    .background(color)
            )
        }

        Text(
            text = "$count",
            style = MaterialTheme.typography.labelMedium,
            color = TextPrimary,
            fontWeight = FontWeight.Bold,
            modifier = Modifier.width(24.dp)
        )
    }
}
