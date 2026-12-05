import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

START_URL = "https://clearpathwr.com"
OUT_DIR = Path("data/pages")
MAX_PAGES = 40      # safety limit
DELAY = 1.0         # seconds between requests, to be polite
SKIP_EXT = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".zip", ".mp4")


def clean_text(soup):
    for tag in soup(["script", "style", "noscript", "form", "nav"]):
        tag.decompose()
    lines = [line.strip() for line in soup.get_text(separator="\n").splitlines()]
    return "\n".join(line for line in lines if line)


def slugify(url):
    path = urlparse(url).path.strip("/") or "home"
    return re.sub(r"[^a-zA-Z0-9]+", "-", path).strip("-").lower()


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    domain = urlparse(START_URL).netloc
    to_visit = [START_URL]
    seen = set()

    while to_visit and len(seen) < MAX_PAGES:
        url = to_visit.pop(0).split("#")[0].rstrip("/")
        if url in seen:
            continue
        seen.add(url)

        try:
            resp = requests.get(url, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"Skipped {url}: {e}")
            continue
        if "text/html" not in resp.headers.get("Content-Type", ""):
            continue

        soup = BeautifulSoup(resp.text, "html.parser")

        # find more pages on the same site
        for a in soup.find_all("a", href=True):
            link = urljoin(url, a["href"]).split("#")[0].rstrip("/")
            if (urlparse(link).netloc == domain
                    and not link.lower().endswith(SKIP_EXT)
                    and link not in seen):
                to_visit.append(link)

        text = clean_text(soup)
        out_file = OUT_DIR / f"{slugify(url)}.txt"
        out_file.write_text(f"SOURCE: {url}\n\n{text}", encoding="utf-8")
        print(f"Saved {out_file}  ({len(text)} characters)")
        time.sleep(DELAY)

    print(f"Done. Visited {len(seen)} pages.")


if __name__ == "__main__":
    main()