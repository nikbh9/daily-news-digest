import xml.etree.ElementTree as ET
from urllib.request import urlopen, Request
from difflib import SequenceMatcher
import datetime
import html
import re

FEEDS = [
    {"name": "The Tribune", "url": "https://publish.tribuneindia.com/state/punjab/feed/", "lang": "en"},
    {"name": "The Economic Times", "url": "https://economictimes.indiatimes.com/rssfeedstopstories.cms", "lang": "en"},
    {"name": "NDTV", "url": "https://feeds.feedburner.com/ndtvnews-top-stories", "lang": "en"},
    {"name": "Hindustan Times", "url": "https://www.hindustantimes.com/feeds/rss/topnews/rssfeed.xml", "lang": "en"},
    {"name": "Times of India", "url": "https://timesofindia.indiatimes.com/rssfeedstopstories.cms", "lang": "en"},
    {"name": "Daily Ajit (ਰੋਜ਼ਾਨਾ ਅਜੀਤ)", "url": "[suspicious link removed]", "lang": "pa"}
]

def clean_text(raw_html):
    if not raw_html:
        return ""
    cleanr = re.compile('<.*?>')
    cleantext = re.sub(cleanr, '', raw_html)
    return html.unescape(cleantext).strip()

def get_clean_url(item):
    guid = item.findtext('guid')
    link = item.findtext('link')
    
    url = link if (link and link.strip().startswith('http')) else guid
    if not url:
        return '#'
    
    url = url.strip().replace('\n', '').replace('\r', '').replace('\t', '')
    if '?' in url and 'utm_' in url:
        url = url.split('?')[0]
        
    if 'publish.tribuneindia.com' in url:
        url = url.replace('publish.tribuneindia.com', 'www.tribuneindia.com')
        
    return url

def extract_image_url(item, raw_desc):
    media_ns = {'media': '[suspicious link removed]'}
    media_content = item.find('media:content', media_ns)
    if media_content is not None and 'url' in media_content.attrib:
        return media_content.attrib['url']
        
    media_thumb = item.find('media:thumbnail', media_ns)
    if media_thumb is not None and 'url' in media_thumb.attrib:
        return media_thumb.attrib['url']
    
    enclosure = item.find('enclosure')
    if enclosure is not None and enclosure.attrib.get('type', '').startswith('image'):
        return enclosure.attrib.get('url')
    
    if raw_desc:
        img_match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', raw_desc, re.IGNORECASE)
        if img_match:
            return img_match.group(1)
            
    return None

def is_duplicate(headline, existing_headlines, threshold=0.68):
    headline_clean = re.sub(r'[^\w\s]', '', headline.lower())
    for existing in existing_headlines:
        existing_clean = re.sub(r'[^\w\s]', '', existing.lower())
        if SequenceMatcher(None, headline_clean, existing_clean).ratio() >= threshold:
            return True
    return False

all_articles = []
seen_english_headlines = []

for feed in FEEDS:
    try:
        req = Request(feed["url"], headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        with urlopen(req, timeout=12) as response:
            xml_data = response.read()
            root = ET.fromstring(xml_data)
            
            items = root.findall('.//item')[:6]
            for item in items:
                title = clean_text(item.findtext('title'))
                link = get_clean_url(item)
                raw_desc = item.findtext('description') or ""
                desc = clean_text(raw_desc)
                image_url = extract_image_url(item, raw_desc)
                
                if len(desc) > 220:
                    desc = desc[:217] + "..."
                
                if feed["lang"] == "en":
                    if is_duplicate(title, seen_english_headlines):
                        continue
                    seen_english_headlines.append(title)
                
                all_articles.append({
                    "source": feed["name"],
                    "title": title,
                    "link": link,
                    "desc": desc,
                    "image": image_url,
                    "lang": feed["lang"]
                })
    except Exception as e:
        print(f"Error fetching {feed['name']}: {e}")

today_str = datetime.datetime.now().strftime("%A, %B %d, %Y • 5:00 AM IST")

html_header = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Daily Morning News Digest</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #0b0f19;
            --card-bg: #151c2c;
            --border: rgba(255, 255, 255, 0.08);
            --text-primary: #f1f5f9;
            --text-secondary: #94a3b8;
            --accent: #38bdf8;
            --badge-pa-bg: rgba(168, 85, 247, 0.18);
            --badge-pa-txt: #c084fc;
            --badge-en-bg: rgba(34, 197, 94, 0.15);
            --badge-en-txt: #4ade80;
        }
        * { box-sizing: border-box; }
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background-color: var(--bg);
            color: var(--text-primary);
            margin: 0;
            padding: 16px;
            max-width: 620px;
            margin-left: auto;
            margin-right: auto;
            -webkit-font-smoothing: antialiased;
        }
        header {
            border-bottom: 1px solid var(--border);
            padding-bottom: 14px;
            margin-bottom: 20px;
        }
        h1 {
            font-size: 1.45rem;
            font-weight: 700;
            margin: 0 0 6px 0;
            color: #ffffff;
            letter-spacing: -0.02em;
        }
        .date {
            font-size: 0.82rem;
            color: var(--text-secondary);
            font-weight: 500;
        }
        .article {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 16px 18px;
            margin-bottom: 14px;
            overflow: hidden;
            transition: transform 0.15s ease, border-color 0.15s ease;
        }
        .article:active {
            transform: scale(0.99);
            border-color: rgba(56, 189, 248, 0.4);
        }
        .meta {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 0.78rem;
            margin-bottom: 10px;
        }
        .source {
            font-weight: 600;
            color: var(--accent);
            letter-spacing: -0.01em;
        }
        .badge {
            padding: 3px 8px;
            border-radius: 20px;
            font-size: 0.65rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }
        .badge-pa {
            background: var(--badge-pa-bg);
            color: var(--badge-pa-txt);
            border: 1px solid rgba(168, 85, 247, 0.3);
        }
        .badge-en {
            background: var(--badge-en-bg);
            color: var(--badge-en-txt);
            border: 1px solid rgba(34, 197, 94, 0.3);
        }
        .img-container {
            width: 100%;
            height: 180px;
            border-radius: 10px;
            overflow: hidden;
            margin-bottom: 12px;
            background-color: #0f172a;
        }
        .img-container img {
            width: 100%;
            height: 100%;
            object-fit: cover;
        }
        .title {
            font-size: 1.05rem;
            font-weight: 600;
            margin: 0 0 8px 0;
            line-height: 1.4;
            letter-spacing: -0.01em;
        }
        .title a {
            color: #f8fafc;
            text-decoration: none;
        }
        .title a:hover {
            color: var(--accent);
        }
        .desc {
            font-size: 0.88rem;
            color: var(--text-secondary);
            line-height: 1.5;
            margin: 0;
            font-weight: 400;
        }
    </style>
</head>
<body>
    <header>
        <h1>🌅 Daily News Digest</h1>
        <div class="date">""" + today_str + """</div>
    </header>
    <main>
"""

html_articles = ""
for art in all_articles:
    badge_cls = "badge-pa" if art["lang"] == "pa" else "badge-en"
    lang_label = "PUNJABI" if art["lang"] == "pa" else "ENGLISH"
    
    src = art['source']
    lnk = art['link']
    ttl = art['title']
    dsc = art['desc']
    img = art['image']
    
    img_html = f'<div class="img-container"><img src="{img}" alt="Article image" loading="lazy"></div>' if img else ''
    
    html_articles += f"""
        <article class="article">
            <div class="meta">
                <span class="source">{src}</span>
                <span class="badge {badge_cls}">{lang_label}</span>
            </div>
            {img_html}
            <h2 class="title"><a href="{lnk}" target="_blank" rel="noopener noreferrer">{ttl}</a></h2>
            <p class="desc">{dsc}</p>
        </article>
    """

html_footer = """
    </main>
</body>
</html>
"""

full_html = html_header + html_articles + html_footer

with open("index.html", "w", encoding="utf-8") as f:
    f.write(full_html)

print("Digest generated successfully!")
