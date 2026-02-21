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
with open("source.html", "w", encoding="utf-8") as f:
    f.write(driver.page_source)
driver.quit()
