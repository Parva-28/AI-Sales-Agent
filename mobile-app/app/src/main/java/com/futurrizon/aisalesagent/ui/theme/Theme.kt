package com.futurrizon.aisalesagent.ui.theme

import android.app.Activity
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.SideEffect
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.platform.LocalView
import androidx.core.view.WindowCompat

private val LightColorScheme = lightColorScheme(
    primary = Brand,
    onPrimary = TextOnBrand,
    primaryContainer = BrandTint,
    onPrimaryContainer = Brand,
    secondary = Evidence,
    onSecondary = TextOnBrand,
    secondaryContainer = EvidenceTint,
    onSecondaryContainer = Evidence,
    tertiary = Success,
    onTertiary = TextOnBrand,
    tertiaryContainer = SuccessTint,
    onTertiaryContainer = Success,
    error = Danger,
    onError = TextOnBrand,
    errorContainer = DangerTint,
    onErrorContainer = Danger,
    background = Canvas,
    onBackground = TextPrimary,
    surface = Surface,
    onSurface = TextPrimary,
    surfaceVariant = SurfaceElevated,
    onSurfaceVariant = TextSecondary,
    outline = BorderDefault,
    outlineVariant = BorderSubtle
)

@Composable
fun AISalesAgentTheme(content: @Composable () -> Unit) {
    val view = LocalView.current
    if (!view.isInEditMode) {
        SideEffect {
            val window = (view.context as Activity).window
            window.statusBarColor = Canvas.toArgb()
            window.navigationBarColor = Surface.toArgb()
            WindowCompat.getInsetsController(window, view).isAppearanceLightStatusBars = true
            WindowCompat.getInsetsController(window, view).isAppearanceLightNavigationBars = true
        }
    }

    MaterialTheme(
        colorScheme = LightColorScheme,
        typography = AppTypography,
        content = content
    )
}

