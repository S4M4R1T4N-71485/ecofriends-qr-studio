package org.bracu.ecofriends.qr.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable

private val DarkPalette = darkColorScheme(
    primary = AccentBlue,
    onPrimary = TextPrimary,
    secondary = BtnSecondary,
    onSecondary = TextPrimary,
    background = BgApp,
    onBackground = TextPrimary,
    surface = BgSurface,
    onSurface = TextPrimary,
    surfaceVariant = BgCard,
    onSurfaceVariant = TextMuted,
    outline = BorderSubtle,
    error = DangerRed,
)

@Composable
fun EcoFriendsQRTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = DarkPalette,
        typography = AppTypography,
        content = content,
    )
}
