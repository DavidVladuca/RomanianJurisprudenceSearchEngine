import sys, io, json, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

with open("credentials.json") as f:
    creds = json.load(f)

options = Options()
options.add_argument("--start-maximized")
driver = webdriver.Chrome(options=options)

def login():
    driver.get("https://rejust.ro")
    time.sleep(15)
    try:
        driver.find_element(By.XPATH, "//button[contains(text(),'Accept')]").click()
        time.sleep(2)
    except:
        pass
    WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input")))
    driver.find_element(By.CSS_SELECTOR, "input").send_keys(creds["email"])
    driver.find_element(By.XPATH, "//button[contains(text(),'Continu')]").click()
    time.sleep(6)
    WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='password']")))
    driver.find_element(By.CSS_SELECTOR, "input[type='password']").send_keys(creds["password"])
    driver.find_element(By.CSS_SELECTOR, "input[type='submit']").click()
    time.sleep(10)
    print("Logged in:", driver.current_url)

try:
    login()

    search = WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='search']")))
    search.send_keys("viol")
    search.send_keys(Keys.RETURN)
    time.sleep(12)

    print("=== ALL LINKS ===")
    for a in driver.find_elements(By.TAG_NAME, "a"):
        href = a.get_attribute("href") or ""
        if href:
            print(f"  {href} | {a.text[:60]}")

    print("\n=== PAGE HTML snippet around results (5000 chars from body) ===")
    body_html = driver.find_element(By.TAG_NAME, "body").get_attribute("innerHTML")
    # Find where juris appears
    idx = body_html.find("juris")
    if idx >= 0:
        print(body_html[max(0, idx-200):idx+2000])
    else:
        print("'juris' not found in HTML")
        # Print a chunk of the results area
        print(body_html[5000:10000])

    time.sleep(20)

finally:
    driver.quit()
