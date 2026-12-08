from difflib import SequenceMatcher
import html
import re
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
import datetime

FEEDS = [
    {
        "name": "The Hindu",
        "url": "https://www.thehindu.com/feeder/default.rss",
        "lang": "en",
    },
    {
        "name": "The Tribune",
        "url": "https://publish.tribuneindia.com/state/punjab/feed/",
        "lang": "en",
    },
    {
        "name": "Times of India",
        "url": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
        "lang": "en",
    },
    {
        "name": "The Indian Express",
        "url": "https://indianexpress.com/print/front-page/feed/",
        "lang": "en",
    },
    {
        "name": "Hindustan Times",
        "url": "https://www.hindustantimes.com/feeds/rss/topnews/rssfeed.xml",
        "lang": "en",
    },
    {
        "name": "The Economic Times",
        "url": "https://economictimes.indiatimes.com/rssfeedstopstories.cms",
        "lang": "en",
    },
    {
        "name": "Punjab Kesari",
        "url": "https://www.punjabkesari.in/rss/news.xml",
        "lang": "hi",
    },
]


def normalize_headline(text: str) -> str:
    return re.sub(r"[^\w\s]", "", text.lower()).strip()


def clean_text(raw_html: str | None) -> str:
    if not raw_html:
        return ""
    no_tags = re.sub(r"<.*?>", "", raw_html, flags=re.DOTALL)
    unescaped = html.unescape(no_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def get_clean_url(item: ET.Element) -> str:
    guid = item.findtext("guid")
    link = item.findtext("link")
    url = guid if (guid and guid.strip().startswith(("http://", "https://"))) else link
    if not url:
        return "#"
    url = re.sub(r"[\n\r\t]", "", url).strip()
    if "?" in url and "utm_" in url:
        url = url.split("?", 1)[0]
    if not url.startswith(("http://", "https://")):
        return "#"
    return url


def is_duplicate(
    headline: str, existing_normalized: list[str], threshold: float = 0.68
) -> bool:
    candidate = normalize_headline(headline)
    if not candidate:
        return True
    return any(
        SequenceMatcher(None, candidate, existing).ratio() >= threshold
        for existing in existing_normalized
    )


def fetch_articles() -> list[dict[str, str]]:
    all_articles: list[dict[str, str]] = []
    seen_english_normalized: list[str] = []
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
    }

    for feed in FEEDS:
        try:
            req = Request(feed["url"], headers=headers)
            with urlopen(req, timeout=12) as response:
                xml_data = response.read()
            root = ET.fromstring(xml_data)
            items = root.findall(".//item")[:6]

            for item in items:
                title = clean_text(item.findtext("title"))
                if not title:
                    continue
                link = get_clean_url(item)
                desc = clean_text(item.findtext("description"))
                if len(desc) > 220:
                    desc = desc[:217].rstrip() + "..."

                if feed["lang"] == "en":
                    if is_duplicate
