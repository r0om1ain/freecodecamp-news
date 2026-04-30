import hashlib
import time
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

from config import HEADERS, MAX_ARTICLES, NEWS_URL
from utils import clean_text, log_error, now_iso

OUTPUT_COLUMNS = [
    "title",
    "url",
    "publication_date",
    "guid",
    "source",
    "author",
    "content",
    "tags",
    "scraped_at",
]


def fetch(url):
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return response.text


def build_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,1000")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
    )


def normalize_article_url(href):
    if not href:
        return None

    absolute = urljoin(NEWS_URL, href)
    parsed = urlparse(absolute)

    if parsed.netloc != "www.freecodecamp.org":
        return None
    if not parsed.path.startswith("/news/"):
        return None
    if parsed.path in {"/news/", "/news"}:
        return None
    if parsed.path.startswith(("/news/tag/", "/news/author/", "/news/category/")):
        return None

    path = parsed.path if parsed.path.endswith("/") else f"{parsed.path}/"
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def extract_listing_articles(soup):
    rows = []
    seen = set()

    for link in soup.select("h2 a[href], a.post-card-title-link[href]"):
        url = normalize_article_url(link.get("href"))
        title = clean_text(link.get_text(" ", strip=True))

        if not url or not title or url in seen:
            continue

        seen.add(url)
        rows.append({"title": title, "url": url})

    return rows


def find_load_more_button(driver):
    xpaths = [
        "//button[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'load more articles')]",
        "//*[self::button or self::a][contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'load more articles')]",
    ]

    for xpath in xpaths:
        try:
            return WebDriverWait(driver, 6).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
        except TimeoutException:
            continue

    return None


def enrich_listing_with_load_more(driver, base_rows, target_count):
    rows = list(base_rows)
    clicks = 0

    driver.get(NEWS_URL)
    WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )

    while len(rows) < target_count:
        button = find_load_more_button(driver)
        if not button:
            break

        previous_count = len(extract_listing_articles(BeautifulSoup(driver.page_source, "lxml")))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", button)
        driver.execute_script("arguments[0].click();", button)

        try:
            WebDriverWait(driver, 12).until(
                lambda d: len(
                    extract_listing_articles(BeautifulSoup(d.page_source, "lxml"))
                ) > previous_count
            )
        except TimeoutException:
            break

        soup = BeautifulSoup(driver.page_source, "lxml")
        merged = extract_listing_articles(soup)
        rows = merged

        clicks += 1
        if clicks >= 8:
            break

    return rows[:target_count]


def extract_publication_date(soup):
    meta = soup.select_one("meta[property='article:published_time']")
    if meta and meta.get("content"):
        return clean_text(meta.get("content"))

    time_tag = soup.select_one("time[datetime]") or soup.select_one("time")
    if time_tag:
        return clean_text(time_tag.get("datetime") or time_tag.get_text(" ", strip=True))

    return None


def extract_source(soup):
    meta = soup.select_one("meta[property='og:site_name']")
    if meta and meta.get("content"):
        return clean_text(meta.get("content"))
    return "freeCodeCamp News"


def extract_author(soup):
    selectors = [
        "a[href*='/news/author/']",
        "[class*='author'] a",
        "meta[name='author']",
    ]
    for selector in selectors:
        tag = soup.select_one(selector)
        if not tag:
            continue

        value = tag.get("content") if tag.name == "meta" else tag.get_text(" ", strip=True)
        cleaned = clean_text(value)
        if cleaned:
            return cleaned
    return None


def extract_content(soup):
    paragraphs = []
    seen = set()

    for p in soup.select("article p, .post-content p, .post-full-content p, main p"):
        text = clean_text(p.get_text(" ", strip=True))
        if not text or len(text) < 40:
            continue
        if text in seen:
            continue
        seen.add(text)
        paragraphs.append(text)

    return "\n".join(paragraphs) if paragraphs else None


def extract_tags(soup):
    tags = []
    seen = set()

    for tag in soup.select("a[href*='/news/tag/']"):
        value = clean_text(tag.get_text(" ", strip=True))
        if not value or value in seen:
            continue
        seen.add(value)
        tags.append(value)

    return ", ".join(tags)


def build_guid(url):
    # RSS GUID is no longer available, so we generate a stable unique id from URL.
    return hashlib.sha1(url.encode("utf-8")).hexdigest()


def scrape_article_with_selenium(driver, article):
    try:
        driver.get(article["url"])
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(0.2)

        soup = BeautifulSoup(driver.page_source, "lxml")
        canonical = soup.select_one("link[rel='canonical']")
        canonical_url = clean_text(canonical.get("href")) if canonical else article["url"]
        canonical_url = normalize_article_url(canonical_url) or article["url"]

        title_tag = soup.select_one("h1")
        title = clean_text(title_tag.get_text(" ", strip=True)) if title_tag else article["title"]

        return {
            "title": title,
            "url": canonical_url,
            "publication_date": extract_publication_date(soup),
            "guid": build_guid(canonical_url),
            "source": extract_source(soup),
            "author": extract_author(soup),
            "content": extract_content(soup),
            "tags": extract_tags(soup),
            "scraped_at": now_iso(),
        }
    except Exception as error:
        log_error(f"Article failed: {article.get('url')}", error)
        return None3


def scrape_latest_articles(max_articles=MAX_ARTICLES):
    base_html = fetch(NEWS_URL)
    base_soup = BeautifulSoup(base_html, "lxml")
    listing_rows = extract_listing_articles(base_soup)

    driver = build_driver()
    try:
        if len(listing_rows) < max_articles:
            listing_rows = enrich_listing_with_load_more(driver, listing_rows, max_articles)

        rows = []
        for article in listing_rows[:max_articles]:
            row = scrape_article_with_selenium(driver, article)
            if row:
                rows.append(row)

        df = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)
        return df.drop_duplicates(subset=["url"]).reset_index(drop=True)
    finally:
        driver.quit()
