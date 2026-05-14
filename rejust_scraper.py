import json
import re
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

REJUST_BASE = "https://rejust.ro"
CREDS_PATH = "credentials.json"


def _make_driver(headless=True):
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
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


def _extract_cards(driver) -> list[dict]:
    cards = driver.find_elements(By.CSS_SELECTOR, "div.list-group > div.list-group-item")
    results = []
    seen_urls = set()

    for card in cards:
        try:
            # The main title link has class text-decoration-none; the doc-type
            # button links (Hotărâre, Decizie) use btn classes — skip those.
            title_links = card.find_elements(By.CSS_SELECTOR, "a.text-decoration-none[href^='juris/']")
            all_juris = card.find_elements(By.CSS_SELECTOR, "a[href^='juris/']")
            if not all_juris:
                continue

            main_link = title_links[0] if title_links else all_juris[0]
            href = main_link.get_attribute("href") or ""
            if not href.startswith("http"):
                href = REJUST_BASE + "/" + href.lstrip("/")

            if href in seen_urls:
                continue
            seen_urls.add(href)

            doc_id = href.rstrip("/").split("/")[-1]
            title_text = main_link.text.strip()
            title_text = re.sub(r"^\d+\.\s*", "", title_text)
            title_line = title_text.split("\n")[0].strip()
            if not title_line:
                continue

            instanta = _parse_court(title_line)
            data = _parse_date(title_line)

            obiect = ""
            stadiu = ""
            solutie = ""
            for div in card.find_elements(By.CSS_SELECTOR, "div.ps-5"):
                t = div.text.strip()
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
            excerpts = card.find_elements(By.CSS_SELECTOR, "div.fst-italic")
            if excerpts:
                rezumat = excerpts[0].text.strip().strip('„”').strip()

            results.append({
                "id": doc_id,
                "titlu": title_line,
                "instanta": instanta,
                "data": data,
                "obiect": obiect,
                "stadiu": stadiu,
                "solutie": solutie,
                "rezumat": rezumat,
                "cuvinte_cheie": [],
                "url_sursa": href,
            })
        except Exception:
            continue

    return results


def search_rejust(query: str, max_pages: int = 3) -> list[dict]:
    with open(CREDS_PATH, encoding="utf-8") as f:
        creds = json.load(f)

    driver = _make_driver(headless=True)
    all_results = []
    seen_urls = set()

    try:
        _login(driver, creds)

        search_box = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='search']"))
        )
        search_box.send_keys(query)
        search_box.send_keys(Keys.RETURN)
        time.sleep(8)

        for page in range(max_pages):
            cards = _extract_cards(driver)
            for doc in cards:
                if doc["url_sursa"] not in seen_urls:
                    seen_urls.add(doc["url_sursa"])
                    all_results.append(doc)

            # Try to go to next page
            next_btns = [
                b for b in driver.find_elements(By.TAG_NAME, "button")
                if any(w in b.text.lower() for w in ["următor", "next", "›", "»"])
                and b.is_displayed() and b.is_enabled()
            ]
            next_links = [
                a for a in driver.find_elements(By.TAG_NAME, "a")
                if any(w in a.text.lower() for w in ["următor", "next", "›", "»"])
                and a.is_displayed()
            ]

            if next_btns:
                next_btns[0].click()
                time.sleep(6)
            elif next_links:
                next_links[0].click()
                time.sleep(6)
            else:
                break

    finally:
        driver.quit()

    return all_results
