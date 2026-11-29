"""Live scraper for fetching campus animals from the EcoFriends website."""

from __future__ import annotations

from typing import List, Optional
from urllib.parse import quote, urljoin

import requests
from bs4 import BeautifulSoup

from .config import ECOFRIENDS_URL, QRItem


def _encode_href_path(href: str) -> str:
    """URL-encode path segments cleanly (e.g. spaces -> %20)."""
    parts = href.split("/")
    encoded = [quote(segment, safe="") if segment else "" for segment in parts]
    return "/".join(encoded)


def fetch_ecofriends_animals(
    base_url: str = ECOFRIENDS_URL,
    species_filter: Optional[str] = "cat",
    timeout: int = 15,
) -> List[QRItem]:
    """Fetch animal profiles from the EcoFriends homepage."""
    resp = requests.get(base_url, timeout=timeout)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    items: List[QRItem] = []
    seen_urls = set()

    for anchor in soup.select('a[href^="/animals/"]'):
        href = anchor.get("href", "").strip()
        if not href or href == "/animals/animal-name":
            continue

        title_el = anchor.find("h3")
        meta_el = anchor.find("p")
        name = title_el.get_text(strip=True) if title_el else href.rsplit("/", 1)[-1]
        meta_text = meta_el.get_text(" ", strip=True) if meta_el else ""
        species_word = meta_text.split("·", 1)[0].strip().lower()

        if species_filter and species_filter.lower() != "all":
            if species_word and species_word != species_filter.lower():
                continue

        full_url = urljoin(base_url, _encode_href_path(href))
        if full_url in seen_urls:
            continue
        seen_urls.add(full_url)
        items.append(QRItem(name=name, url=full_url, copies=1))

    return items
