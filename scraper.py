import re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin

import requests
import pandas as pd
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from config import RSS_URL, NEWS_URL, MAX_ARTICLES, HEADERS
from utils import clean_text, now_iso, log_error


def fetch(url):
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.text


def parse_rss():
    xml = fetch(RSS_URL)
    soup = BeautifulSoup(xml, "xml")
    rows = []

    for item in soup.find_all("item")[:MAX_ARTICLES]:
        tags = [clean_text(c.get_text()) for c in item.find_all("category")]
        rows.append({
            "title": clean_text(item.title.get_text()) if item.title else None,
            "url": clean_text(item.link.get_text()) if item.link else None,
            "publication_date": clean_text(item.pubDate.get_text()) if item.pubDate else None,
            "guid": clean_text(item.guid.get_text()) if item.guid else None,
            "rss_tags": ", ".join([t for t in tags if t]),
            "source": "freeCodeCamp RSS",
        })

    return rows


def extract_author(soup):
    selectors = [
        "a[href*='/news/author/']",
        "[class*='author'] a",
        "[class*='Author'] a",
        "meta[name='author']",
    ]

    for sel in selectors:
        tag = soup.select_one(sel)
        if not tag:
            continue
        if tag.name == "meta":
            val = tag.get("content")
        else:
            val = tag.get_text(" ", strip=True)
        val = clean_text(val)
        if val:
            return val

    return None


def extract_content(soup):
    selectors = ["article p", ".post-content p", ".post-full-content p", "main p"]
    for sel in selectors:
        ps = [clean_text(p.get_text(" ", strip=True)) for p in soup.select(sel)]
        ps = [p for p in ps if p and len(p) > 40]
        if ps:
            return "\n".join(ps)
    return None


def extract_tags(soup):
    tags = []
    for a in soup.select("a[href*='/news/tag/']"):
        txt = clean_text(a.get_text(" ", strip=True))
        if txt:
            tags.append(txt)
    return ", ".join(sorted(set(tags)))


def scrape_article(article):
    try:
        html = fetch(article["url"])
        soup = BeautifulSoup(html, "lxml")
        content = extract_content(soup)

        article["author"] = extract_author(soup)
        article["content"] = content
        article["page_tags"] = extract_tags(soup)
        article["word_count"] = len(re.findall(r"\w+", content or ""))
        article["estimated_reading_minutes"] = round(article["word_count"] / 200, 2)
        article["scraped_at"] = now_iso()
        return article

    except Exception as e:
        log_error(f"Article failed: {article.get('url')}", e)
        return None


def scrape_articles_parallel():
    articles = parse_rss()
    rows = []

    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = [ex.submit(scrape_article, a) for a in articles]
        for f in as_completed(futures):
            row = f.result()
            if row:
                rows.append(row)

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.drop_duplicates(subset=["url"]).reset_index(drop=True)


def scrape_home_with_selenium():
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1400,1000")
    opts.add_argument("--disable-gpu")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=opts
    )

    try:
        driver.get(NEWS_URL)
        time.sleep(5)
        soup = BeautifulSoup(driver.page_source, "lxml")

        rows = []
        for a in soup.select("a[href*='/news/']"):
            href = a.get("href")
            text = clean_text(a.get_text(" ", strip=True))
            if href and text:
                rows.append({
                    "selenium_title": text,
                    "selenium_url": urljoin(NEWS_URL, href),
                    "selenium_scraped_at": now_iso()
                })

        return pd.DataFrame(rows).drop_duplicates(subset=["selenium_url"])
    except Exception as e:
        log_error("Selenium failed", e)
        return pd.DataFrame()
    finally:
        driver.quit()
