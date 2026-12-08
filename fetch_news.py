import datetime
from difflib import SequenceMatcher
import html
import re
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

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
    # Replace with a valid RSS URL if available, or remove this entry:
    # {"name": "Punjab Kesari", "url": "https://...", "lang": "hi"},
]

HTML_TAG_RE = re.compile(r"<.*?>")
NON_WORD_RE = re.compile(r"[^\w\s]")


def clean_text(raw_html):
    if not raw_html:
        return ""
    text_only = re.sub(HTML_TAG_RE, "", raw_html)
    return html.unescape(text_only).strip()


def get_clean_url(item):
    guid = item.findtext("guid")
    link = item.findtext("link")
    url = guid if (guid and guid.strip().startswith("http")) else link
    if not url:
        return "#"
    url = url.strip().replace("\n", "").replace("\r", "").replace("\t", "")
    if "?" in url and "utm_" in url:
        url = url.split("?")[0]
    return url or "#"


def is_duplicate(headline, existing_headlines, threshold=0.68):
    headline_clean = re.sub(NON_WORD_RE, "", headline.lower()).strip()
    if not headline_clean:
        return False
    for existing in existing_headlines:
        existing_clean = re.sub(NON_WORD_RE, "", existing.lower()).strip()
        if existing_clean and SequenceMatcher(None, headline_clean, existing_clean).ratio() >= threshold:
            return True
    return False


def main():
    all_articles = []
    seen_english_headlines = []

    for feed in FEEDS:
        try:
            req = Request(
                feed["url"],
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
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
                    desc = desc[:217] + "..."

                if feed["lang"] == "en":
                    if is_duplicate(title, seen_english_headlines):
                        continue
                    seen_english_headlines.append(title)

                all_articles.append(
                    {
                        "source": feed["name"],
                        "title": title,
                        "link": link,
                        "desc": desc,
                        "lang": feed["lang"],
                    }
                )
        except Exception as e:
            print(f"Error fetching {feed['name']}: {e}")

    ist_now = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    today_str = ist_now.strftime("%A, %B %d, %Y • %I:%M %p IST")

    html_parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Daily News Digest</title>",
        "</head>",
        "<body>",
        "<header>",
        "<h1>Daily News Digest</h1>",
        f"<div>{html.escape(today_str)}</div>",
        "</header>",
        "<main>",
    ]

    for art in all_articles:
        badge_cls = "badge-hi" if art["lang"] == "hi" else "badge-en"
        lang_label = "HINDI" if art["lang"] == "hi" else "ENGLISH"
        src = html.escape(art["source"])
        lnk = html.escape(art["link"], quote=True)
        ttl = html.escape(art["title"])
        dsc = html.escape(art["desc"])

        html_parts.append(
            f"""<article>
  <div class="{badge_cls}">
    <span>{src}</span>
    <span>{lang_label}</span>
  </div>
  <h2><a href="{lnk}" rel="noopener noreferrer">{ttl}</a></h2>
  <p>{dsc}</p>
</article>"""
        )

    html_parts.extend(["</main>", "</body>", "</html>"])

    with open("index.html", "w", encoding="utf-8") as f:
        f.write("\n".join(html_parts))

    print(f"Digest generated successfully with {len(all_articles)} articles!")


if __name__ == "__main__":
    main()
