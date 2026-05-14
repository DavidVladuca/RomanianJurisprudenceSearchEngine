import re
import time
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "https://www.jurisprudenta.com"


def _make_driver():
    options = Options()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")
    return webdriver.Chrome(options=options)


def _dismiss_overlays(driver):
    for sel in [".cc-btn.cc-dismiss", "a.cc-dismiss", "button.cc-dismiss",
                ".cookieconsent a", "[aria-label='Consent']", "button[title='Consent']"]:
        try:
            driver.find_element(By.CSS_SELECTOR, sel).click()
            time.sleep(1)
            break
        except Exception:
            pass


def _parse_date(raw: str) -> str:
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", raw)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return ""


def _extract_results(driver) -> list[dict]:
    soup = BeautifulSoup(driver.page_source, "html.parser")
    items = soup.select("a.list-group-item[href*='speta']")
    results = []
    seen = set()

    for item in items:
        href = item.get("href", "")
        if not href:
            continue
        url_sursa = BASE + href if href.startswith("/") else href
        if url_sursa in seen:
            continue
        seen.add(url_sursa)

        h4 = item.select_one("h4.list-group-item-heading")
        p = item.select_one("p.list-group-item-text")

        heading = h4.get_text(" ", strip=True) if h4 else ""
        parts = heading.split(" - ", 1)
        tip_document = parts[0].strip()
        data = _parse_date(parts[1]) if len(parts) > 1 else ""

        # Two <p class="list-group-item-text"> elements:
        #   first: <small>Court name</small>
        #   second: Case title (may contain <mark> from keyword highlight)
        paras = item.select("p.list-group-item-text")
        instanta = ""
        titlu = ""
        for para in paras:
            if para.find("small"):
                instanta = para.get_text(strip=True)
            else:
                titlu = re.sub(r"\s+", " ", para.get_text(separator=" ")).strip()

        doc_id = href.rstrip("/").split("/")[-1]

        results.append({
            "id": doc_id,
            "titlu": titlu or desc_text,
            "instanta": instanta,
            "data": data,
            "obiect": titlu or desc_text,
            "stadiu": "",
            "solutie": "",
            "rezumat": "",
            "tip_document": tip_document,
            "cuvinte_cheie": [],
            "url_sursa": url_sursa,
            "sursa": "jurisprudenta.com",
        })

    return results


def search_jurisprudenta(query: str, max_results: int = 20) -> list[dict]:
    driver = _make_driver()
    all_results = []
    seen_urls = set()

    try:
        driver.get(f"{BASE}/cautare/")
        time.sleep(4)
        _dismiss_overlays(driver)

        # Set search value via JS (input is not directly interactable)
        driver.execute_script(
            "var inputs = document.querySelectorAll('input[name=\"q\"]');"
            "inputs[inputs.length-1].value = arguments[0];",
            query
        )
        driver.execute_script(
            "var f=document.querySelectorAll('form[action*=\"cautare\"]');"
            "f[f.length-1].submit();"
        )
        time.sleep(6)

        while len(all_results) < max_results:
            _dismiss_overlays(driver)

            for doc in _extract_results(driver):
                if doc["url_sursa"] not in seen_urls:
                    seen_urls.add(doc["url_sursa"])
                    all_results.append(doc)

            if len(all_results) >= max_results:
                break

            # Paginate
            try:
                next_link = driver.find_element(By.LINK_TEXT, "Pagina urmatoare")
                next_link.click()
                time.sleep(4)
            except Exception:
                break

    finally:
        driver.quit()

    return all_results[:max_results]
