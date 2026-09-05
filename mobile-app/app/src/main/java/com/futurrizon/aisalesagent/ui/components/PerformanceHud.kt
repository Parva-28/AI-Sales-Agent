package com.futurrizon.aisalesagent.ui.components

import androidx.compose.animation.*
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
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
import com.futurrizon.aisalesagent.data.SalesAgentRepository
import com.futurrizon.aisalesagent.ui.theme.*
import kotlinx.coroutines.launch

@Composable
fun AiTelemetryStrip(
    onOpenHud: () -> Unit,
    modifier: Modifier = Modifier
) {
    val telemetry = SalesAgentRepository.telemetry
    val isConnected = SalesAgentRepository.isGatewayConnected

    Row(
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(Color(0xFF0F172A))
            .border(1.dp, Color(0xFF1E293B), RoundedCornerShape(12.dp))
            .clickable(onClick = onOpenHud)
            .padding(horizontal = 12.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(CircleShape)
                    .background(if (isConnected) Success else Evidence)
            )
            Text(
                text = "Groq LPU",
                style = MaterialTheme.typography.labelSmall.copy(
                    fontWeight = FontWeight.Bold,
                    fontFamily = FontFamily.Monospace
                ),
                color = Color(0xFF38BDF8)
            )
            Text(
                text = "${telemetry.inferenceLatencyMs}ms",
                style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                color = Color(0xFFE2E8F0)
            )
            Text(
                text = "·",
                style = MaterialTheme.typography.labelSmall,
                color = Color(0xFF64748B)
            )
            Text(
                text = "${telemetry.tokensPerSec} t/s",
                style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                color = Color(0xFF34D399)
            )
        }

        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Text(
                text = "Voice: ${telemetry.endToEndRoundtripMs}ms",
                style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                color = Color(0xFFA78BFA)
            )
            Icon(
                imageVector = Icons.Rounded.Speed,
                contentDescription = "Diagnostics",
                tint = Color(0xFF38BDF8),
                modifier = Modifier.size(14.dp)
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PerformanceHudModal(
    isOpen: Boolean,
    onDismiss: () -> Unit
) {
    if (!isOpen) return

    val telemetry = SalesAgentRepository.telemetry
    val scope = rememberCoroutineScope()
    var isTestingConnection by remember { mutableStateOf(false) }

    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = Color(0xFF0B0F19),
        contentColor = Color(0xFFF1F5F9),
        tonalElevation = 0.dp
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 20.dp, vertical = 8.dp)
                .padding(bottom = 32.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Header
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
                        imageVector = Icons.Rounded.Memory,
                        contentDescription = null,
                        tint = Color(0xFF38BDF8),
                        modifier = Modifier.size(22.dp)
                    )
                    Text(
                        text = "AI System Performance & Telemetry",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                        color = Color.White
                    )
                }
                IconButton(onClick = onDismiss) {
                    Icon(Icons.Rounded.Close, "Close", tint = Color(0xFF94A3B8))
                }
            }

            Text(
                text = "Real-time hardware, inference latency, token metrics and neural pipeline monitoring.",
                style = MaterialTheme.typography.bodySmall,
                color = Color(0xFF94A3B8),
                lineHeight = 16.sp
            )

            // Primary Telemetry Grid
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                TelemetryMetricCard(
                    title = "Inference Speed",
                    value = "${telemetry.inferenceLatencyMs}ms",
                    subtitle = "Groq LPU LP-2",
                    accentColor = Color(0xFF38BDF8),
                    modifier = Modifier.weight(1f)
                )
                TelemetryMetricCard(
                    title = "Throughput",
                    value = "${telemetry.tokensPerSec}",
                    subtitle = "Tokens / Sec",
                    accentColor = Color(0xFF34D399),
                    modifier = Modifier.weight(1f)
                )
                TelemetryMetricCard(
                    title = "TTFT",
                    value = "${telemetry.ttftMs}ms",
                    subtitle = "Time to 1st Tok",
                    accentColor = Color(0xFFF59E0B),
                    modifier = Modifier.weight(1f)
                )
            }

            // Voice Pipeline Latency Breakdown
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .background(Color(0xFF131B2E))
                    .border(1.dp, Color(0xFF1E293B), RoundedCornerShape(14.dp))
                    .padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = "SUB-SECOND VOICE PIPELINE",
                        style = MaterialTheme.typography.labelSmall.copy(
                            letterSpacing = 1.2.sp,
                            fontFamily = FontFamily.Monospace,
                            fontWeight = FontWeight.Bold
                        ),
                        color = Color(0xFFA78BFA)
                    )
                    Text(
                        text = "Total E2E: ${telemetry.endToEndRoundtripMs}ms",
                        style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                        color = Color(0xFF34D399),
                        fontWeight = FontWeight.Bold
                    )
                }

                // Visual waterfall progress
                LatencyStepRow("1. Mic Audio Capture (WebM/Opus)", "20ms", 0.05f, Color(0xFF94A3B8))
                LatencyStepRow("2. Sarvam AI STT Transcribe", "${telemetry.sttLatencyMs}ms", 0.38f, Color(0xFF38BDF8))
                LatencyStepRow("3. Groq LPU LLM Reasoning turn", "${telemetry.inferenceLatencyMs}ms", 0.29f, Color(0xFFA78BFA))
                LatencyStepRow("4. Sarvam Bulbul:v3 TTS Synthesize", "${telemetry.ttsLatencyMs}ms", 0.34f, Color(0xFFF43F5E))
            }

            // Token & Cost Tracker
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .background(Color(0xFF131B2E))
                    .border(1.dp, Color(0xFF1E293B), RoundedCornerShape(14.dp))
                    .padding(14.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("Model Architecture", style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B))
                    Text(telemetry.model, style = MaterialTheme.typography.bodySmall.copy(fontWeight = FontWeight.SemiBold, fontFamily = FontFamily.Monospace), color = Color.White)
                }
                Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("Turn Cost", style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B))
                    Text("$${"%.5f".format(telemetry.costUsd)}", style = MaterialTheme.typography.bodySmall.copy(fontWeight = FontWeight.Bold, fontFamily = FontFamily.Monospace), color = Color(0xFF34D399))
                }
            }

            // Gateway & Live Backend Tester
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .background(Color(0xFF131B2E))
                    .border(1.dp, Color(0xFF1E293B), RoundedCornerShape(14.dp))
                    .padding(14.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column {
                        Text("Backend Gateway Status", style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B))
                        Text(
                            text = if (SalesAgentRepository.isGatewayConnected) "Connected to FastAPI Gateway" else "Running High-Fidelity Local Engine",
                            style = MaterialTheme.typography.bodySmall,
                            color = if (SalesAgentRepository.isGatewayConnected) Color(0xFF34D399) else Color(0xFF38BDF8),
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                    Button(
                        onClick = {
                            scope.launch {
                                isTestingConnection = true
                                SalesAgentRepository.testBackendConnection()
                                isTestingConnection = false
                            }
                        },
                        colors = ButtonDefaults.buttonColors(
                            containerColor = Color(0xFF1E293B),
                            contentColor = Color(0xFF38BDF8)
                        ),
                        contentPadding = PaddingValues(horizontal = 12.dp, vertical = 6.dp),
                        shape = RoundedCornerShape(8.dp)
                    ) {
                        if (isTestingConnection) {
                            CircularProgressIndicator(modifier = Modifier.size(12.dp), color = Color(0xFF38BDF8), strokeWidth = 2.dp)
                        } else {
                            Icon(Icons.Rounded.Sync, null, modifier = Modifier.size(14.dp))
                            Spacer(Modifier.width(4.dp))
                            Text("Toggle / Ping", style = MaterialTheme.typography.labelSmall)
                        }
                    }
                }
                Text(
                    text = "Endpoint: ${SalesAgentRepository.backendGatewayUrl}",
                    style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                    color = Color(0xFF64748B)
                )
            }
        }
    }
}

@Composable
private fun TelemetryMetricCard(
    title: String,
    value: String,
    subtitle: String,
    accentColor: Color,
    modifier: Modifier = Modifier
) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(12.dp))
            .background(Color(0xFF131B2E))
            .border(1.dp, Color(0xFF1E293B), RoundedCornerShape(12.dp))
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Text(title, style = MaterialTheme.typography.labelSmall, color = Color(0xFF94A3B8), maxLines = 1)
        Text(
            text = value,
            style = MaterialTheme.typography.titleLarge.copy(
                fontWeight = FontWeight.Bold,
                fontFamily = FontFamily.Monospace
            ),
            color = accentColor
        )
        Text(subtitle, style = MaterialTheme.typography.labelSmall, color = Color(0xFF64748B), maxLines = 1)
    }
}

@Composable
private fun LatencyStepRow(
    label: String,
    time: String,
    ratio: Float,
    barColor: Color
) {
    Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween
        ) {
            Text(label, style = MaterialTheme.typography.labelSmall, color = Color(0xFFCBD5E1))
            Text(time, style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace), color = barColor, fontWeight = FontWeight.Bold)
        }
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(4.dp)
                .clip(RoundedCornerShape(2.dp))
                .background(Color(0xFF1E293B))
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth(ratio)
                    .fillMaxHeight()
                    .clip(RoundedCornerShape(2.dp))
                    .background(barColor)
            )
        }
    }
}
