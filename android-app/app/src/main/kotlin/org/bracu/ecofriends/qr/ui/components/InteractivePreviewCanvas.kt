package org.bracu.ecofriends.qr.ui.components

import android.graphics.Bitmap
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.bracu.ecofriends.qr.ui.theme.BgCanvas
import org.bracu.ecofriends.qr.ui.theme.BorderSubtle
import org.bracu.ecofriends.qr.ui.theme.BtnSecondary
import org.bracu.ecofriends.qr.ui.theme.GridDot
import org.bracu.ecofriends.qr.ui.theme.TextMuted
import org.bracu.ecofriends.qr.ui.theme.TextPrimary
import kotlin.math.roundToInt

@Composable
fun InteractivePreviewCanvas(
    previewBitmap: Bitmap?,
    tagLabel: String,
    modifier: Modifier = Modifier,
) {
    var scale by remember { mutableFloatStateOf(1f) }
    var offset by remember { mutableStateOf(Offset.Zero) }

    Column(modifier = modifier.fillMaxWidth()) {
        // Minimal top preview toolbar
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(bottom = 8.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Column {
                Text(
                    text = "LIVE PREVIEW",
                    color = TextMuted,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold,
                    letterSpacing = 0.8.sp,
                )
                Text(
                    text = "Pinch to zoom · Drag to move · Double-tap Fit",
                    color = TextMuted,
                    fontSize = 11.sp,
                )
            }

            Row(verticalAlignment = Alignment.CenterVertically) {
                ZoomChip(text = "−", onClick = { scale = (scale / 1.2f).coerceIn(0.5f, 4.0f) })
                Spacer(modifier = Modifier.width(4.dp))
                Text(
                    text = "${(scale * 100f).roundToInt()}%",
                    color = TextPrimary,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier
                        .clip(RoundedCornerShape(6.dp))
                        .clickable {
                            scale = 1f
                            offset = Offset.Zero
                        }
                        .padding(horizontal = 8.dp, vertical = 6.dp),
                )
                Spacer(modifier = Modifier.width(4.dp))
                ZoomChip(text = "+", onClick = { scale = (scale * 1.2f).coerceIn(0.5f, 4.0f) })
                Spacer(modifier = Modifier.width(6.dp))
                ZoomChip(
                    text = "Fit",
                    onClick = {
                        scale = 1f
                        offset = Offset.Zero
                    },
                )
            }
        }

        // Dedicated touch viewport (no scroll conflict)
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(280.dp)
                .clip(RoundedCornerShape(14.dp))
                .background(BgCanvas)
                .border(1.dp, BorderSubtle, RoundedCornerShape(14.dp))
                .pointerInput(Unit) {
                    detectTransformGestures { _, pan, zoom, _ ->
                        val nextScale = (scale * zoom).coerceIn(0.5f, 4.0f)
                        scale = nextScale
                        val maxPan = size.width * 0.75f * nextScale
                        offset = Offset(
                            x = (offset.x + pan.x).coerceIn(-maxPan, maxPan),
                            y = (offset.y + pan.y).coerceIn(-maxPan, maxPan),
                        )
                    }
                }
                .pointerInput(Unit) {
                    detectTapGestures(
                        onDoubleTap = {
                            scale = 1f
                            offset = Offset.Zero
                        },
                    )
                },
            contentAlignment = Alignment.Center,
        ) {
            Canvas(modifier = Modifier.fillMaxSize()) {
                val step = 22.dp.toPx()
                val r = 1.dp.toPx()
                var x = step / 2f
                while (x < size.width) {
                    var y = step / 2f
                    while (y < size.height) {
                        drawCircle(color = GridDot, radius = r, center = Offset(x, y))
                        y += step
                    }
                    x += step
                }
            }

            if (previewBitmap != null) {
                val imgBmp = remember(previewBitmap) { previewBitmap.asImageBitmap() }
                Image(
                    bitmap = imgBmp,
                    contentDescription = "QR Badge Preview for $tagLabel",
                    contentScale = ContentScale.Fit,
                    modifier = Modifier
                        .fillMaxSize(0.82f)
                        .graphicsLayer {
                            scaleX = scale
                            scaleY = scale
                            translationX = offset.x
                            translationY = offset.y
                        },
                )
            }
        }
    }
}

@Composable
private fun ZoomChip(text: String, onClick: () -> Unit) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(7.dp))
            .background(BtnSecondary)
            .border(1.dp, BorderSubtle, RoundedCornerShape(7.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 6.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(text = text, color = TextPrimary, fontSize = 12.sp, fontWeight = FontWeight.Medium)
    }
}
