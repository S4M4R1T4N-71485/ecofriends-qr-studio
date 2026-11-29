package org.bracu.ecofriends.qr.engine

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.Rect
import android.graphics.RectF
import android.graphics.Typeface
import com.google.zxing.BarcodeFormat
import com.google.zxing.EncodeHintType
import com.google.zxing.common.BitMatrix
import com.google.zxing.qrcode.QRCodeWriter
import com.google.zxing.qrcode.decoder.ErrorCorrectionLevel
import org.bracu.ecofriends.qr.model.BadgeStyle
import org.bracu.ecofriends.qr.model.LogoShape
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sqrt

object QrBadgeEngine {
    private val CONTROL_CHARS = Regex("[\\x00-\\x1F\\x7F]+")
    private const val NAVY_COLOR = 0xFF091A35.toInt()

    fun mmToPx(mm: Float, dpi: Int): Int = max(1, ((mm / 25.4f) * dpi).roundToInt())

    fun sanitizeFilename(name: String): String {
        val cleaned = name.trim()
            .replace(Regex("[<>:\"/\\\\|?*\\x00-\\x1F]+"), "")
            .replace(Regex("\\s+"), "_")
        return cleaned.ifEmpty { "qr_code" }
    }

    /**
     * Normalize a URL into a strict, clean direct-link UTF-8 string starting with https://
     * (or explicit http://), with zero raw spaces or newline characters.
     */
    fun normalizeQrUrl(rawUrl: String): String {
        var cleaned = CONTROL_CHARS.replace(rawUrl, "")
            .trim()
            .trim('"', '\'')
        require(cleaned.isNotEmpty()) { "URL cannot be empty." }

        if (!cleaned.contains("://")) {
            cleaned = "https://${cleaned.trimStart('/')}"
        }

        val schemeIdx = cleaned.indexOf("://")
        val scheme = cleaned.substring(0, schemeIdx).lowercase()
        require(scheme == "https" || scheme == "http") {
            "Unsupported URL scheme '$scheme'. Expected https:// or http://."
        }

        val rest = cleaned.substring(schemeIdx + 3).trim()
        val slashIdx = rest.indexOfFirst { it == '/' || it == '?' || it == '#' }
        val host = (if (slashIdx >= 0) rest.substring(0, slashIdx) else rest).trim().lowercase()
        require(host.isNotEmpty()) { "Invalid URL (missing host): $rawUrl" }

        val tail = if (slashIdx >= 0) rest.substring(slashIdx) else ""
        val encodedTail = encodeTailPreservingPct(tail)
        val normalized = "$scheme://$host$encodedTail"

        require(normalized.startsWith("https://") || normalized.startsWith("http://")) {
            "Normalized URL must start with https:// or http://"
        }
        require(!normalized.contains(' ') && !normalized.contains('\n') && !normalized.contains('\r')) {
            "Normalized URL contains forbidden whitespace"
        }
        return normalized
    }

    private fun encodeTailPreservingPct(tail: String): String {
        if (tail.isEmpty()) return ""
        val sb = StringBuilder(tail.length)
        val safe = "/:@!$&'()*+,;=-._~%?#[]"
        val bytes = tail.toByteArray(Charsets.UTF_8)
        for (b in bytes) {
            val ch = (b.toInt() and 0xFF).toChar()
            if ((ch in 'a'..'z') || (ch in 'A'..'Z') || (ch in '0'..'9') || safe.indexOf(ch) >= 0) {
                sb.append(ch)
            } else {
                sb.append(String.format("%%%02X", b.toInt() and 0xFF))
            }
        }
        return sb.toString()
    }

    fun encodeQrMatrix(url: String): Pair<BitMatrix, String> {
        val payload = normalizeQrUrl(url)
        val hints = mapOf(
            EncodeHintType.ERROR_CORRECTION to ErrorCorrectionLevel.H,
            EncodeHintType.CHARACTER_SET to "UTF-8",
            EncodeHintType.MARGIN to 0,
        )
        val matrix = QRCodeWriter().encode(payload, BarcodeFormat.QR_CODE, 0, 0, hints)
        return matrix to payload
    }

    fun renderCircularBadge(
        url: String,
        label: String,
        style: BadgeStyle,
        dpi: Int = 500,
        logoBitmap: Bitmap? = null,
        transparentOutside: Boolean = true,
    ): Bitmap {
        val canvasPx = mmToPx(style.diameterMm, dpi)
        val bitmap = Bitmap.createBitmap(canvasPx, canvasPx, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(bitmap)

        if (!transparentOutside) {
            canvas.drawColor(Color.WHITE)
        }

        val cx = canvasPx / 2f
        val cy = canvasPx / 2f
        val radius = canvasPx / 2f

        // Clip to exact circular badge and paint clean white face.
        canvas.save()
        val circleClip = Path().apply { addCircle(cx, cy, radius, Path.Direction.CW) }
        canvas.clipPath(circleClip)
        canvas.drawColor(Color.WHITE)

        val trimmedLabel = label.trim()
        val hasLabel = style.showLabel && trimmedLabel.isNotEmpty()
        val qrMm = if (hasLabel) style.diameterMm * (20.0f / 35.0f) else style.diameterMm * (21.6f / 35.0f)
        val shiftUpMm = if (hasLabel) style.diameterMm * (1.9f / 35.0f) else 0f

        val (matrix, _) = encodeQrMatrix(url)
        val nModules = max(matrix.width, matrix.height)
        val qrTargetPx = mmToPx(qrMm, dpi)
        val modulePx = max(1, qrTargetPx / nModules)
        val actualQrPx = nModules * modulePx

        val shiftPx = if (shiftUpMm > 0f) mmToPx(shiftUpMm, dpi).toFloat() else 0f
        val qrCx = cx
        val qrCy = cy - shiftPx
        val qrLeft = qrCx - actualQrPx / 2f
        val qrTop = qrCy - actualQrPx / 2f

        val modulePaint = Paint().apply {
            color = Color.BLACK
            this.style = Paint.Style.FILL
            isAntiAlias = false
        }
        for (row in 0 until matrix.height) {
            for (col in 0 until matrix.width) {
                if (matrix[col, row]) {
                    val l = qrLeft + col * modulePx
                    val t = qrTop + row * modulePx
                    canvas.drawRect(l, t, l + modulePx, t + modulePx, modulePaint)
                }
            }
        }

        // Center logo aligned to QR matrix center (qrCx, qrCy), never circle center.
        if (style.useLogo && logoBitmap != null && !logoBitmap.isRecycled) {
            val scale = style.logoScale.coerceIn(0.12f, 0.28f)
            val logoBoxPx = max(16, (actualQrPx * scale).toInt())
            val haloPad = max(3, (logoBoxPx * 0.12f).toInt())
            val haloSize = logoBoxPx + 2 * haloPad

            val haloRect = RectF(
                qrCx - haloSize / 2f,
                qrCy - haloSize / 2f,
                qrCx + haloSize / 2f,
                qrCy + haloSize / 2f,
            )
            val haloPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = Color.WHITE
                this.style = Paint.Style.FILL
            }
            drawShapedRect(canvas, haloRect, style.logoShape, haloPaint)

            val logoRect = RectF(
                qrCx - logoBoxPx / 2f,
                qrCy - logoBoxPx / 2f,
                qrCx + logoBoxPx / 2f,
                qrCy + logoBoxPx / 2f,
            )
            canvas.save()
            val clipPath = buildShapePath(logoRect, style.logoShape)
            canvas.clipPath(clipPath)
            val srcRect = centerCropSquareRect(logoBitmap.width, logoBitmap.height)
            val imgPaint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
            canvas.drawBitmap(logoBitmap, srcRect, logoRect, imgPaint)
            canvas.restore()
        }

        if (hasLabel) {
            drawBottomLabel(
                canvas = canvas,
                label = trimmedLabel,
                diameterMm = style.diameterMm,
                dpi = dpi,
                canvasPx = canvasPx,
                qrBottomY = qrTop + actualQrPx,
            )
        }

        if (style.drawOuterRing) {
            val ringW = max(2f, mmToPx(style.diameterMm * (0.35f / 35.0f), dpi).toFloat())
            val inset = ringW / 2f + 1f
            val ringPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                color = NAVY_COLOR
                this.style = Paint.Style.STROKE
                strokeWidth = ringW
            }
            canvas.drawCircle(cx, cy, radius - inset, ringPaint)
        }

        canvas.restore()
        return bitmap
    }

    private fun centerCropSquareRect(w: Int, h: Int): Rect {
        val side = min(w, h)
        val left = (w - side) / 2
        val top = (h - side) / 2
        return Rect(left, top, left + side, top + side)
    }

    private fun buildShapePath(rect: RectF, shape: LogoShape): Path = Path().apply {
        when (shape) {
            LogoShape.SQUARE -> addRect(rect, Path.Direction.CW)
            LogoShape.CIRCLE -> addOval(rect, Path.Direction.CW)
            LogoShape.ROUNDED -> {
                val r = max(4f, rect.width() * 0.22f)
                addRoundRect(rect, r, r, Path.Direction.CW)
            }
        }
    }

    private fun drawShapedRect(canvas: Canvas, rect: RectF, shape: LogoShape, paint: Paint) {
        when (shape) {
            LogoShape.SQUARE -> canvas.drawRect(rect, paint)
            LogoShape.CIRCLE -> canvas.drawOval(rect, paint)
            LogoShape.ROUNDED -> {
                val r = max(4f, rect.width() * 0.22f)
                canvas.drawRoundRect(rect, r, r, paint)
            }
        }
    }

    private fun drawBottomLabel(
        canvas: Canvas,
        label: String,
        diameterMm: Float,
        dpi: Int,
        canvasPx: Int,
        qrBottomY: Float,
    ) {
        val cx = canvasPx / 2f
        val cy = canvasPx / 2f
        val radiusPx = canvasPx / 2f

        val minTopY = qrBottomY + mmToPx(diameterMm * (1.4f / 35.0f), dpi)
        val ringMargin = mmToPx(diameterMm * (1.9f / 35.0f), dpi).toFloat()
        val maxBottomY = canvasPx - ringMargin

        val desiredCy = cy + mmToPx(diameterMm * (12.4f / 35.0f), dpi)
        val bandCenterY = max(desiredCy, (minTopY + maxBottomY) / 2f)

        val dyFromCenter = kotlin.math.abs((bandCenterY + mmToPx(diameterMm * (1.5f / 35.0f), dpi)) - cy)
        val chordHalf = sqrt(max(1f, (radiusPx - ringMargin) * (radiusPx - ringMargin) - dyFromCenter * dyFromCenter))
        val maxTextWidth = max(20f, chordHalf * 1.85f)
        val maxTextHeight = max(10f, maxBottomY - minTopY)

        var fontPx = mmToPx(diameterMm * (2.9f / 35.0f), dpi).toFloat()
        val minFontPx = max(10f, mmToPx(diameterMm * (1.5f / 35.0f), dpi).toFloat())

        val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = NAVY_COLOR
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
            textAlign = Paint.Align.CENTER
            textSize = fontPx
        }

        val bounds = Rect()
        while (fontPx > minFontPx) {
            textPaint.textSize = fontPx
            textPaint.getTextBounds(label, 0, label.length, bounds)
            val tw = textPaint.measureText(label)
            val th = bounds.height().toFloat()
            if (tw <= maxTextWidth && th <= maxTextHeight) break
            fontPx -= 1f
        }

        val fm = textPaint.fontMetrics
        val baselineY = bandCenterY - (fm.ascent + fm.descent) / 2f
        canvas.drawText(label, cx, baselineY, textPaint)
    }
}
