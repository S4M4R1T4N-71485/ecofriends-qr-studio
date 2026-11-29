package org.bracu.ecofriends.qr

import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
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
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.FileDownload
import androidx.compose.material.icons.outlined.ListAlt
import androidx.compose.material.icons.outlined.QrCode2
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.viewModel
import org.bracu.ecofriends.qr.engine.ExportManager
import org.bracu.ecofriends.qr.model.QrItem
import org.bracu.ecofriends.qr.ui.QrStudioViewModel
import org.bracu.ecofriends.qr.ui.StudioEvent
import org.bracu.ecofriends.qr.ui.components.SplashIntroOverlay
import org.bracu.ecofriends.qr.ui.components.TagEditorSheet
import org.bracu.ecofriends.qr.ui.screens.ExportScreen
import org.bracu.ecofriends.qr.ui.screens.QueueScreen
import org.bracu.ecofriends.qr.ui.screens.StudioScreen
import org.bracu.ecofriends.qr.ui.theme.AccentBlue
import org.bracu.ecofriends.qr.ui.theme.BgApp
import org.bracu.ecofriends.qr.ui.theme.BgSurface
import org.bracu.ecofriends.qr.ui.theme.BgTopBar
import org.bracu.ecofriends.qr.ui.theme.BorderSubtle
import org.bracu.ecofriends.qr.ui.theme.EcoFriendsQRTheme
import org.bracu.ecofriends.qr.ui.theme.TextMuted
import org.bracu.ecofriends.qr.ui.theme.TextPrimary

private enum class AppTab(val label: String, val icon: ImageVector) {
    STUDIO("Studio", Icons.Outlined.QrCode2),
    QUEUE("Queue", Icons.Outlined.ListAlt),
    EXPORT("Export", Icons.Outlined.FileDownload),
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen()
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(Color.parseColor("#181D2C")),
            navigationBarStyle = SystemBarStyle.dark(Color.parseColor("#0F131D")),
        )
        setContent {
            EcoFriendsQRTheme {
                EcoFriendsApp()
            }
        }
    }
}

@Composable
private fun EcoFriendsApp(vm: QrStudioViewModel = viewModel()) {
    val state by vm.state.collectAsStateWithLifecycle()
    val context = LocalContext.current
    val snackbarHostState = remember { SnackbarHostState() }

    var activeTab by rememberSaveable { mutableStateOf(AppTab.STUDIO) }
    var showIntro by rememberSaveable { mutableStateOf(true) }
    var showAddSheet by remember { mutableStateOf(false) }
    var editingItem by remember { mutableStateOf<QrItem?>(null) }

    val logoPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.PickVisualMedia(),
    ) { uri ->
        if (uri != null) vm.setCustomLogo(uri)
    }

    LaunchedEffect(Unit) {
        vm.events.collect { ev ->
            when (ev) {
                is StudioEvent.ToastMessage -> snackbarHostState.showSnackbar(ev.message)
                is StudioEvent.ShareReady -> {
                    if (ev.openDirectly) {
                        ExportManager.launchViewIntent(context, ev.export.shareUri, ev.export.mimeType)
                    } else {
                        ExportManager.launchShareIntent(context, ev.export.shareUri, ev.export.mimeType, "Share EcoFriends QR")
                    }
                }
            }
        }
    }

    Box(modifier = Modifier.fillMaxSize().background(BgApp)) {
        Scaffold(
            containerColor = BgApp,
            snackbarHost = { SnackbarHost(hostState = snackbarHostState) },
            topBar = {
                Column(modifier = Modifier.fillMaxWidth().background(BgTopBar).statusBarsPadding()) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(54.dp)
                            .padding(horizontal = 14.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Image(
                                painter = painterResource(id = R.drawable.ecofriends_logo),
                                contentDescription = "EcoFriends",
                                modifier = Modifier
                                    .size(28.dp)
                                    .clip(RoundedCornerShape(8.dp)),
                            )
                            Spacer(modifier = Modifier.width(10.dp))
                            Text(
                                text = "EcoFriends",
                                color = TextPrimary,
                                fontSize = 16.sp,
                                fontWeight = FontWeight.SemiBold,
                            )
                            Spacer(modifier = Modifier.width(6.dp))
                            Text(
                                text = "QR Studio",
                                color = TextMuted,
                                fontSize = 13.sp,
                            )
                        }

                        Box(
                            modifier = Modifier
                                .clip(RoundedCornerShape(8.dp))
                                .background(AccentBlue)
                                .clickable(enabled = !state.isBusy) { vm.exportA4Pdf(shareAfter = true) }
                                .padding(horizontal = 12.dp, vertical = 7.dp),
                        ) {
                            Text(
                                text = "Export PDF",
                                color = TextPrimary,
                                fontSize = 12.sp,
                                fontWeight = FontWeight.SemiBold,
                            )
                        }
                    }
                    if (state.isBusy) {
                        LinearProgressIndicator(
                            modifier = Modifier.fillMaxWidth().height(2.dp),
                            color = AccentBlue,
                            trackColor = BorderSubtle,
                        )
                    } else {
                        Box(modifier = Modifier.fillMaxWidth().height(1.dp).background(BorderSubtle))
                    }
                }
            },
            bottomBar = {
                Column {
                    Box(modifier = Modifier.fillMaxWidth().height(1.dp).background(BorderSubtle))
                    NavigationBar(containerColor = BgSurface, tonalElevation = 0.dp) {
                        for (tab in AppTab.entries) {
                            val label = if (tab == AppTab.QUEUE) "Queue (${state.items.size})" else tab.label
                            NavigationBarItem(
                                selected = activeTab == tab,
                                onClick = { activeTab = tab },
                                icon = { Icon(imageVector = tab.icon, contentDescription = tab.label) },
                                label = { Text(text = label, fontSize = 11.sp) },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = AccentBlue,
                                    selectedTextColor = TextPrimary,
                                    unselectedIconColor = TextMuted,
                                    unselectedTextColor = TextMuted,
                                    indicatorColor = AccentBlue.copy(alpha = 0.16f),
                                ),
                            )
                        }
                    }
                }
            },
        ) { innerPadding ->
            Box(modifier = Modifier.fillMaxSize().padding(innerPadding)) {
                when (activeTab) {
                    AppTab.STUDIO -> StudioScreen(
                        state = state,
                        onSelectItem = vm::selectItem,
                        onOpenAddTag = { showAddSheet = true },
                        onPickLogo = {
                            logoPicker.launch(
                                PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly),
                            )
                        },
                        onResetLogo = vm::resetDefaultLogo,
                        onUpdateStyle = vm::updateStyle,
                        onUpdateLayout = vm::updateLayout,
                    )

                    AppTab.QUEUE -> QueueScreen(
                        state = state,
                        onSelectAndPreview = { id ->
                            vm.selectItem(id)
                            activeTab = AppTab.STUDIO
                        },
                        onAddTag = { showAddSheet = true },
                        onEditTag = { item -> editingItem = item },
                        onAdjustCopies = vm::adjustCopies,
                        onRemoveTag = vm::removeItem,
                        onFetchCats = { vm.fetchFromSite("cat") },
                        onFetchAll = { vm.fetchFromSite("all") },
                        onLoadDefaults = vm::loadDefaultCats,
                        onClearAll = vm::clearQueue,
                    )

                    AppTab.EXPORT -> ExportScreen(
                        state = state,
                        onExportSharePdf = { vm.exportA4Pdf(shareAfter = true) },
                        onSavePdfOnly = { vm.exportA4Pdf(shareAfter = false) },
                        onExportShareCurrentPng = { vm.exportCurrentPng(shareAfter = true) },
                        onExportAllPngs = vm::exportAllPngs,
                        onOpenOrShareLast = { export, open ->
                            if (open) {
                                ExportManager.launchViewIntent(context, export.shareUri, export.mimeType)
                            } else {
                                ExportManager.launchShareIntent(context, export.shareUri, export.mimeType, "Share Export")
                            }
                        },
                    )
                }
            }
        }

        if (showAddSheet) {
            TagEditorSheet(
                title = "Add QR Tag",
                initialName = "",
                initialUrl = "https://bracu-ecofriends.vercel.app/animals/",
                initialCopies = 1,
                confirmLabel = "Add to Queue",
                onDismiss = { showAddSheet = false },
                onConfirm = { name, url, copies ->
                    vm.addItem(name, url, copies)
                    showAddSheet = false
                },
            )
        }

        editingItem?.let { target ->
            TagEditorSheet(
                title = "Edit QR Tag",
                initialName = target.name,
                initialUrl = target.url,
                initialCopies = target.normalizedCopies(),
                confirmLabel = "Save Changes",
                onDismiss = { editingItem = null },
                onConfirm = { name, url, copies ->
                    vm.updateItem(target.id, name, url, copies)
                    editingItem = null
                },
            )
        }

        SplashIntroOverlay(
            visible = showIntro,
            onFinished = { showIntro = false },
        )
    }
}
