package org.bracu.ecofriends.qr

import org.bracu.ecofriends.qr.engine.A4PdfEngine
import org.bracu.ecofriends.qr.engine.QrBadgeEngine
import org.bracu.ecofriends.qr.model.EcoFriendsDefaults
import org.bracu.ecofriends.qr.model.QrItem
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class QrBadgeEngineTest {
    @Test
    fun normalizeQrUrl_enforcesStrictHttpsAndRemovesSpacesNewlines() {
        assertEquals("https://vercel.app", QrBadgeEngine.normalizeQrUrl("vercel.app"))
        assertEquals(
            "https://vercel.app/animals/Macho%20Man",
            QrBadgeEngine.normalizeQrUrl("  HTTPS://Vercel.App/animals/Macho Man\n\t "),
        )
        assertEquals(
            "https://bracu-ecofriends.vercel.app/animals/Macho%20Man",
            QrBadgeEngine.normalizeQrUrl("https://bracu-ecofriends.vercel.app/animals/Macho%20Man\r\n"),
        )
    }

    @Test
    fun encodeQrMatrix_succeedsForAllDefaultCats() {
        for (cat in EcoFriendsDefaults.defaultCats()) {
            val (matrix, payload) = QrBadgeEngine.encodeQrMatrix(cat.url)
            assertTrue("Payload must start with https://", payload.startsWith("https://"))
            assertFalse("Payload must not contain spaces", payload.contains(' '))
            assertFalse("Payload must not contain newlines", payload.contains('\n'))
            assertTrue("QR matrix width should be >= 21", matrix.width >= 21)
        }
    }

    @Test
    fun computeGrid_matchesA4FourBySixAt35mm() {
        val cats = EcoFriendsDefaults.defaultCats()
        val m = A4PdfEngine.computeGrid(cats, 35.0f)
        assertEquals(4, m.cols)
        assertEquals(6, m.rows)
        assertEquals(5, m.totalTags)
        assertEquals(1, m.totalPages)

        val multi = A4PdfEngine.computeGrid(
            listOf(QrItem(name = "Bagha", url = "https://bracu-ecofriends.vercel.app/animals/Bagha", copies = 25)),
            35.0f,
        )
        assertEquals(25, multi.totalTags)
        assertEquals(2, multi.totalPages)
    }
}
