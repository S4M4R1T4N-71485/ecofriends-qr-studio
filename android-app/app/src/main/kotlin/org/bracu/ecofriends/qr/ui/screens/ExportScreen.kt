package org.bracu.ecofriends.qr.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Download
import androidx.compose.material.icons.outlined.Image
import androidx.compose.material.icons.outlined.PictureAsPdf
import androidx.compose.material.icons.outlined.Share
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.bracu.ecofriends.qr.engine.SavedExport
import org.bracu.ecofriends.qr.ui.StudioUiState
import org.bracu.ecofriends.qr.ui.components.DarkCard
import org.bracu.ecofriends.qr.ui.theme.AccentBlue
import org.bracu.ecofriends.qr.ui.theme.BgApp
import org.bracu.ecofriends.qr.ui.theme.BorderSubtle
import org.bracu.ecofriends.qr.ui.theme.BtnSecondary
import org.bracu.ecofriends.qr.ui.theme.TextMuted
import org.bracu.ecofriends.qr.ui.theme.TextPrimary

@Composable
fun ExportScreen(
    state: StudioUiState,
    onExportSharePdf: () -> Unit,
    onSavePdfOnly: () -> Unit,
    onExportShareCurrentPng: () -> Unit,
    onExportAllPngs: () -> Unit,
    onOpenOrShareLast: (SavedExport, Boolean) -> Unit,
    modifier: Modifier = Modifier,
) {
    val m = state.gridMetrics
    val diameterCm = String.format("%.2f", state.style.diameterMm / 10f)

    Column(
        modifier = modifier
            .fillMaxSize()
            .background(BgApp)
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 14.dp, vertical = 12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        DarkCard {
            Text(
                text = "A4 PRINT SPECIFICATION",
                color = TextMuted,
                fontSize = 11.sp,
                fontWeight = FontWeight.SemiBold,
                letterSpacing = 0.8.sp,
            )
            Spacer(modifier = Modifier.height(10.dp))
            SpecRow("Circular Frame", "$diameterCm cm (${String.format("%.1f", state.style.diameterMm)} mm)")
            SpecRow("A4 Grid Capacity", "${m.cols} × ${m.rows} (${m.cols * m.rows} tags/page)")
            SpecRow("Queued Output", "${m.totalTags} tag(s) across ${m.totalPages} A4 page(s)")
            SpecRow("Center Logo", if (state.style.useLogo) state.logoName else "Disabled")
            SpecRow("QR Format", "UTF-8 Byte mode · Level H · Direct https://")
            Spacer(modifier = Modifier.height(8.dp))
            Text(
                text = "When printing the A4 PDF, select Actual Size / 100% and verify with the 3.50 cm scale bar at top right.",
                color = TextMuted,
                fontSize = 12.sp,
            )
        }

        DarkCard {
            Text(
                text = "A4 PDF SHEET",
                color = TextMuted,
                fontSize = 11.sp,
                fontWeight = FontWeight.SemiBold,
                letterSpacing = 0.8.sp,
            )
            Spacer(modifier = Modifier.height(10.dp))
            PrimaryExportButton(
                text = "Export & Share A4 PDF",
                icon = Icons.Outlined.PictureAsPdf,
                onClick = onExportSharePdf,
                enabled = !state.isBusy,
            )
            Spacer(modifier = Modifier.height(8.dp))
            SecondaryExportButton(
                text = "Save A4 PDF to Downloads",
                icon = Icons.Outlined.Download,
                onClick = onSavePdfOnly,
                enabled = !state.isBusy,
            )
        }

        DarkCard {
            Text(
                text = "INDIVIDUAL 600 DPI PNGS",
                color = TextMuted,
                fontSize = 11.sp,
                fontWeight = FontWeight.SemiBold,
                letterSpacing = 0.8.sp,
            )
            Spacer(modifier = Modifier.height(10.dp))
            SecondaryExportButton(
                text = "Share Current Tag (${state.selectedItem.name.ifBlank { "Preview" }})",
                icon = Icons.Outlined.Share,
                onClick = onExportShareCurrentPng,
                enabled = !state.isBusy,
            )
            Spacer(modifier = Modifier.height(8.dp))
            SecondaryExportButton(
                text = "Save All ${state.items.size} Queued PNG(s) to Pictures",
                icon = Icons.Outlined.Image,
                onClick = onExportAllPngs,
                enabled = !state.isBusy,
            )
        }

        state.lastExport?.let { last ->
            DarkCard(
                modifier = Modifier.border(1.dp, AccentBlue.copy(alpha = 0.5f), RoundedCornerShape(14.dp)),
            ) {
                Text(
                    text = "LAST EXPORT",
                    color = AccentBlue,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold,
                    letterSpacing = 0.8.sp,
                )
                Spacer(modifier = Modifier.height(6.dp))
                Text(text = last.displayLocation, color = TextPrimary, fontSize = 13.sp, fontWeight = FontWeight.Medium)
                Text(text = last.details, color = TextMuted, fontSize = 12.sp)
                Spacer(modifier = Modifier.height(10.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton(
                        onClick = { onOpenOrShareLast(last, true) },
                        shape = RoundedCornerShape(9.dp),
                        border = ButtonDefaults.outlinedButtonBorder(enabled = true).copy(brush = SolidColor(BorderSubtle)),
                    ) {
                        Text("Open", color = TextPrimary, fontSize = 12.sp)
                    }
                    OutlinedButton(
                        onClick = { onOpenOrShareLast(last, false) },
                        shape = RoundedCornerShape(9.dp),
                        border = ButtonDefaults.outlinedButtonBorder(enabled = true).copy(brush = SolidColor(BorderSubtle)),
                    ) {
                        Text("Share", color = TextPrimary, fontSize = 12.sp)
                    }
                }
            }
        }
    }
}

@Composable
private fun SpecRow(label: String, value: String) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 3.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(text = label, color = TextMuted, fontSize = 12.sp)
        Text(text = value, color = TextPrimary, fontSize = 12.sp, fontWeight = FontWeight.Medium)
    }
}

@Composable
private fun PrimaryExportButton(
    text: String,
    icon: ImageVector,
    onClick: () -> Unit,
    enabled: Boolean,
) {
    Button(
        onClick = onClick,
        enabled = enabled,
        modifier = Modifier
            .fillMaxWidth()
            .height(48.dp),
        shape = RoundedCornerShape(10.dp),
        colors = ButtonDefaults.buttonColors(containerColor = AccentBlue, contentColor = TextPrimary),
    ) {
        Icon(imageVector = icon, contentDescription = null)
        Spacer(modifier = Modifier.width(8.dp))
        Text(text = text, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun SecondaryExportButton(
    text: String,
    icon: ImageVector,
    onClick: () -> Unit,
    enabled: Boolean,
) {
    Button(
        onClick = onClick,
        enabled = enabled,
        modifier = Modifier
            .fillMaxWidth()
            .height(46.dp),
        shape = RoundedCornerShape(10.dp),
        colors = ButtonDefaults.buttonColors(containerColor = BtnSecondary, contentColor = TextPrimary),
    ) {
        Icon(imageVector = icon, contentDescription = null)
        Spacer(modifier = Modifier.width(8.dp))
        Text(text = text, fontSize = 13.sp, fontWeight = FontWeight.Medium)
    }
}
