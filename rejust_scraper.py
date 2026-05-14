import json
import re
import time
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

REJUST_BASE = "https://rejust.ro"
CREDS_PATH = "credentials.json"


def _make_driver():
    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")
    return webdriver.Chrome(options=options)


def _login(driver, creds):
    driver.get(REJUST_BASE)
    time.sleep(15)

    try:
        driver.find_element(By.XPATH, "//button[contains(text(),'Accept')]").click()
        time.sleep(2)
    except Exception:
        pass

    WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input")))
    driver.find_element(By.CSS_SELECTOR, "input").send_keys(creds["email"])
    driver.find_element(By.XPATH, "//button[contains(text(),'Continu')]").click()
    time.sleep(6)

    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='password']"))
    )
    driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(creds["password"])
    driver.find_element(By.CSS_SELECTOR, "input[type='submit']").click()
    time.sleep(10)


def _parse_date(raw: str) -> str:
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", raw)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return ""


def _parse_court(raw: str) -> str:
    m = re.search(r"din \d{2}\.\d{2}\.\d{4},\s*(.+)$", raw.strip())
    return m.group(1).strip() if m else ""


def _wait_for_cards(driver, timeout=20):
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, "div.list-group > div.list-group-item")) >= 5
        )
    except Exception:
        pass
    time.sleep(2)


def _extract_cards(driver) -> list[dict]:
    # Parse a static snapshot — avoids StaleElementReferenceException from Blazor re-renders
    soup = BeautifulSoup(driver.page_source, "html.parser")
    cards = soup.select("div.list-group > div.list-group-item")
    results = []
    seen_urls = set()

    for card in cards:
        # Find the main title link (not the btn-style doc-type links)
        all_links = card.select("a[href^='juris/']")
        title_link = next(
            (a for a in all_links if "btn" not in (a.get("class") or [])),
            None
        )
        if not title_link:
            continue

        href = REJUST_BASE + "/" + title_link["href"].lstrip("/")
        if href in seen_urls:
            continue
        seen_urls.add(href)

        doc_id = href.rstrip("/").split("/")[-1]

        # Title is in the first div.d-inline-block inside the link
        title_div = title_link.select_one("div.d-inline-block")
        raw_title = title_div.get_text(" ", strip=True) if title_div else title_link.get_text(" ", strip=True)
        raw_title = re.sub(r"^\d+\.\s*", "", raw_title)
        title_line = raw_title.strip()
        if not title_line:
            continue

        instanta = _parse_court(title_line)
        data = _parse_date(title_line)

        obiect = stadiu = solutie = ""
        for div in card.select("div.ps-5"):
            t = div.get_text(strip=True)
            if t.startswith("Obiect:"):
                obiect = t[len("Obiect:"):].strip()
            elif t.startswith("Stadiu procesual:"):
                rest = t[len("Stadiu procesual:"):].strip()
                if "Soluție:" in rest:
                    parts = rest.split("Soluție:", 1)
                    stadiu = parts[0].strip().rstrip(",").strip()
                    solutie = parts[1].strip()
                else:
                    stadiu = rest

        rezumat = ""
        excerpt = card.select_one("div.fst-italic")
        if excerpt:
            rezumat = excerpt.get_text(strip=True).strip('„"').strip()

        results.append({
            "id": doc_id,
            "titlu": title_line,
            "instanta": instanta,
            "data": data,
            "obiect": obiect,
            "stadiu": stadiu,
            "solutie": solutie,
            "rezumat": rezumat,
            "tip_document": "",
            "cuvinte_cheie": [],
            "url_sursa": href,
            "sursa": "rejust.ro",
        })

    return results


def search_rejust(query: str, max_results: int = 20) -> list[dict]:
    with open(CREDS_PATH, encoding="utf-8") as f:
        creds = json.load(f)

    driver = _make_driver()

    try:
        _login(driver, creds)

        search_box = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='search']"))
        )
        search_box.send_keys(query)
        search_box.send_keys(Keys.RETURN)
        _wait_for_cards(driver)

        while True:
            current_count = len(driver.find_elements(By.CSS_SELECTOR, "div.list-group > div.list-group-item"))
            if current_count >= max_results:
                break

            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

            load_more = next(
                (b for b in driver.find_elements(By.TAG_NAME, "button")
                 if "mai multe rezultate" in b.text.lower()),
                None
            )
            if not load_more:
                break

            driver.execute_script("arguments[0].click();", load_more)

            # Wait until card count grows beyond what we had before clicking
            try:
                WebDriverWait(driver, 20).until(
                    lambda d: len(d.find_elements(By.CSS_SELECTOR, "div.list-group > div.list-group-item")) > current_count
                )
            except Exception:
                break  # Button click had no effect
            time.sleep(1)

        results = _extract_cards(driver)
        return results[:max_results]

    finally:
        driver.quit()
