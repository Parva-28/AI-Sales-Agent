package com.futurrizon.aisalesagent.ui.components

import androidx.compose.animation.core.*
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.futurrizon.aisalesagent.ui.theme.*
import kotlin.math.abs
import kotlin.math.sin

@Composable
fun AudioSpectrumVisualizer(
    isActive: Boolean = true,
    isSpeaking: Boolean = true,
    barCount: Int = 16,
    height: Dp = 48.dp,
    primaryColor: Color = Brand,
    secondaryColor: Color = Evidence,
    modifier: Modifier = Modifier
) {
    val infiniteTransition = rememberInfiniteTransition(label = "audio_spectrum")
    val phase by infiniteTransition.animateFloat(
        initialValue = 0f,
        targetValue = 6.28f, // 2 * PI
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1400, easing = LinearEasing),
            repeatMode = RepeatMode.Restart
        ),
        label = "phase"
    )

    Canvas(
        modifier = modifier
            .fillMaxWidth()
            .height(height)
    ) {
        val canvasWidth = size.width
        val canvasHeight = size.height
        val totalSpacing = canvasWidth * 0.25f
        val barSpacing = totalSpacing / (barCount - 1)
        val barWidth = (canvasWidth - totalSpacing) / barCount

        for (i in 0 until barCount) {
            val normalizedIndex = i.toFloat() / barCount.toFloat()
            
            // Calculate dynamic height based on sine waves with harmonics
            val baseAmp = if (isActive && isSpeaking) {
                0.20f + 0.80f * abs(
                    sin(phase + i * 0.45f) * 0.6f + 
                    sin(phase * 2.1f + i * 0.8f) * 0.4f
                ).toFloat().coerceIn(0.15f, 1.0f)
            } else if (isActive) {
                0.12f + 0.08f * abs(sin(phase * 0.8f + i * 0.3f)).toFloat()
            } else {
                0.06f
            }

            val barHeight = (canvasHeight * baseAmp).coerceIn(4f, canvasHeight)
            val x = i * (barWidth + barSpacing)
            val y = (canvasHeight - barHeight) / 2f

            drawRoundRect(
                brush = Brush.verticalGradient(
                    colors = listOf(
                        primaryColor,
                        secondaryColor
                    ),
                    startY = y,
                    endY = y + barHeight
                ),
                topLeft = Offset(x, y),
                size = Size(barWidth, barHeight),
                cornerRadius = CornerRadius(barWidth / 2, barWidth / 2)
            )
        }
    }
}
