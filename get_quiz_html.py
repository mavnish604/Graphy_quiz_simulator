import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

opts = Options()
opts.add_argument("--user-data-dir=/home/tst_imperial/.config/google-chrome-automation")
opts.add_argument("--profile-directory=Default")
opts.add_argument("--headless=new")
driver = webdriver.Chrome(options=opts)
driver.get("https://litcoder.graphy.com/s/courses/67fe46d17d773778ed90a016/take")
time.sleep(10)

els = driver.find_elements("css selector", "div.courseSubItem")
for el in els:
    c = el.get_attribute("class") or ""
    if "completed-true" in c: continue
    t = el.get_attribute("data-title")
    if not t: t = el.text.strip()
    if "quiz" in t.lower():
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        time.sleep(1)
        driver.execute_script("arguments[0].click();", el)
        time.sleep(5)
        
        with open("quiz_page.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        
        driver.switch_to.default_content()
        time.sleep(1)
        for iframe in driver.find_elements("tag name", "iframe"):
            src = iframe.get_attribute("src") or ""
            if "assessment" in src or "quiz" in src:
                driver.switch_to.frame(iframe)
                with open("quiz_iframe.html", "w", encoding="utf-8") as f:
                    f.write(driver.page_source)
                break
        break

driver.quit()
