package com.futurrizon.aisalesagent.ui.screens

import androidx.compose.animation.*
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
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
import androidx.navigation.NavController
import com.futurrizon.aisalesagent.data.MockData
import com.futurrizon.aisalesagent.data.SalesAgentRepository
import com.futurrizon.aisalesagent.data.TranscriptEntry
import com.futurrizon.aisalesagent.ui.components.AudioSpectrumVisualizer
import com.futurrizon.aisalesagent.ui.components.StatusChip
import com.futurrizon.aisalesagent.ui.theme.*
import kotlinx.coroutines.delay

private fun parseTimestampToSeconds(ts: String): Int {
    val parts = ts.trim().split(":")
    if (parts.size == 2) {
        val m = parts[0].toIntOrNull() ?: 0
        val s = parts[1].toIntOrNull() ?: 0
        return m * 60 + s
    }
    return 0
}

@Composable
fun VoiceCallScreen(leadId: String, navController: NavController) {
    val lead = SalesAgentRepository.getLeadById(leadId) ?: MockData.leads.first()

    var callPhase by remember { mutableStateOf("connecting") } // connecting, active, completed
    var elapsedSeconds by remember { mutableIntStateOf(0) }
    var activeSpeaker by remember { mutableStateOf("system") } // system, agent, prospect
    var liveEntries by remember { mutableStateOf<List<TranscriptEntry>>(emptyList()) }

    val listState = rememberLazyListState()
    val defaultScript = MockData.callRecord.transcript

    // Function to terminate call and immediately show outcome & summary
    fun finishCallAndShowOutcome() {
        if (callPhase != "completed") {
            callPhase = "completed"
            // Synchronize active call record with exact elapsed duration and live transcript entries
            SalesAgentRepository.activeCallRecord = MockData.callRecord.copy(
                durationSeconds = elapsedSeconds,
                transcript = if (liveEntries.isNotEmpty()) liveEntries else MockData.callRecord.transcript
            )
            navController.navigate("call_outcome") {
                popUpTo("voice_call/$leadId") { inclusive = true }
            }
        }
    }

    // Call Progression Lifecycle - automated text generated of conversation with content-based timing jumps
    LaunchedEffect(Unit) {
        // Step 1: Connecting phase
        delay(1200)
        callPhase = "active"

        // Step 2: Stream all conversation turns sequentially and automatically
        for (entry in defaultScript) {
            if (callPhase != "active") break
            activeSpeaker = entry.speaker

            // Directly jump elapsed seconds according to the realistic content timestamp
            val contentSeconds = parseTimestampToSeconds(entry.timestamp)
            elapsedSeconds = contentSeconds
            liveEntries = liveEntries + entry

            // Realistic turn pause with live second ticking while speaking
            val turnDelayMs = when (entry.speaker) {
                "system" -> 800L
                "agent" -> 2200L
                "prospect" -> 2000L
                else -> 1800L
            }

            // Tick seconds forward during the active turn so the timer stays alive
            val ticks = (turnDelayMs / 1000).toInt()
            repeat(ticks) {
                delay(1000L)
                if (callPhase == "active") {
                    elapsedSeconds++
                }
            }
            val remainderMs = turnDelayMs % 1000
            if (remainderMs > 0) {
                delay(remainderMs)
            }
        }

        // Step 3: When conversation completes automatically, terminate call and show outcome
        if (callPhase == "active") {
            activeSpeaker = "system"
            delay(1000)
            finishCallAndShowOutcome()
        }
    }

    // Auto-scroll transcript smoothly as new speech entries arrive
    LaunchedEffect(liveEntries.size) {
        if (liveEntries.isNotEmpty()) {
            listState.animateScrollToItem(liveEntries.size - 1)
        }
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Canvas)
    ) {
        // Top Navigation Bar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            IconButton(onClick = { navController.popBackStack() }) {
                Icon(Icons.Rounded.ArrowBack, "Back", tint = TextPrimary)
            }
            Spacer(Modifier.weight(1f))
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Text(
                    text = "Autonomous Voice Qualification",
                    style = MaterialTheme.typography.titleMedium,
                    color = TextPrimary
                )
                Text(
                    text = if (callPhase == "connecting") "Connecting call..." else "Call in Progress · Aria AI",
                    style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                    color = if (callPhase == "connecting") Warning else Color(0xFF0E7C86)
                )
            }
            Spacer(Modifier.weight(1f))
            IconButton(onClick = { }) {
                Icon(Icons.Rounded.GraphicEq, "Audio", tint = Brand)
            }
        }

        // Call Status & Animated Audio Spectrum Card
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp)
                .clip(RoundedCornerShape(20.dp))
                .background(
                    Brush.linearGradient(
                        colors = listOf(
                            if (callPhase == "completed") Success.copy(alpha = 0.1f) else Color(0xFF0F172A),
                            if (callPhase == "completed") SurfaceCard else Color(0xFF1E293B)
                        )
                    )
                )
                .border(
                    1.dp,
                    if (callPhase == "completed") Success.copy(alpha = 0.3f) else Color(0xFF334155),
                    RoundedCornerShape(20.dp)
                )
                .padding(18.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            // Prospect & Voice Agent Header
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Column {
                    Text(
                        text = "${lead.name} · ${lead.company.name}",
                        style = MaterialTheme.typography.titleSmall,
                        color = Color.White,
                        fontWeight = FontWeight.SemiBold
                    )
                    Text(
                        text = "Aria (AI Voice Agent)",
                        style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                        color = Color(0xFF94A3B8)
                    )
                }

                // Call Duration Timer
                val minutes = elapsedSeconds / 60
                val seconds = elapsedSeconds % 60
                Text(
                    text = "%02d:%02d".format(minutes, seconds),
                    style = MaterialTheme.typography.titleLarge.copy(
                        fontWeight = FontWeight.Bold,
                        fontFamily = FontFamily.Monospace
                    ),
                    color = if (callPhase == "completed") Color(0xFF34D399) else Color(0xFF38BDF8)
                )
            }

            // 16-Bar Multi-Band Animated Equalizer
            AudioSpectrumVisualizer(
                isActive = callPhase == "active",
                isSpeaking = activeSpeaker != "system" && callPhase == "active",
                barCount = 16,
                height = 42.dp,
                primaryColor = if (activeSpeaker == "agent") Color(0xFF38BDF8) else Color(0xFF34D399),
                secondaryColor = if (activeSpeaker == "agent") Color(0xFF818CF8) else Color(0xFFF59E0B)
            )

            // Dynamic Call Status Indicator
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(8.dp))
                    .background(Color(0xFF090D16))
                    .padding(horizontal = 12.dp, vertical = 7.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp)
                ) {
                    Box(
                        modifier = Modifier
                            .size(8.dp)
                            .clip(CircleShape)
                            .background(if (callPhase == "active") Success else Warning)
                    )
                    Text(
                        text = if (callPhase == "active") "Call Active" else "Connecting...",
                        style = MaterialTheme.typography.labelSmall,
                        color = Color(0xFF94A3B8)
                    )
                }
                Text(
                    text = when (activeSpeaker) {
                        "agent" -> "Aria (AI) Speaking"
                        "prospect" -> "${lead.name.split(" ").firstOrNull() ?: "Prospect"} Speaking"
                        else -> "Session Connected"
                    },
                    style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                    color = when (activeSpeaker) {
                        "agent" -> Color(0xFF38BDF8)
                        "prospect" -> Color(0xFF34D399)
                        else -> Color(0xFF94A3B8)
                    },
                    fontWeight = FontWeight.Bold
                )
            }
        }

        Spacer(Modifier.height(8.dp))

        // Live Speech Stream Header
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 16.dp, vertical = 4.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = "LIVE SPEECH STREAM (${liveEntries.filter { it.speaker != "system" }.size} TURNS)",
                style = MaterialTheme.typography.labelSmall.copy(letterSpacing = 1.2.sp),
                color = TextMuted,
                fontWeight = FontWeight.SemiBold
            )
            Text(
                text = "Automated AI Conversation",
                style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                color = Success
            )
        }

        // Automated Conversation Transcript
        LazyColumn(
            state = listState,
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(horizontal = 16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
            contentPadding = PaddingValues(bottom = 12.dp)
        ) {
            items(liveEntries) { entry ->
                TranscriptBubble(entry)
            }
        }

        // Bottom Action Bar - Terminate Call & Show Result / Summary
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .background(Surface)
                .border(1.dp, BorderDefault)
                .padding(16.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Button(
                onClick = { finishCallAndShowOutcome() },
                modifier = Modifier
                    .weight(1f)
                    .height(48.dp),
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.buttonColors(containerColor = Success)
            ) {
                Icon(Icons.Rounded.CheckCircle, null, Modifier.size(18.dp))
                Spacer(Modifier.width(8.dp))
                Text("Complete & View Outcome", style = MaterialTheme.typography.labelLarge)
            }

            OutlinedButton(
                onClick = { finishCallAndShowOutcome() },
                shape = RoundedCornerShape(12.dp),
                colors = ButtonDefaults.outlinedButtonColors(contentColor = Danger),
                modifier = Modifier.height(48.dp)
            ) {
                Icon(Icons.Rounded.CallEnd, null, Modifier.size(18.dp), tint = Danger)
            }
        }
    }
}

@Composable
private fun TranscriptBubble(entry: TranscriptEntry) {
    val isAgent = entry.speaker == "agent"
    val isSystem = entry.speaker == "system"

    if (isSystem) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .padding(vertical = 4.dp),
            contentAlignment = Alignment.Center
        ) {
            Text(
                text = "— ${entry.text} —",
                style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                color = TextMuted
            )
        }
        return
    }

    Column(
        modifier = Modifier.fillMaxWidth(),
        horizontalAlignment = if (isAgent) Alignment.Start else Alignment.End
    ) {
        Row(
            horizontalArrangement = Arrangement.spacedBy(6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text(
                text = if (isAgent) "Aria (AI)" else "Prospect",
                style = MaterialTheme.typography.labelSmall,
                color = if (isAgent) Brand else Evidence,
                fontWeight = FontWeight.SemiBold
            )
            Text(
                text = "${entry.timestamp} · ${entry.latencyMs}ms",
                style = MaterialTheme.typography.labelSmall.copy(fontFamily = FontFamily.Monospace),
                color = TextMuted
            )
            if (entry.isObjection) {
                StatusChip(text = entry.objectionTag ?: "Objection Handled", color = Warning, small = true)
            }
        }

        Spacer(Modifier.height(3.dp))

        Box(
            modifier = Modifier
                .widthIn(max = 310.dp)
                .clip(
                    RoundedCornerShape(
                        topStart = if (isAgent) 4.dp else 16.dp,
                        topEnd = if (isAgent) 16.dp else 4.dp,
                        bottomStart = 16.dp,
                        bottomEnd = 16.dp
                    )
                )
                .background(
                    if (isAgent) BrandTint
                    else SurfaceCard
                )
                .border(
                    1.dp,
                    if (entry.isObjection) Warning.copy(alpha = 0.5f)
                    else if (isAgent) Brand.copy(alpha = 0.25f)
                    else BorderDefault,
                    RoundedCornerShape(
                        topStart = if (isAgent) 4.dp else 16.dp,
                        topEnd = if (isAgent) 16.dp else 4.dp,
                        bottomStart = 16.dp,
                        bottomEnd = 16.dp
                    )
                )
                .padding(12.dp)
        ) {
            Text(
                text = entry.text,
                style = MaterialTheme.typography.bodySmall,
                color = TextPrimary,
                lineHeight = 18.sp
            )
        }
    }
}
