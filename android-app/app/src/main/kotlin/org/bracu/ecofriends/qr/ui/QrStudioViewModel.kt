package org.bracu.ecofriends.qr.ui

import android.app.Application
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asSharedFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.bracu.ecofriends.qr.R
import org.bracu.ecofriends.qr.engine.A4PdfEngine
import org.bracu.ecofriends.qr.engine.EcoFriendsScraper
import org.bracu.ecofriends.qr.engine.ExportManager
import org.bracu.ecofriends.qr.engine.GridMetrics
import org.bracu.ecofriends.qr.engine.QrBadgeEngine
import org.bracu.ecofriends.qr.engine.SavedExport
import org.bracu.ecofriends.qr.model.BadgeStyle
import org.bracu.ecofriends.qr.model.EcoFriendsDefaults
import org.bracu.ecofriends.qr.model.LogoShape
import org.bracu.ecofriends.qr.model.QrItem
import org.bracu.ecofriends.qr.model.SheetLayout

data class StudioUiState(
    val items: List<QrItem> = EcoFriendsDefaults.defaultCats(),
    val selectedId: String = "cat-bagha",
    val style: BadgeStyle = BadgeStyle(),
    val layout: SheetLayout = SheetLayout(),
    val logoName: String = "ecofriends_logo.png",
    val logoBitmap: Bitmap? = null,
    val previewBitmap: Bitmap? = null,
    val gridMetrics: GridMetrics = A4PdfEngine.computeGrid(EcoFriendsDefaults.defaultCats(), 35.0f),
    val isBusy: Boolean = false,
    val busyLabel: String = "",
    val lastExport: SavedExport? = null,
) {
    val selectedItem: QrItem
        get() = items.firstOrNull { it.id == selectedId }
            ?: items.firstOrNull()
            ?: QrItem(name = "EcoFriends", url = EcoFriendsDefaults.SITE_URL)
}

sealed interface StudioEvent {
    data class ToastMessage(val message: String) : StudioEvent
    data class ShareReady(val export: SavedExport, val openDirectly: Boolean) : StudioEvent
}

class QrStudioViewModel(app: Application) : AndroidViewModel(app) {
    private val _state = MutableStateFlow(StudioUiState())
    val state: StateFlow<StudioUiState> = _state.asStateFlow()

    private val _events = MutableSharedFlow<StudioEvent>()
    val events = _events.asSharedFlow()

    private var previewJob: Job? = null

    init {
        val defaultLogo = BitmapFactory.decodeResource(app.resources, R.drawable.ecofriends_logo)
        _state.update { it.copy(logoBitmap = defaultLogo) }
        regeneratePreview()
    }

    fun selectItem(id: String) {
        _state.update { it.copy(selectedId = id) }
        regeneratePreview()
    }

    fun addItem(name: String, rawUrl: String, copies: Int) {
        val normalized = runCatching { QrBadgeEngine.normalizeQrUrl(rawUrl) }
            .onFailure { emitToast(it.message ?: "Invalid URL") }
            .getOrNull() ?: return
        val item = QrItem(name = name.trim(), url = normalized, copies = copies.coerceIn(1, 100))
        _state.update { s ->
            val updated = s.items + item
            s.copy(
                items = updated,
                selectedId = item.id,
                gridMetrics = A4PdfEngine.computeGrid(updated, s.style.diameterMm, s.layout),
            )
        }
        regeneratePreview()
        emitToast("Added '${item.name.ifBlank { item.url }}'")
    }

    fun updateItem(id: String, name: String, rawUrl: String, copies: Int) {
        val normalized = runCatching { QrBadgeEngine.normalizeQrUrl(rawUrl) }
            .onFailure { emitToast(it.message ?: "Invalid URL") }
            .getOrNull() ?: return
        _state.update { s ->
            val updated = s.items.map {
                if (it.id == id) it.copy(name = name.trim(), url = normalized, copies = copies.coerceIn(1, 100)) else it
            }
            s.copy(
                items = updated,
                gridMetrics = A4PdfEngine.computeGrid(updated, s.style.diameterMm, s.layout),
            )
        }
        regeneratePreview()
        emitToast("Updated '${name.trim().ifBlank { normalized }}'")
    }

    fun adjustCopies(id: String, delta: Int) {
        _state.update { s ->
            val updated = s.items.map {
                if (it.id == id) it.copy(copies = (it.copies + delta).coerceIn(1, 100)) else it
            }
            s.copy(
                items = updated,
                gridMetrics = A4PdfEngine.computeGrid(updated, s.style.diameterMm, s.layout),
            )
        }
    }

    fun removeItem(id: String) {
        _state.update { s ->
            val updated = s.items.filterNot { it.id == id }
            val nextSel = if (s.selectedId == id) updated.firstOrNull()?.id.orEmpty() else s.selectedId
            s.copy(
                items = updated,
                selectedId = nextSel,
                gridMetrics = A4PdfEngine.computeGrid(updated, s.style.diameterMm, s.layout),
            )
        }
        regeneratePreview()
    }

    fun clearQueue() {
        _state.update { s ->
            s.copy(
                items = emptyList(),
                selectedId = "",
                gridMetrics = A4PdfEngine.computeGrid(emptyList(), s.style.diameterMm, s.layout),
            )
        }
        regeneratePreview()
        emitToast("Queue cleared")
    }

    fun loadDefaultCats() {
        val cats = EcoFriendsDefaults.defaultCats()
        _state.update { s ->
            s.copy(
                items = cats,
                selectedId = cats.first().id,
                gridMetrics = A4PdfEngine.computeGrid(cats, s.style.diameterMm, s.layout),
            )
        }
        regeneratePreview()
        emitToast("Loaded ${cats.size} EcoFriends cats")
    }

    fun fetchFromSite(species: String) {
        viewModelScope.launch {
            _state.update { it.copy(isBusy = true, busyLabel = "Fetching from EcoFriends...") }
            runCatching { EcoFriendsScraper.fetchAnimals(species) }
                .onSuccess { fetched ->
                    if (fetched.isEmpty()) {
                        emitToast("No matching animals found on site")
                    } else {
                        _state.update { s ->
                            s.copy(
                                items = fetched,
                                selectedId = fetched.first().id,
                                gridMetrics = A4PdfEngine.computeGrid(fetched, s.style.diameterMm, s.layout),
                            )
                        }
                        regeneratePreview()
                        emitToast("Fetched ${fetched.size} profile(s)")
                    }
                }
                .onFailure { err ->
                    emitToast("Fetch failed: ${err.message ?: "Check internet"}")
                }
            _state.update { it.copy(isBusy = false, busyLabel = "") }
        }
    }

    fun updateStyle(transform: (BadgeStyle) -> BadgeStyle) {
        _state.update { s ->
            val nextStyle = transform(s.style)
            s.copy(
                style = nextStyle,
                gridMetrics = A4PdfEngine.computeGrid(s.items, nextStyle.diameterMm, s.layout),
            )
        }
        regeneratePreview()
    }

    fun updateLayout(transform: (SheetLayout) -> SheetLayout) {
        _state.update { s ->
            val nextLayout = transform(s.layout)
            s.copy(
                layout = nextLayout,
                gridMetrics = A4PdfEngine.computeGrid(s.items, s.style.diameterMm, nextLayout),
            )
        }
    }

    fun setCustomLogo(uri: Uri) {
        viewModelScope.launch {
            val loaded = withContext(Dispatchers.IO) {
                runCatching {
                    getApplication<Application>().contentResolver.openInputStream(uri)?.use { stream ->
                        BitmapFactory.decodeStream(stream)
                    }
                }.getOrNull()
            }
            if (loaded == null) {
                emitToast("Could not load selected image")
                return@launch
            }
            val label = uri.lastPathSegment?.substringAfterLast('/')?.take(26) ?: "custom_logo"
            _state.update { s ->
                s.copy(
                    logoBitmap = loaded,
                    logoName = label,
                    style = s.style.copy(useLogo = true),
                )
            }
            regeneratePreview()
            emitToast("Center logo updated")
        }
    }

    fun resetDefaultLogo() {
        val defaultLogo = BitmapFactory.decodeResource(getApplication<Application>().resources, R.drawable.ecofriends_logo)
        _state.update { s ->
            s.copy(
                logoBitmap = defaultLogo,
                logoName = "ecofriends_logo.png",
                style = s.style.copy(useLogo = true),
            )
        }
        regeneratePreview()
        emitToast("Reset to EcoFriends logo")
    }

    fun exportA4Pdf(shareAfter: Boolean) {
        val current = _state.value
        if (current.items.isEmpty()) {
            emitToast("Queue is empty — add at least one QR tag")
            return
        }
        viewModelScope.launch {
            _state.update { it.copy(isBusy = true, busyLabel = "Building A4 PDF...") }
            runCatching {
                ExportManager.exportA4Pdf(
                    context = getApplication(),
                    items = current.items,
                    style = current.style,
                    layout = current.layout,
                    logoBitmap = current.logoBitmap,
                )
            }.onSuccess { saved ->
                _state.update { it.copy(lastExport = saved) }
                emitToast("Saved PDF (${saved.details})")
                if (shareAfter) _events.emit(StudioEvent.ShareReady(saved, openDirectly = false))
            }.onFailure { err ->
                emitToast("PDF export failed: ${err.message}")
            }
            _state.update { it.copy(isBusy = false, busyLabel = "") }
        }
    }

    fun exportCurrentPng(shareAfter: Boolean) {
        val current = _state.value
        val item = current.selectedItem
        viewModelScope.launch {
            _state.update { it.copy(isBusy = true, busyLabel = "Rendering 600 DPI PNG...") }
            runCatching {
                ExportManager.exportSinglePng(
                    context = getApplication(),
                    item = item,
                    style = current.style,
                    logoBitmap = current.logoBitmap,
                )
            }.onSuccess { saved ->
                _state.update { it.copy(lastExport = saved) }
                emitToast("Saved ${saved.displayLocation}")
                if (shareAfter) _events.emit(StudioEvent.ShareReady(saved, openDirectly = false))
            }.onFailure { err ->
                emitToast("PNG export failed: ${err.message}")
            }
            _state.update { it.copy(isBusy = false, busyLabel = "") }
        }
    }

    fun exportAllPngs() {
        val current = _state.value
        if (current.items.isEmpty()) {
            emitToast("Queue is empty")
            return
        }
        viewModelScope.launch {
            _state.update { it.copy(isBusy = true, busyLabel = "Exporting ${current.items.size} PNGs...") }
            runCatching {
                ExportManager.exportAllPngs(
                    context = getApplication(),
                    items = current.items,
                    style = current.style,
                    logoBitmap = current.logoBitmap,
                )
            }.onSuccess { list ->
                _state.update { it.copy(lastExport = list.lastOrNull()) }
                emitToast("Saved ${list.size} 600 DPI PNG(s) to Pictures/EcoFriendsQR")
            }.onFailure { err ->
                emitToast("Batch PNG export failed: ${err.message}")
            }
            _state.update { it.copy(isBusy = false, busyLabel = "") }
        }
    }

    private fun regeneratePreview() {
        previewJob?.cancel()
        val snap = _state.value
        val item = snap.selectedItem
        previewJob = viewModelScope.launch {
            val bmp = withContext(Dispatchers.Default) {
                QrBadgeEngine.renderCircularBadge(
                    url = item.url,
                    label = item.name,
                    style = snap.style,
                    dpi = 450,
                    logoBitmap = snap.logoBitmap,
                    transparentOutside = true,
                )
            }
            _state.update { it.copy(previewBitmap = bmp) }
        }
    }

    private fun emitToast(msg: String) {
        viewModelScope.launch { _events.emit(StudioEvent.ToastMessage(msg)) }
    }
}
