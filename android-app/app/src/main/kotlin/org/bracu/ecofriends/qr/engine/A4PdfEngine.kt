package org.bracu.ecofriends.qr.engine

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.pdf.PdfDocument
import org.bracu.ecofriends.qr.model.BadgeStyle
import org.bracu.ecofriends.qr.model.QrItem
import org.bracu.ecofriends.qr.model.SheetLayout
import java.io.OutputStream
import kotlin.math.ceil
import kotlin.math.max

data class GridMetrics(
    val cols: Int,
    val rows: Int,
    val startXMm: Float,
    val startYMm: Float,
    val totalTags: Int,
    val totalPages: Int,
)

data class PdfExportResult(
    val pages: Int,
    val totalTags: Int,
    val cols: Int,
    val rows: Int,
)

object A4PdfEngine {
    // 1 inch = 25.4 mm = 72 PostScript points
    private const val MM_TO_PT = 72.0f / 25.4f
    private const val A4_WIDTH_PT = 595
    private const val A4_HEIGHT_PT = 842

    fun computeGrid(items: List<QrItem>, diameterMm: Float, layout: SheetLayout = SheetLayout()): GridMetrics {
        val usableW = layout.pageWidthMm - 2f * layout.marginXMm
        val usableH = layout.pageHeightMm - layout.marginTopMm - layout.marginBottomMm

        val cols = max(1, ((usableW + layout.gapMm) / (diameterMm + layout.gapMm)).toInt())
        val rows = max(1, ((usableH + layout.gapMm) / (diameterMm + layout.gapMm)).toInt())

        val gridW = cols * diameterMm + (cols - 1) * layout.gapMm
        val startX = max(layout.marginXMm, (layout.pageWidthMm - gridW) / 2f)
        val startY = layout.marginTopMm

        val totalTags = items.sumOf { it.normalizedCopies() }
        val perPage = cols * rows
        val pages = if (totalTags > 0) ceil(totalTags.toDouble() / perPage).toInt() else 0

        return GridMetrics(
            cols = cols,
            rows = rows,
            startXMm = startX,
            startYMm = startY,
            totalTags = totalTags,
            totalPages = pages,
        )
    }

    fun generateA4Pdf(
        items: List<QrItem>,
        style: BadgeStyle,
        layout: SheetLayout,
        logoBitmap: Bitmap?,
        outputStream: OutputStream,
    ): PdfExportResult {
        require(items.isNotEmpty()) { "Cannot generate A4 PDF from an empty item list." }

        val metrics = computeGrid(items, style.diameterMm, layout)
        val expanded = buildList {
            for (item in items) {
                repeat(item.normalizedCopies()) { add(item) }
            }
        }

        // Cache 600 DPI badge bitmaps per unique tag.
        val badgeCache = HashMap<String, Bitmap>()
        for (item in items) {
            val key = "${item.name}\u0000${item.url}"
            if (!badgeCache.containsKey(key)) {
                badgeCache[key] = QrBadgeEngine.renderCircularBadge(
                    url = item.url,
                    label = item.name,
                    style = style,
                    dpi = 600,
                    logoBitmap = logoBitmap,
                    transparentOutside = false,
                )
            }
        }

        val document = PdfDocument()
        val perPage = metrics.cols * metrics.rows
        val imgPaint = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
        val cutPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = 0xFF94A3B8.toInt()
            this.style = Paint.Style.STROKE
            strokeWidth = 0.2f * MM_TO_PT
        }

        try {
            var currentPage: PdfDocument.Page? = null
            var canvas: Canvas? = null

            for ((idx, item) in expanded.withIndex()) {
                val slot = idx % perPage
                if (slot == 0) {
                    currentPage?.let { document.finishPage(it) }
                    val pageNum = (idx / perPage) + 1
                    val pageInfo = PdfDocument.PageInfo.Builder(A4_WIDTH_PT, A4_HEIGHT_PT, pageNum).create()
                    val page = document.startPage(pageInfo)
                    currentPage = page
                    canvas = page.canvas.apply { drawColor(Color.WHITE) }
                    if (layout.showHeader) {
                        drawPageHeader(canvas!!, layout, style.diameterMm, pageNum, metrics.totalPages)
                    }
                }

                val row = slot / metrics.cols
                val col = slot % metrics.cols
                val xMm = metrics.startXMm + col * (style.diameterMm + layout.gapMm)
                val yMm = metrics.startYMm + row * (style.diameterMm + layout.gapMm)

                val xPt = xMm * MM_TO_PT
                val yPt = yMm * MM_TO_PT
                val dPt = style.diameterMm * MM_TO_PT

                val key = "${item.name}\u0000${item.url}"
                val badge = badgeCache[key]!!
                val dst = RectF(xPt, yPt, xPt + dPt, yPt + dPt)
                canvas!!.drawBitmap(badge, null, dst, imgPaint)

                if (layout.drawCutGuide) {
                    canvas!!.drawOval(dst, cutPaint)
                }
            }
            currentPage?.let { document.finishPage(it) }
            document.writeTo(outputStream)
        } finally {
            document.close()
            badgeCache.values.forEach { if (!it.isRecycled) it.recycle() }
        }

        return PdfExportResult(
            pages = metrics.totalPages,
            totalTags = metrics.totalTags,
            cols = metrics.cols,
            rows = metrics.rows,
        )
    }

    private fun drawPageHeader(
        canvas: Canvas,
        layout: SheetLayout,
        diameterMm: Float,
        pageNum: Int,
        totalPages: Int,
    ) {
        val diameterCm = diameterMm / 10f
        val titlePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = 0xFF475569.toInt()
            textSize = 10f
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.BOLD)
        }
        val subPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = 0xFF64748B.toInt()
            textSize = 7.5f
            typeface = Typeface.create(Typeface.SANS_SERIF, Typeface.NORMAL)
        }

        val leftX = layout.marginXMm * MM_TO_PT
        canvas.drawText(
            "${layout.headerText}  |  Frame: ${String.format("%.2f", diameterCm)} cm  |  Page $pageNum/$totalPages",
            leftX,
            11.0f * MM_TO_PT,
            titlePaint,
        )
        canvas.drawText(
            "Print at 100% (Actual Size) - do not select Fit to Page.",
            leftX,
            15.2f * MM_TO_PT,
            subPaint,
        )

        // Exact physical scale check bar on top right
        val barX2 = (layout.pageWidthMm - layout.marginXMm) * MM_TO_PT
        val barX1 = barX2 - diameterMm * MM_TO_PT
        val barY = 11.5f * MM_TO_PT
        val tick = 1.4f * MM_TO_PT
        val barPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = 0xFF091A35.toInt()
            strokeWidth = 0.35f * MM_TO_PT
        }
        canvas.drawLine(barX1, barY, barX2, barY, barPaint)
        canvas.drawLine(barX1, barY - tick, barX1, barY + tick, barPaint)
        canvas.drawLine(barX2, barY - tick, barX2, barY + tick, barPaint)

        val checkPaint = Paint(subPaint).apply {
            textAlign = Paint.Align.CENTER
            textSize = 7f
        }
        canvas.drawText(
            "${String.format("%.2f", diameterCm)} cm scale check",
            (barX1 + barX2) / 2f,
            9.2f * MM_TO_PT,
            checkPaint,
        )
    }
}
