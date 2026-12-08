import datetime
from difflib import SequenceMatcher
import html
import re
from typing import Dict, List, Optional
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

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


def clean_text(raw_html: Optional[str]) -> str:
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
    headline: str, existing_normalized: List[str], threshold: float = 0.68
) -> bool:
    candidate = normalize_headline(headline)
    if not candidate:
        return True
    return any(
        SequenceMatcher(None, candidate, existing).ratio() >= threshold
        for existing in existing_normalized
    )


def fetch_articles() -> List[Dict[str, str]]:
    all_articles: List[Dict[str, str]] = []
    seen_english_normalized: List[str] = []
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
                    if is_duplicate(title, seen_english_normalized):
                        continue
                    seen_english_normalized.append(normalize_headline(title))

                all_articles.append(
                    {
                        "source": feed["name"],
                        "title": title,
                        "link": link,
                        "desc": desc,
                        "lang": feed["lang"],
                    }
                )
        except Exception as exc:
            print(f"Error fetching {feed['name']}: {exc}")

    return all_articles


def build_html(articles: List[Dict[str, str]], timestamp_str: str) -> str:
    article_blocks: List[str] = []
    for art in articles:
        is_hi = art["lang"] == "hi"
        badge_cls = "badge-hi" if is_hi else "badge-en"
        lang_label = "HINDI" if is_hi else "ENGLISH"

        src = html.escape(art["source"])
        lnk = html.escape(art["link"], quote=True)
        ttl = html.escape(art["title"])
        dsc = html.escape(art["desc"])

        article_blocks.append(
            f"""      <article class="card">
        <div class="meta">
          <span class="source">{src}</span>
          <span class="badge {badge_cls}">{lang_label}</span>
        </div>
        <h2><a href="{lnk}" target="_blank" rel="noopener noreferrer">{ttl}</a></h2>
        <p>{dsc}</p>
      </article>"""
        )

    articles_html = (
        "\n".join(article_blocks)
        if article_blocks
        else "<p>No articles fetched today.</p>"
    )
    safe_date = html.escape(timestamp_str)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Daily News Digest</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet" />
  <style>
    body {{ font-family: 'Inter', system-ui, sans-serif; max-width: 860px; margin: 2rem auto; padding: 0 1rem; line-height: 1.5; color: #1f2937; }}
    header {{ margin-bottom: 2rem; border-bottom: 1px solid #e5e7eb; padding-bottom: 1rem; }}
    .date {{ color: #6b7280; font-size: 0.9rem; }}
    .card {{ border: 1px solid #e5e7eb; border-radius: 8px; padding: 1rem 1.25rem; margin-bottom: 1rem; }}
    .meta {{ display: flex; gap: 0.5rem; align-items: center; font-size: 0.8rem; margin-bottom: 0.4rem; }}
    .source {{ font-weight: 600; color: #374151; }}
    .badge {{ padding: 0.15rem 0.5rem; border-radius: 999px; font-weight: 600; }}
    .badge-en {{ background: #dbeafe; color: #1d4ed8; }}
    .badge-hi {{ background: #fef3c7; color: #b45309; }}
    h2 {{ font-size: 1.1rem; margin: 0.25rem 0 0.5rem; }}
    h2 a {{ color: inherit; text-decoration: none; }}
    h2 a:hover {{ text-decoration: underline; }}
    p {{ margin: 0; color: #4b5563; font-size: 0.95rem; }}
  </style>
</head>
<body>
  <header>
    <h1>🌅 Daily News Digest</h1>
    <div class="date">{safe_date}</div>
  </header>
  <main>
{articles_html}
  </main>
</body>
</html>
"""


def main() -> None:
    ist_now = datetime.datetime.now(ZoneInfo("Asia/Kolkata"))
    today_str = ist_now.strftime("%A, %B %d, %Y • %I:%M %p IST")
    articles = fetch_articles()
    page_html = build_html(articles, today_str)
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(page_html)
    print(f"Digest generated successfully with {len(articles)} articles.")


if __name__ == "__main__":
    main()
