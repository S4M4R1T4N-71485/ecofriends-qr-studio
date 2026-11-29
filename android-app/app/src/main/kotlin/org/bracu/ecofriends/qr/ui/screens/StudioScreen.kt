package org.bracu.ecofriends.qr.ui.screens

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.bracu.ecofriends.qr.model.BadgeStyle
import org.bracu.ecofriends.qr.model.LogoShape
import org.bracu.ecofriends.qr.model.SheetLayout
import org.bracu.ecofriends.qr.ui.StudioUiState
import org.bracu.ecofriends.qr.ui.components.DarkCard
import org.bracu.ecofriends.qr.ui.components.InteractivePreviewCanvas
import org.bracu.ecofriends.qr.ui.components.SegmentedPills
import org.bracu.ecofriends.qr.ui.components.ToggleSettingRow
import org.bracu.ecofriends.qr.ui.components.TouchStepper
import org.bracu.ecofriends.qr.ui.theme.AccentBlue
import org.bracu.ecofriends.qr.ui.theme.BgApp
import org.bracu.ecofriends.qr.ui.theme.BgCard
import org.bracu.ecofriends.qr.ui.theme.BgInput
import org.bracu.ecofriends.qr.ui.theme.BorderLight
import org.bracu.ecofriends.qr.ui.theme.BorderSubtle
import org.bracu.ecofriends.qr.ui.theme.BtnSecondary
import org.bracu.ecofriends.qr.ui.theme.TextMuted
import org.bracu.ecofriends.qr.ui.theme.TextPrimary
import kotlin.math.roundToInt

@Composable
fun StudioScreen(
    state: StudioUiState,
    onSelectItem: (String) -> Unit,
    onOpenAddTag: () -> Unit,
    onPickLogo: () -> Unit,
    onResetLogo: () -> Unit,
    onUpdateStyle: ((BadgeStyle) -> BadgeStyle) -> Unit,
    onUpdateLayout: ((SheetLayout) -> SheetLayout) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .fillMaxSize()
            .background(BgApp)
            .padding(horizontal = 14.dp),
    ) {
        // Dedicated interactive preview viewport (fixed height so gestures never clash with vertical scroll)
        InteractivePreviewCanvas(
            previewBitmap = state.previewBitmap,
            tagLabel = state.selectedItem.name,
            modifier = Modifier.padding(top = 10.dp),
        )

        Spacer(modifier = Modifier.height(10.dp))

        // Horizontal quick cat switcher chips
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            for (item in state.items) {
                val active = item.id == state.selectedItem.id
                Box(
                    modifier = Modifier
                        .clip(RoundedCornerShape(20.dp))
                        .background(if (active) AccentBlue else BgCard)
                        .border(1.dp, if (active) AccentBlue else BorderSubtle, RoundedCornerShape(20.dp))
                        .clickable { onSelectItem(item.id) }
                        .padding(horizontal = 13.dp, vertical = 7.dp),
                ) {
                    Text(
                        text = item.name.ifBlank { "Tag" },
                        color = TextPrimary,
                        fontSize = 12.sp,
                        fontWeight = if (active) FontWeight.SemiBold else FontWeight.Normal,
                        maxLines = 1,
                    )
                }
            }
            Box(
                modifier = Modifier
                    .clip(RoundedCornerShape(20.dp))
                    .background(BtnSecondary)
                    .border(1.dp, BorderLight, RoundedCornerShape(20.dp))
                    .clickable(onClick = onOpenAddTag)
                    .padding(horizontal = 12.dp, vertical = 7.dp),
            ) {
                Text(text = "+ Add", color = TextPrimary, fontSize = 12.sp, fontWeight = FontWeight.Medium)
            }
        }

        Spacer(modifier = Modifier.height(10.dp))

        // Vertically scrollable control cards
        Column(
            modifier = Modifier
                .weight(1f)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            // Card 1: Center Logo
            DarkCard {
                Text(
                    text = "CENTER LOGO",
                    color = TextMuted,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold,
                    letterSpacing = 0.8.sp,
                )
                Spacer(modifier = Modifier.height(6.dp))
                ToggleSettingRow(
                    title = "Show center logo",
                    subtitle = "High error-correction (Level H) keeps QR scannable",
                    checked = state.style.useLogo,
                    onCheckedChange = { enabled -> onUpdateStyle { it.copy(useLogo = enabled) } },
                )

                Spacer(modifier = Modifier.height(8.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Box(
                        modifier = Modifier
                            .size(36.dp)
                            .clip(RoundedCornerShape(8.dp))
                            .background(BgInput)
                            .border(1.dp, BorderSubtle, RoundedCornerShape(8.dp)),
                        contentAlignment = Alignment.Center,
                    ) {
                        state.logoBitmap?.let { bmp ->
                            val imgBmp = remember(bmp) { bmp.asImageBitmap() }
                            Image(
                                bitmap = imgBmp,
                                contentDescription = "Current center logo",
                                contentScale = ContentScale.Crop,
                                modifier = Modifier.fillMaxSize(),
                            )
                        }
                    }
                    Spacer(modifier = Modifier.width(10.dp))
                    Text(
                        text = state.logoName,
                        color = TextPrimary,
                        fontSize = 13.sp,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f),
                    )
                    Spacer(modifier = Modifier.width(8.dp))
                    SmallActionPill(text = "Change", onClick = onPickLogo)
                    Spacer(modifier = Modifier.width(6.dp))
                    SmallActionPill(text = "Reset", onClick = onResetLogo)
                }

                Spacer(modifier = Modifier.height(12.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Text(text = "Logo Size", color = TextMuted, fontSize = 12.sp)
                    Text(
                        text = "${(state.style.logoScale * 100f).roundToInt()}%",
                        color = TextPrimary,
                        fontSize = 12.sp,
                        fontWeight = FontWeight.SemiBold,
                    )
                }
                Slider(
                    value = state.style.logoScale,
                    onValueChange = { v -> onUpdateStyle { it.copy(logoScale = v) } },
                    valueRange = 0.14f..0.28f,
                    colors = SliderDefaults.colors(
                        thumbColor = TextPrimary,
                        activeTrackColor = AccentBlue,
                        inactiveTrackColor = BorderLight,
                    ),
                )

                Spacer(modifier = Modifier.height(4.dp))
                SegmentedPills(
                    options = LogoShape.entries.map { it to it.label },
                    selected = state.style.logoShape,
                    onSelect = { shape -> onUpdateStyle { it.copy(logoShape = shape) } },
                    modifier = Modifier.fillMaxWidth(),
                )
            }

            // Card 2: Frame & Print Options
            DarkCard {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = "FRAME & PRINT",
                        color = TextMuted,
                        fontSize = 11.sp,
                        fontWeight = FontWeight.SemiBold,
                        letterSpacing = 0.8.sp,
                    )
                    val m = state.gridMetrics
                    Text(
                        text = "${String.format("%.2f", state.style.diameterMm / 10f)} cm · ${m.cols}×${m.rows} · ${m.totalPages} pg",
                        color = TextMuted,
                        fontSize = 11.sp,
                    )
                }

                Spacer(modifier = Modifier.height(10.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column {
                        Text(text = "Circle Diameter", color = TextPrimary, fontSize = 13.sp, fontWeight = FontWeight.Medium)
                        Text(text = "Default 35.0 mm (3.5 cm)", color = TextMuted, fontSize = 11.sp)
                    }
                    TouchStepper(
                        valueText = "${String.format("%.1f", state.style.diameterMm)} mm",
                        onDecrement = {
                            onUpdateStyle { it.copy(diameterMm = (it.diameterMm - 0.5f).coerceAtLeast(20f)) }
                        },
                        onIncrement = {
                            onUpdateStyle { it.copy(diameterMm = (it.diameterMm + 0.5f).coerceAtMost(90f)) }
                        },
                    )
                }

                Spacer(modifier = Modifier.height(10.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Column {
                        Text(text = "A4 Tag Gap", color = TextPrimary, fontSize = 13.sp, fontWeight = FontWeight.Medium)
                        Text(text = "Spacing between circles", color = TextMuted, fontSize = 11.sp)
                    }
                    TouchStepper(
                        valueText = "${String.format("%.1f", state.layout.gapMm)} mm",
                        onDecrement = {
                            onUpdateLayout { it.copy(gapMm = (it.gapMm - 1f).coerceAtLeast(2f)) }
                        },
                        onIncrement = {
                            onUpdateLayout { it.copy(gapMm = (it.gapMm + 1f).coerceAtMost(25f)) }
                        },
                    )
                }

                Spacer(modifier = Modifier.height(10.dp))
                ToggleSettingRow(
                    title = "Show name at bottom",
                    checked = state.style.showLabel,
                    onCheckedChange = { v -> onUpdateStyle { it.copy(showLabel = v) } },
                )
                ToggleSettingRow(
                    title = "Draw circular frame ring",
                    checked = state.style.drawOuterRing,
                    onCheckedChange = { v -> onUpdateStyle { it.copy(drawOuterRing = v) } },
                )
                ToggleSettingRow(
                    title = "A4 cut guides & 3.5 cm scale bar",
                    checked = state.layout.drawCutGuide,
                    onCheckedChange = { v -> onUpdateLayout { it.copy(drawCutGuide = v, showHeader = v) } },
                )
            }

            Spacer(modifier = Modifier.height(12.dp))
        }
    }
}

@Composable
private fun SmallActionPill(text: String, onClick: () -> Unit) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(BtnSecondary)
            .border(1.dp, BorderSubtle, RoundedCornerShape(8.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 11.dp, vertical = 7.dp),
    ) {
        Text(text = text, color = TextPrimary, fontSize = 12.sp, fontWeight = FontWeight.Medium)
    }
}
