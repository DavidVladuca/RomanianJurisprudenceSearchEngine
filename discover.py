import sys, io, json, time
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

with open("credentials.json") as f:
    creds = json.load(f)

options = Options()
options.add_argument("--start-maximized")
driver = webdriver.Chrome(options=options)

try:
    driver.get("https://rejust.ro")
    time.sleep(15)

    # Accept cookies
    try:
        driver.find_element(By.XPATH, "//button[contains(text(),'Accept')]").click()
        time.sleep(2)
    except:
        pass

    # Step 1: enter email on rejust.ro and click Continuă
    print("Step 1: entering email...")
    WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input")))
    email_field = driver.find_element(By.CSS_SELECTOR, "input[type='text'], input[type='email'], input")
    email_field.clear()
    email_field.send_keys(creds["email"])
    driver.find_element(By.XPATH, "//button[contains(text(),'Continu')]").click()
    time.sleep(6)

    # Step 2: Keycloak login — fill password, click input[type=submit]
    print("Step 2: Keycloak login...")
    pwd = WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='password']")))
    pwd.send_keys(creds["password"])
    driver.find_element(By.CSS_SELECTOR, "input[type='submit']").click()
    time.sleep(10)

    print("=== Logged in. URL ===")
    print(driver.current_url)
    print("=== Page text (first 2000) ===")
    print(driver.find_element(By.TAG_NAME, "body").text[:2000])

    print("=== INPUT FIELDS ===")
    for i in driver.find_elements(By.TAG_NAME, "input"):
        print(f"  input: type={i.get_attribute('type')} placeholder={i.get_attribute('placeholder')} class={i.get_attribute('class')}")

    print("=== BUTTONS ===")
    for b in driver.find_elements(By.TAG_NAME, "button"):
        print(f"  button: text='{b.text[:80]}' class={b.get_attribute('class')}")

    # Try to find and use the search box
    print("\nLooking for search input...")
    search_inputs = [i for i in driver.find_elements(By.TAG_NAME, "input") if i.get_attribute("type") not in ("hidden", "submit")]
    if search_inputs:
        print(f"Found {len(search_inputs)} input(s). Typing 'viol' in first one...")
        search_inputs[0].send_keys("viol")
        time.sleep(2)
        # Try pressing Enter or finding a search button
        from selenium.webdriver.common.keys import Keys
        search_inputs[0].send_keys(Keys.RETURN)
        time.sleep(8)

        print("=== After search URL ===")
        print(driver.current_url)
        print("=== After search text (first 3000) ===")
        print(driver.find_element(By.TAG_NAME, "body").text[:3000])

        print("=== TABLE ROWS (first 5) ===")
        for r in driver.find_elements(By.TAG_NAME, "tr")[:6]:
            print(r.get_attribute("outerHTML")[:400])

        print("=== LINKS (first 15) ===")
        for a in driver.find_elements(By.TAG_NAME, "a")[:15]:
            print(f"  href={a.get_attribute('href')} text={a.text[:80]}")

    time.sleep(30)

finally:
    driver.quit()
