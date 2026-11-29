package org.bracu.ecofriends.qr.model

import java.util.UUID

enum class LogoShape(val label: String) {
    ROUNDED("Rounded"),
    CIRCLE("Circle"),
    SQUARE("Square"),
}

data class QrItem(
    val id: String = UUID.randomUUID().toString(),
    val name: String,
    val url: String,
    val copies: Int = 1,
) {
    fun normalizedCopies(): Int = copies.coerceAtLeast(1)
}

data class BadgeStyle(
    val diameterMm: Float = 35.0f,
    val useLogo: Boolean = true,
    val logoScale: Float = 0.22f,
    val logoShape: LogoShape = LogoShape.ROUNDED,
    val showLabel: Boolean = true,
    val drawOuterRing: Boolean = true,
)

data class SheetLayout(
    val pageWidthMm: Float = 210.0f,
    val pageHeightMm: Float = 297.0f,
    val marginXMm: Float = 15.0f,
    val marginTopMm: Float = 20.0f,
    val marginBottomMm: Float = 15.0f,
    val gapMm: Float = 8.0f,
    val drawCutGuide: Boolean = true,
    val showHeader: Boolean = true,
    val headerText: String = "EcoFriends QR Tags",
)

object EcoFriendsDefaults {
    const val SITE_URL = "https://bracu-ecofriends.vercel.app/"

    fun defaultCats(): List<QrItem> = listOf(
        QrItem(
            id = "cat-bagha",
            name = "Bagha",
            url = "https://bracu-ecofriends.vercel.app/animals/Bagha",
            copies = 1,
        ),
        QrItem(
            id = "cat-belle",
            name = "Belle",
            url = "https://bracu-ecofriends.vercel.app/animals/Belle",
            copies = 1,
        ),
        QrItem(
            id = "cat-bhombol",
            name = "Bhombol",
            url = "https://bracu-ecofriends.vercel.app/animals/Bhombol",
            copies = 1,
        ),
        QrItem(
            id = "cat-macho-man",
            name = "Macho Man",
            url = "https://bracu-ecofriends.vercel.app/animals/Macho%20Man",
            copies = 1,
        ),
        QrItem(
            id = "cat-oranjee-boi",
            name = "Oranjee Boi",
            url = "https://bracu-ecofriends.vercel.app/animals/Raz",
            copies = 1,
        ),
    )
}
