package co.jecigroup.namesift.android.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.sp
import co.jecigroup.namesift.results.CheckState

/** NameSift colors: deep navy with a blue-violet accent, matching the website. */
object Ns {
    val Navy = Color(0xFF050B20)
    val Navy2 = Color(0xFF0D1636)
    val Navy3 = Color(0xFF16224A)
    val Violet = Color(0xFF8B7DFF)
    val BlueViolet = Color(0xFF4A3FD4)
    val VioletSoft = Color(0xFFE7E3FF)
    val Text = Color(0xFFF4F4F8)
    val Muted = Color(0xFFB4BAD2)
    val Line = Color(0xFF26315C)
    val Open = Color(0xFF3DDC97)
    val Look = Color(0xFFFFB547)
    val Taken = Color(0xFFFA553D)
    val Unknown = Color(0xFF9AA0B8)

    fun of(s: CheckState): Color = when (s) {
        CheckState.OPEN -> Open
        CheckState.LOOK -> Look
        CheckState.TAKEN -> Taken
        CheckState.UNKNOWN -> Unknown
    }
}

private val colors = darkColorScheme(
    primary = Ns.Violet,
    onPrimary = Ns.Navy,
    primaryContainer = Ns.BlueViolet,
    onPrimaryContainer = Ns.Text,
    secondary = Ns.VioletSoft,
    onSecondary = Ns.Navy,
    // Picked chips.
    secondaryContainer = Ns.BlueViolet,
    onSecondaryContainer = Ns.Text,
    background = Ns.Navy,
    onBackground = Ns.Text,
    surface = Ns.Navy2,
    onSurface = Ns.Text,
    surfaceVariant = Ns.Navy3,
    onSurfaceVariant = Ns.Muted,
    surfaceContainer = Ns.Navy2,
    surfaceContainerHigh = Ns.Navy3,
    outline = Ns.Line,
    error = Ns.Taken,
)

private val type = Typography(
    headlineMedium = TextStyle(fontSize = 26.sp, fontWeight = FontWeight.Bold, lineHeight = 32.sp),
    titleLarge = TextStyle(fontSize = 20.sp, fontWeight = FontWeight.SemiBold, lineHeight = 26.sp),
    titleMedium = TextStyle(fontSize = 16.sp, fontWeight = FontWeight.SemiBold, lineHeight = 22.sp),
    bodyLarge = TextStyle(fontSize = 16.sp, lineHeight = 23.sp),
    bodyMedium = TextStyle(fontSize = 14.sp, lineHeight = 20.sp),
    labelLarge = TextStyle(fontSize = 14.sp, fontWeight = FontWeight.SemiBold, letterSpacing = 0.6.sp),
)

@Composable
fun NameSiftTheme(largeText: Boolean = false, content: @Composable () -> Unit) {
    val d = LocalDensity.current
    // Large text adds to the size picked in the phone's own settings.
    CompositionLocalProvider(LocalDensity provides Density(d.density, d.fontScale * if (largeText) 1.15f else 1f)) {
        MaterialTheme(colorScheme = colors, typography = type, content = content)
    }
}
