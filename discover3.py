import sys, io, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from bs4 import BeautifulSoup

options = Options()
options.add_argument("--start-maximized")
options.add_argument("--ignore-certificate-errors")
options.add_argument("--allow-insecure-localhost")
driver = webdriver.Chrome(options=options)

try:
    driver.get("https://portal.just.ro/SitePages/jurisprudenta.aspx")
    time.sleep(6)

    print("=== URL ===", driver.current_url)
    print("=== Visible inputs ===")
    for inp in driver.find_elements(By.TAG_NAME, "input"):
        if inp.is_displayed():
            print(f"  name={inp.get_attribute('name')} type={inp.get_attribute('type')} placeholder={inp.get_attribute('placeholder')}")

    print("=== Visible buttons ===")
    for b in driver.find_elements(By.TAG_NAME, "button"):
        if b.is_displayed():
            print(f"  text={b.text.strip()!r} type={b.get_attribute('type')}")

    print("=== Body text (first 800) ===")
    print(driver.find_element(By.TAG_NAME, "body").text[:800])

    # Try searching
    inputs = [i for i in driver.find_elements(By.TAG_NAME, "input")
              if i.is_displayed() and i.get_attribute("type") in ("text", "search", None, "")]
    if inputs:
        print(f"\nTyping 'viol' in first visible input...")
        inputs[0].clear()
        inputs[0].send_keys("viol")
        inputs[0].send_keys(Keys.RETURN)
        time.sleep(6)

        print("=== After search URL ===", driver.current_url)
        print("=== After search body (first 1500) ===")
        print(driver.find_element(By.TAG_NAME, "body").text[:1500])

        soup = BeautifulSoup(driver.page_source, "html.parser")
        # Look for result links
        result_links = [a for a in soup.find_all("a") if a.get("href","") and
                        any(kw in a.get("href","").lower() for kw in ["jurisprud","speta","hotarare","decizie"])]
        print(f"\nResult-looking links: {len(result_links)}")
        for a in result_links[:5]:
            print(f"  {a.get('href')} | {a.text.strip()[:80]}")

        # Print raw HTML of main content area
        main = soup.find(id=lambda x: x and "PlaceHolderMain" in x)
        if main:
            print("\n=== Main area HTML (first 3000) ===")
            print(str(main)[:3000])

    time.sleep(20)
finally:
    driver.quit()
