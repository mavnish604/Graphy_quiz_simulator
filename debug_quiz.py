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

# Find first incomplete quiz
els = driver.find_elements("css selector", "div.courseSubItem")
for el in els:
    c = el.get_attribute("class") or ""
    if "completed-true" in c: continue
    t = el.get_attribute("data-title")
    if not t: t = el.text.strip()
    if "quiz" in t.lower():
        print(f"Found quiz: {t}")
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
        time.sleep(1)
        driver.execute_script("arguments[0].click();", el)
        time.sleep(5)
        
        driver.save_screenshot("debug_quiz_page.png")
        with open("quiz_source.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        break

driver.quit()
