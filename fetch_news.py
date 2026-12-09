import datetime
from difflib import SequenceMatcher
import html
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

MEDIA_NS = {"media": "http://search.yahoo.com/mrss/"}
TAG_RE = re.compile(r"<[^>]+>")
IMG_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.IGNORECASE)

FEEDS = [
    {"name": "The Tribune", "url": "https://publish.tribuneindia.com/state/punjab/feed/", "lang": "en"},
    {"name": "NDTV", "url": "https://feeds.feedburner.com/ndtvnews-top-stories", "lang": "en"},
    {"name": "Hindustan Times", "url": "https://www.hindustantimes.com/feeds/rss/topnews/rssfeed.xml", "lang": "en"},
    {"name": "Times of India", "url": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms", "lang": "en"},
    # Replace with the actual Daily Ajit RSS feed URL:
    {"name": "Daily Ajit (ਰੋਜ਼ਾਨਾ ਅਜੀਤ)", "url": "https://example.com/ajit-rss.xml", "lang": "pa"},
]


def clean_text(raw_html):
    """Unescape HTML entities, strip tags, and normalize whitespace."""
    if not raw_html:
        return ""
    unescaped = html.unescape(raw_html)
    without_tags = TAG_RE.sub(" ", unescaped)
    return re.sub(r"\s+", " ", without_tags).strip()


def get_clean_url(item):
    """Extract canonical article URL and strip utm_* tracking parameters."""
    guid = (item.findtext("guid") or "").strip()
    link = (item.findtext("link") or "").strip()
    url = guid if guid.startswith(("http://", "https://")) else link
    if not url:
        return "#"

    url = re.sub(r"[\r\n\t]+", "", url).strip()
    parts = urlsplit(url)
    filtered_query = [
        (k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith("utm_")
    ]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(filtered_query), parts.fragment))


def extract_image_url(item, raw_desc):
    """Extract thumbnail photo from RSS media tags, enclosures, or description HTML."""
    for tag in ("media:content", "media:thumbnail"):
        el = item.find(tag, MEDIA_NS)
        if el is not None and el.attrib.get("url"):
            return el.attrib["url"].strip()

    enclosure = item.find("enclosure")
    if enclosure is not None and enclosure.attrib.get("type", "").startswith("image/"):
        if enclosure.attrib.get("url"):
            return enclosure.attrib["url"].strip()

    if raw_desc:
        match = IMG_RE.search(html.unescape(raw_desc))
        if match:
            return match.group(1).strip()

    return None


def fetch_feed_xml(url, timeout=15):
    """Fetch RSS XML with a standard browser-like User-Agent and timeout."""
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; NewsAggregatorBot/1.0; +https://github.com)"
        },
    )
    with urlopen(req, timeout=timeout) as resp:
        return resp.read()
