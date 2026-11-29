package org.bracu.ecofriends.qr.engine

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.bracu.ecofriends.qr.model.EcoFriendsDefaults
import org.bracu.ecofriends.qr.model.QrItem
import java.net.HttpURLConnection
import java.net.URL

object EcoFriendsScraper {
    private val ANCHOR_REGEX = Regex(
        """<a\b[^>]*href="(/animals/[^"]+)"[^>]*>(.*?)</a>""",
        setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE),
    )
    private val H3_REGEX = Regex("""<h3[^>]*>(.*?)</h3>""", setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE))
    private val P_REGEX = Regex("""<p[^>]*>(.*?)</p>""", setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE))
    private val TAG_STRIP = Regex("""<[^>]+>""")

    suspend fun fetchAnimals(speciesFilter: String? = "cat"): List<QrItem> = withContext(Dispatchers.IO) {
        val conn = (URL(EcoFriendsDefaults.SITE_URL).openConnection() as HttpURLConnection).apply {
            connectTimeout = 15_000
            readTimeout = 15_000
            requestMethod = "GET"
            setRequestProperty("User-Agent", "EcoFriendsQR-Android/1.0")
        }
        try {
            val code = conn.responseCode
            if (code !in 200..299) {
                throw IllegalStateException("HTTP $code from EcoFriends website")
            }
            val html = conn.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
            parseAnimalLinks(html, speciesFilter)
        } finally {
            conn.disconnect()
        }
    }

    internal fun parseAnimalLinks(html: String, speciesFilter: String?): List<QrItem> {
        val results = mutableListOf<QrItem>()
        val seen = HashSet<String>()

        for (match in ANCHOR_REGEX.findAll(html)) {
            val rawHref = match.groupValues[1].trim()
            if (rawHref.isEmpty() || rawHref == "/animals/animal-name") continue

            val inner = match.groupValues[2]
            val name = H3_REGEX.find(inner)?.groupValues?.get(1)
                ?.let { TAG_STRIP.replace(it, "").trim() }
                ?.takeIf { it.isNotEmpty() }
                ?: rawHref.substringAfterLast('/')

            val meta = P_REGEX.find(inner)?.groupValues?.get(1)
                ?.let { TAG_STRIP.replace(it, " ").trim() }
                .orEmpty()
            val speciesWord = meta.substringBefore('·').trim().lowercase()

            if (!speciesFilter.isNullOrBlank() && !speciesFilter.equals("all", ignoreCase = true)) {
                if (speciesWord.isNotEmpty() && speciesWord != speciesFilter.lowercase()) continue
            }

            val fullUrl = QrBadgeEngine.normalizeQrUrl(
                "${EcoFriendsDefaults.SITE_URL.trimEnd('/')}$rawHref",
            )
            if (seen.add(fullUrl)) {
                results += QrItem(name = name, url = fullUrl, copies = 1)
            }
        }
        return results
    }
}
