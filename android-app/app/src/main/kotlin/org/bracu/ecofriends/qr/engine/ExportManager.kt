package org.bracu.ecofriends.qr.engine

import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.bracu.ecofriends.qr.model.BadgeStyle
import org.bracu.ecofriends.qr.model.QrItem
import org.bracu.ecofriends.qr.model.SheetLayout
import java.io.ByteArrayOutputStream
import java.io.File

data class SavedExport(
    val displayLocation: String,
    val shareUri: Uri,
    val mimeType: String,
    val details: String,
)

object ExportManager {
    suspend fun exportA4Pdf(
        context: Context,
        items: List<QrItem>,
        style: BadgeStyle,
        layout: SheetLayout,
        logoBitmap: Bitmap?,
        fileName: String = "ecofriends_qr_sheet_a4.pdf",
    ): SavedExport = withContext(Dispatchers.IO) {
        val exportDir = File(context.cacheDir, "exports").apply { mkdirs() }
        val cacheFile = File(exportDir, fileName)

        val result = cacheFile.outputStream().use { out ->
            A4PdfEngine.generateA4Pdf(items, style, layout, logoBitmap, out)
        }
        val shareUri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", cacheFile)

        // Also save to public Downloads/EcoFriendsQR on Android 10+ (no storage permission needed).
        val savedDesc = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            saveBytesToDownloadsQ(context, fileName, "application/pdf", cacheFile.readBytes())
            "Downloads/EcoFriendsQR/$fileName"
        } else {
            val appOut = File(context.getExternalFilesDir(Environment.DIRECTORY_DOCUMENTS), "EcoFriendsQR").apply { mkdirs() }
            val dest = File(appOut, fileName)
            cacheFile.copyTo(dest, overwrite = true)
            dest.absolutePath
        }

        SavedExport(
            displayLocation = savedDesc,
            shareUri = shareUri,
            mimeType = "application/pdf",
            details = "${result.totalTags} tag(s) · ${result.pages} A4 page(s) (${result.cols}x${result.rows})",
        )
    }

    suspend fun exportSinglePng(
        context: Context,
        item: QrItem,
        style: BadgeStyle,
        logoBitmap: Bitmap?,
    ): SavedExport = withContext(Dispatchers.IO) {
        val stem = QrBadgeEngine.sanitizeFilename(item.name.ifBlank { "qr_code" })
        val fileName = "$stem.png"
        val badge = QrBadgeEngine.renderCircularBadge(
            url = item.url,
            label = item.name,
            style = style,
            dpi = 600,
            logoBitmap = logoBitmap,
            transparentOutside = true,
        )
        val bytes = ByteArrayOutputStream().use { bos ->
            badge.compress(Bitmap.CompressFormat.PNG, 100, bos)
            bos.toByteArray()
        }
        badge.recycle()

        val exportDir = File(context.cacheDir, "exports").apply { mkdirs() }
        val cacheFile = File(exportDir, fileName).apply { writeBytes(bytes) }
        val shareUri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", cacheFile)

        val savedDesc = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            saveBytesToPicturesQ(context, fileName, bytes)
            "Pictures/EcoFriendsQR/$fileName"
        } else {
            val appOut = File(context.getExternalFilesDir(Environment.DIRECTORY_PICTURES), "EcoFriendsQR").apply { mkdirs() }
            val dest = File(appOut, fileName).apply { writeBytes(bytes) }
            dest.absolutePath
        }

        SavedExport(
            displayLocation = savedDesc,
            shareUri = shareUri,
            mimeType = "image/png",
            details = "600 DPI circular PNG (${QrBadgeEngine.mmToPx(style.diameterMm, 600)}px)",
        )
    }

    suspend fun exportAllPngs(
        context: Context,
        items: List<QrItem>,
        style: BadgeStyle,
        logoBitmap: Bitmap?,
    ): List<SavedExport> = withContext(Dispatchers.IO) {
        items.map { item -> exportSinglePng(context, item, style, logoBitmap) }
    }

    fun launchShareIntent(context: Context, uri: Uri, mimeType: String, title: String) {
        val intent = Intent(Intent.ACTION_SEND).apply {
            type = mimeType
            putExtra(Intent.EXTRA_STREAM, uri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        context.startActivity(Intent.createChooser(intent, title))
    }

    fun launchViewIntent(context: Context, uri: Uri, mimeType: String) {
        val intent = Intent(Intent.ACTION_VIEW).apply {
            setDataAndType(uri, mimeType)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        runCatching { context.startActivity(intent) }
            .onFailure { launchShareIntent(context, uri, mimeType, "Open / Share File") }
    }

    private fun saveBytesToDownloadsQ(context: Context, fileName: String, mime: String, bytes: ByteArray) {
        val values = ContentValues().apply {
            put(MediaStore.Downloads.DISPLAY_NAME, fileName)
            put(MediaStore.Downloads.MIME_TYPE, mime)
            put(MediaStore.Downloads.RELATIVE_PATH, "${Environment.DIRECTORY_DOWNLOADS}/EcoFriendsQR")
        }
        val resolver = context.contentResolver
        val uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values) ?: return
        resolver.openOutputStream(uri)?.use { it.write(bytes) }
    }

    private fun saveBytesToPicturesQ(context: Context, fileName: String, bytes: ByteArray) {
        val values = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, fileName)
            put(MediaStore.Images.Media.MIME_TYPE, "image/png")
            put(MediaStore.Images.Media.RELATIVE_PATH, "${Environment.DIRECTORY_PICTURES}/EcoFriendsQR")
        }
        val resolver = context.contentResolver
        val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values) ?: return
        resolver.openOutputStream(uri)?.use { it.write(bytes) }
    }
}
