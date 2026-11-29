package org.bracu.ecofriends.qr.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.Add
import androidx.compose.material.icons.outlined.DeleteOutline
import androidx.compose.material.icons.outlined.Edit
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.bracu.ecofriends.qr.model.QrItem
import org.bracu.ecofriends.qr.ui.StudioUiState
import org.bracu.ecofriends.qr.ui.components.DarkCard
import org.bracu.ecofriends.qr.ui.components.TouchStepper
import org.bracu.ecofriends.qr.ui.theme.AccentBlue
import org.bracu.ecofriends.qr.ui.theme.BgApp
import org.bracu.ecofriends.qr.ui.theme.BgCard
import org.bracu.ecofriends.qr.ui.theme.BorderSubtle
import org.bracu.ecofriends.qr.ui.theme.BtnSecondary
import org.bracu.ecofriends.qr.ui.theme.DangerRed
import org.bracu.ecofriends.qr.ui.theme.TextMuted
import org.bracu.ecofriends.qr.ui.theme.TextPrimary

@Composable
fun QueueScreen(
    state: StudioUiState,
    onSelectAndPreview: (String) -> Unit,
    onAddTag: () -> Unit,
    onEditTag: (QrItem) -> Unit,
    onAdjustCopies: (String, Int) -> Unit,
    onRemoveTag: (String) -> Unit,
    onFetchCats: () -> Unit,
    onFetchAll: () -> Unit,
    onLoadDefaults: () -> Unit,
    onClearAll: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Scaffold(
        modifier = modifier.fillMaxSize(),
        containerColor = BgApp,
        floatingActionButton = {
            FloatingActionButton(
                onClick = onAddTag,
                containerColor = AccentBlue,
                contentColor = TextPrimary,
            ) {
                Icon(imageVector = Icons.Outlined.Add, contentDescription = "Add Tag")
            }
        },
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(horizontal = 14.dp, vertical = 10.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = "PRINT QUEUE",
                    color = TextMuted,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold,
                    letterSpacing = 0.8.sp,
                )
                val m = state.gridMetrics
                Box(
                    modifier = Modifier
                        .clip(RoundedCornerShape(12.dp))
                        .background(BgCard)
                        .border(1.dp, BorderSubtle, RoundedCornerShape(12.dp))
                        .padding(horizontal = 10.dp, vertical = 4.dp),
                ) {
                    Text(
                        text = "${m.totalTags} tag(s) · ${m.totalPages} A4 page(s)",
                        color = TextMuted,
                        fontSize = 11.sp,
                    )
                }
            }

            Spacer(modifier = Modifier.height(10.dp))

            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .horizontalScroll(rememberScrollState()),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                QueueActionPill("Fetch Cats", onFetchCats)
                QueueActionPill("Fetch All", onFetchAll)
                QueueActionPill("Defaults", onLoadDefaults)
                QueueActionPill("Clear", onClearAll, isDanger = true)
            }

            Spacer(modifier = Modifier.height(12.dp))

            if (state.items.isEmpty()) {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .padding(bottom = 56.dp),
                    contentAlignment = Alignment.Center,
                ) {
                    Text(
                        text = "Queue is empty. Tap + to add a QR tag or Fetch Cats.",
                        color = TextMuted,
                        fontSize = 13.sp,
                    )
                }
            } else {
                LazyColumn(
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                    contentPadding = PaddingValues(bottom = 84.dp),
                ) {
                    items(state.items, key = { it.id }) { item ->
                        val selected = item.id == state.selectedId
                        DarkCard(
                            modifier = Modifier
                                .border(
                                    width = if (selected) 1.5.dp else 1.dp,
                                    color = if (selected) AccentBlue else BorderSubtle,
                                    shape = RoundedCornerShape(14.dp),
                                )
                                .clickable { onSelectAndPreview(item.id) },
                        ) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(
                                        text = item.name.ifBlank { "Untitled Tag" },
                                        color = TextPrimary,
                                        fontSize = 15.sp,
                                        fontWeight = FontWeight.SemiBold,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                    Spacer(modifier = Modifier.height(2.dp))
                                    Text(
                                        text = item.url,
                                        color = TextMuted,
                                        fontSize = 12.sp,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                    )
                                }
                                IconButton(onClick = { onEditTag(item) }) {
                                    Icon(Icons.Outlined.Edit, contentDescription = "Edit", tint = TextMuted)
                                }
                                IconButton(onClick = { onRemoveTag(item.id) }) {
                                    Icon(Icons.Outlined.DeleteOutline, contentDescription = "Remove", tint = DangerRed)
                                }
                            }

                            Spacer(modifier = Modifier.height(8.dp))
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.SpaceBetween,
                            ) {
                                Text(
                                    text = if (selected) "Selected in Studio" else "Tap card to preview",
                                    color = if (selected) AccentBlue else TextMuted,
                                    fontSize = 11.sp,
                                    fontWeight = if (selected) FontWeight.Medium else FontWeight.Normal,
                                )
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Text(text = "Copies", color = TextMuted, fontSize = 12.sp)
                                    Spacer(modifier = Modifier.width(8.dp))
                                    TouchStepper(
                                        valueText = item.normalizedCopies().toString(),
                                        onDecrement = { onAdjustCopies(item.id, -1) },
                                        onIncrement = { onAdjustCopies(item.id, 1) },
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun QueueActionPill(text: String, onClick: () -> Unit, isDanger: Boolean = false) {
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(8.dp))
            .background(BtnSecondary)
            .border(1.dp, BorderSubtle, RoundedCornerShape(8.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 8.dp),
    ) {
        Text(
            text = text,
            color = if (isDanger) DangerRed else TextPrimary,
            fontSize = 12.sp,
            fontWeight = FontWeight.Medium,
        )
    }
}
