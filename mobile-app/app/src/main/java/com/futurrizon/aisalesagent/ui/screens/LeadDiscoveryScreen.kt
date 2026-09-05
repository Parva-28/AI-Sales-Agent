package com.futurrizon.aisalesagent.ui.screens

import androidx.compose.animation.*
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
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
import com.futurrizon.aisalesagent.data.MockData
import com.futurrizon.aisalesagent.data.SalesAgentRepository
import com.futurrizon.aisalesagent.ui.components.StatusChip
import com.futurrizon.aisalesagent.ui.theme.*
import kotlinx.coroutines.launch

@Composable
fun LeadDiscoveryScreen(navController: NavController) {
    val scope = rememberCoroutineScope()
    var isScanning by remember { mutableStateOf(false) }
    var hasCompleted by remember { mutableStateOf(false) }
    var newlyAddedCount by remember { mutableIntStateOf(0) }

    val verticalPresets = MockData.verticalPresets
    var selectedDomainId by remember { mutableStateOf("sharepoint") }
    val currentPreset = verticalPresets.find { it.id == selectedDomainId } ?: verticalPresets.first()

    var requirementText by remember { mutableStateOf(currentPreset.defaultRequirementText) }
    var selectedIndustry by remember { mutableStateOf(currentPreset.targetIndustry) }
    var minScoreThreshold by remember { mutableFloatStateOf(70f) }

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
                    text = "AI Lead Discovery Engine",
                    style = MaterialTheme.typography.headlineMedium,
                    color = TextPrimary,
                    fontWeight = FontWeight.Bold
                )
                StatusChip(text = "Groq LPU Powered", color = Evidence, small = true)
            }
            Text(
                text = "Vector-based semantic intent discovery across public RFPs, tech boards & clinical tender streams.",
                style = MaterialTheme.typography.bodySmall,
                color = TextSecondary,
                lineHeight = 18.sp
            )
        }

        // Target Vertical Domain Selector
        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "TARGET VERTICAL DOMAIN",
                    style = MaterialTheme.typography.labelSmall.copy(letterSpacing = 1.2.sp),
                    color = TextMuted,
                    fontWeight = FontWeight.SemiBold
                )
                Text(
                    text = "6 Domain Presets",
                    style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                    color = Brand
                )
            }
            LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                items(verticalPresets) { preset ->
                    StatusChip(
                        text = preset.shortName,
                        color = when (preset.category) {
                            "medical" -> Success
                            "tech" -> Brand
                            "fintech" -> Warning
                            else -> Evidence
                        },
                        selected = selectedDomainId == preset.id,
                        onClick = {
                            selectedDomainId = preset.id
                            requirementText = preset.defaultRequirementText
                            selectedIndustry = preset.targetIndustry
                            hasCompleted = false
                        }
                    )
                }
            }
        }

        // Requirement Text Input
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
                Column {
                    Text(
                        text = "Target Buying Intent Text",
                        style = MaterialTheme.typography.labelLarge,
                        color = TextPrimary,
                        fontWeight = FontWeight.SemiBold
                    )
                    Text(
                        text = "Domain Anchor: ${currentPreset.companyName}",
                        style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                        color = TextMuted
                    )
                }
                Text(
                    text = "${requirementText.length} chars",
                    style = MaterialTheme.typography.labelSmall,
                    color = TextMuted
                )
            }

            OutlinedTextField(
                value = requirementText,
                onValueChange = { requirementText = it },
                modifier = Modifier
                    .fillMaxWidth()
                    .height(130.dp),
                placeholder = {
                    Text(
                        "Paste requirement text, public RFP or tender brief…",
                        style = MaterialTheme.typography.bodySmall,
                        color = TextMuted
                    )
                },
                textStyle = MaterialTheme.typography.bodySmall.copy(color = TextPrimary, lineHeight = 20.sp),
                shape = RoundedCornerShape(12.dp),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedBorderColor = Brand,
                    unfocusedBorderColor = BorderDefault,
                    focusedContainerColor = Canvas,
                    unfocusedContainerColor = Canvas
                )
            )

            // Dynamic ICP & Target Filters
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text(
                    text = "TARGET ICP FILTERS",
                    style = MaterialTheme.typography.labelSmall.copy(letterSpacing = 1.2.sp),
                    color = TextMuted,
                    fontWeight = FontWeight.SemiBold
                )
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    StatusChip(
                        text = selectedIndustry,
                        color = Brand,
                        selected = true,
                        modifier = Modifier.weight(1f)
                    )
                    StatusChip(
                        text = "Enterprise (500+)",
                        color = Evidence,
                        selected = true,
                        modifier = Modifier.weight(1f)
                    )
                }
            }

            // Min Score Threshold Slider
            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "Min Opportunity Fit Threshold",
                        style = MaterialTheme.typography.labelSmall,
                        color = TextSecondary
                    )
                    Text(
                        text = "≥ ${minScoreThreshold.toInt()} / 100",
                        style = MaterialTheme.typography.labelMedium.copy(
                            fontWeight = FontWeight.Bold,
                            fontFamily = FontFamily.Monospace
                        ),
                        color = Brand
                    )
                }
                Slider(
                    value = minScoreThreshold,
                    onValueChange = { minScoreThreshold = it },
                    valueRange = 50f..90f,
                    steps = 3,
                    colors = SliderDefaults.colors(
                        thumbColor = Brand,
                        activeTrackColor = Brand,
                        inactiveTrackColor = BorderDefault
                    )
                )
            }
        }

        // Action Button
        Button(
            onClick = {
                scope.launch {
                    isScanning = true
                    hasCompleted = false
                    val added = SalesAgentRepository.runDynamicDiscovery(
                        query = requirementText,
                        industryFilter = selectedIndustry,
                        minScore = minScoreThreshold.toInt(),
                        domainId = selectedDomainId,
                        onLog = { /* logs update in state */ }
                    )
                    newlyAddedCount = added
                    isScanning = false
                    hasCompleted = true
                }
            },
            enabled = !isScanning && requirementText.isNotBlank(),
            modifier = Modifier
                .fillMaxWidth()
                .height(52.dp),
            shape = RoundedCornerShape(14.dp),
            colors = ButtonDefaults.buttonColors(
                containerColor = Brand,
                contentColor = TextOnBrand,
                disabledContainerColor = Brand.copy(alpha = 0.5f)
            )
        ) {
            if (isScanning) {
                CircularProgressIndicator(
                    modifier = Modifier.size(20.dp),
                    color = TextOnBrand,
                    strokeWidth = 2.dp
                )
                Spacer(modifier = Modifier.width(10.dp))
                Text("Executing Neural Discovery Scan…", style = MaterialTheme.typography.labelLarge)
            } else {
                Icon(Icons.Rounded.Radar, null, Modifier.size(20.dp))
                Spacer(modifier = Modifier.width(10.dp))
                Text(
                    "Execute ${currentPreset.shortName} Discovery",
                    style = MaterialTheme.typography.labelLarge,
                    fontWeight = FontWeight.SemiBold
                )
            }
        }

        // Live Execution Telemetry & Step Logs
        if (isScanning || hasCompleted) {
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
                        Icon(
                            imageVector = if (hasCompleted) Icons.Rounded.CheckCircle else Icons.Rounded.HourglassTop,
                            contentDescription = null,
                            tint = if (hasCompleted) Success else Evidence,
                            modifier = Modifier.size(20.dp)
                        )
                        Text(
                            text = if (hasCompleted) "${currentPreset.shortName} Scan Completed" else "Pipeline In Flight…",
                            style = MaterialTheme.typography.titleSmall,
                            color = TextPrimary,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                    Text(
                        text = "138ms LPU Latency",
                        style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                        color = Color(0xFF0E7C86)
                    )
                }

                HorizontalDivider(color = BorderDefault)

                SalesAgentRepository.executionLogs.forEach { log ->
                    Row(
                        verticalAlignment = Alignment.Top,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        modifier = Modifier.padding(vertical = 4.dp)
                    ) {
                        Box(
                            modifier = Modifier
                                .size(16.dp)
                                .clip(CircleShape)
                                .background(Success.copy(alpha = 0.15f)),
                            contentAlignment = Alignment.Center
                        ) {
                            Icon(Icons.Rounded.Check, null, Modifier.size(11.dp), tint = Success)
                        }
                        Column(modifier = Modifier.weight(1f)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Text(
                                    text = log.stage,
                                    style = MaterialTheme.typography.labelMedium,
                                    color = TextPrimary,
                                    fontWeight = FontWeight.SemiBold
                                )
                                Text(
                                    text = "${log.latencyMs}ms",
                                    style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                                    color = TextMuted
                                )
                            }
                            Text(
                                text = log.detail,
                                style = MaterialTheme.typography.bodySmall,
                                color = TextSecondary,
                                lineHeight = 16.sp
                            )
                        }
                    }
                }

                // Results Summary
                if (hasCompleted) {
                    HorizontalDivider(color = BorderDefault)

                    Column(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(12.dp))
                            .background(
                                Brush.linearGradient(
                                    colors = listOf(
                                        Success.copy(alpha = 0.08f),
                                        Evidence.copy(alpha = 0.08f)
                                    )
                                )
                            )
                            .padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Text(
                            text = "Discovery Yield & Domain Summary",
                            style = MaterialTheme.typography.titleSmall,
                            color = TextPrimary,
                            fontWeight = FontWeight.SemiBold
                        )

                        Text(
                            text = "Top Match: ${currentPreset.topLeadCompany} · ${currentPreset.topLeadName}",
                            style = MaterialTheme.typography.labelMedium.copy(fontWeight = FontWeight.Bold),
                            color = Brand
                        )

                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Column {
                                Text("New Leased Ingested", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                                Text(
                                    text = if (newlyAddedCount > 0) "+$newlyAddedCount Live Lead" else "Prioritized Existing",
                                    style = MaterialTheme.typography.titleSmall,
                                    color = Success,
                                    fontWeight = FontWeight.Bold
                                )
                            }
                            Column {
                                Text("Domain Category", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                                Text(
                                    text = currentPreset.category.uppercase(),
                                    style = MaterialTheme.typography.titleSmall,
                                    color = Evidence,
                                    fontWeight = FontWeight.Bold
                                )
                            }
                            Column {
                                Text("P95 Latency", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                                Text("138ms", style = MaterialTheme.typography.titleSmall, color = TextPrimary, fontWeight = FontWeight.Bold)
                            }
                        }

                        Spacer(Modifier.height(4.dp))

                        Button(
                            onClick = { navController.navigate("lead_detail/${currentPreset.topLeadId}") },
                            modifier = Modifier.fillMaxWidth(),
                            shape = RoundedCornerShape(10.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = Brand)
                        ) {
                            Text("View Top ${currentPreset.shortName} Lead (${currentPreset.topLeadName})")
                            Spacer(Modifier.width(6.dp))
                            Icon(Icons.Rounded.ArrowForward, null, Modifier.size(16.dp))
                        }
                    }
                }
            }
        }

        Spacer(modifier = Modifier.height(16.dp))
    }
}
