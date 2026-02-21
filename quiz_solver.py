#!/usr/bin/env python3
"""
Graphy/LitCoder Quiz Automation Tool
=====================================
Uses Selenium (system Chrome with your profile) + Groq API.

Usage:
    1. Close Chrome completely
    2. python quiz_solver.py <course_url>
"""

import os
import sys
import re
import time
from dotenv import load_dotenv
from groq import Groq
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException,
    ElementClickInterceptedException, StaleElementReferenceException,
)

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "llama-3.3-70b-versatile"
CHROME_USER_DATA = os.path.expanduser("~/.config/google-chrome-automation")


# ─── Helpers ──────────────────────────────────────────────────────────────────
class C:
    H="\033[95m"; B="\033[94m"; CY="\033[96m"; G="\033[92m"
    Y="\033[93m"; R="\033[91m"; BD="\033[1m"; E="\033[0m"
    P="\033[35m"; C="\033[36m"

def log(m, c=C.CY):  print(f"{c}{m}{C.E}", flush=True)
def ok(m):            log(f"✅ {m}", C.G)
def warn(m):          log(f"⚠️  {m}", C.Y)
def err(m):           log(f"❌ {m}", C.R)
def hdr(m):           log(f"\n{'='*60}\n  {m}\n{'='*60}", C.H)

def js(driver, el):
    driver.execute_script("arguments[0].click();", el)


# ─── Groq ─────────────────────────────────────────────────────────────────────
def ask_groq(question, options):
    client = Groq(api_key=GROQ_API_KEY)
    opts = "\n".join([f"{i+1}. {o}" for i, o in enumerate(options)])
    try:
        resp = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": "Respond with ONLY the number (1-4) of the correct answer. Nothing else."},
                {"role": "user", "content": f"Answer with just the number.\n\nQ: {question}\n\n{opts}\n\nAnswer:"},
            ],
            temperature=0.1, max_tokens=5,
        )
        ans = resp.choices[0].message.content.strip()
        m = re.search(r"[1-4]", ans)
        return int(m.group(0)) if m else 1
    except Exception as e:
        err(f"Groq: {e}")
        return 1


# ─── Chrome ───────────────────────────────────────────────────────────────────
def make_driver():
    log("🌐 Setting up Chrome...", C.B)
    os.system("pkill -9 -f 'chromedriver' 2>/dev/null || true")
    time.sleep(2)

    # Clean up locks and stale files
    for lf in ["SingletonLock", "SingletonSocket", "SingletonCookie"]:
        try: os.remove(os.path.join(CHROME_USER_DATA, lf))
        except OSError: pass
    # Remove DevToolsActivePort from all profile dirs
    for root, dirs, files in os.walk(CHROME_USER_DATA):
        for f in files:
            if f == "DevToolsActivePort":
                try: os.remove(os.path.join(root, f))
                except OSError: pass
        break  # Only top level

    opts = Options()
    opts.add_argument(f"--user-data-dir={CHROME_USER_DATA}")
    opts.add_argument("--profile-directory=Default")
    opts.add_argument("--no-first-run")
    opts.add_argument("--no-default-browser-check")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--remote-debugging-pipe")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--start-maximized")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])

    driver = webdriver.Chrome(options=opts)
    driver.implicitly_wait(5)
    time.sleep(3)
    ok("Chrome launched!")
    return driver


# ─── Quiz iframe ──────────────────────────────────────────────────────────────
def enter_iframe(driver):
    driver.switch_to.default_content()
    time.sleep(1)
    for iframe in driver.find_elements(By.TAG_NAME, "iframe"):
        src = iframe.get_attribute("src") or ""
        if "assessment" in src or "quiz" in src:
            driver.switch_to.frame(iframe)
            ok("In quiz iframe")
            return True
    # Fallback: try each
    for iframe in driver.find_elements(By.TAG_NAME, "iframe"):
        try:
            driver.switch_to.frame(iframe)
            driver.find_element(By.ID, "saveNextBtn")
            ok("In quiz iframe (content)")
            return True
        except NoSuchElementException:
            driver.switch_to.default_content()
    # Nested
    driver.switch_to.default_content()
    for iframe in driver.find_elements(By.TAG_NAME, "iframe"):
        try:
            driver.switch_to.frame(iframe)
            for nested in driver.find_elements(By.TAG_NAME, "iframe"):
                try:
                    driver.switch_to.frame(nested)
                    driver.find_element(By.ID, "saveNextBtn")
                    ok("In nested iframe")
                    return True
                except Exception:
                    driver.switch_to.parent_frame()
            driver.switch_to.default_content()
        except Exception:
            driver.switch_to.default_content()
    err("No quiz iframe found")
    return False


# ─── Sidebar ──────────────────────────────────────────────────────────────────
def find_items(driver):
    log("\n🔍 Scanning sidebar...", C.B)
    for _ in range(5):
        time.sleep(3)
        items, seen = [], set()
        els = driver.find_elements(By.CSS_SELECTOR, "div.courseSubItem")
        if els: break
        log("   Sidebar loading, waiting...", C.Y)
    for el in els:
        try:
            t = el.get_attribute("data-title")
            if not t: t = el.text.strip()
            if not t or len(t)<5 or t in seen: continue
            
            c = el.get_attribute("class") or ""
            if "completed-true" in c: continue
            
            seen.add(t)
            items.append({"name": t, "type": "quiz" if "quiz" in t.lower() else "article"})
        except StaleElementReferenceException:
            continue
    log(f"   Found {len(items)} incomplete items", C.CY)
    for i, it in enumerate(items, 1):
        icon = "📝" if it["type"]=="quiz" else "📄"
        log(f"   {icon} {i}. {it['name'][:60]}", C.CY)
    return items


def click_item(driver, name):
    log(f"\n📋 → {name[:55]}", C.B)
    short = name[:40]
    els = driver.find_elements(By.XPATH, f"//*[contains(@data-title, \"{short}\")]")
    if not els:
        els = driver.find_elements(By.XPATH, f"//*[contains(text(), \"{short}\")]")
        
    for el in els:
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
            time.sleep(0.5)
            js(driver, el)
            time.sleep(5)
            return True
        except StaleElementReferenceException:
            continue
    err(f"Not found: {short}")
    return False


# ─── Quiz Logic ───────────────────────────────────────────────────────────────
def start_quiz(driver):
    log("   Starting quiz...", C.C)

    js(driver, driver.find_element(By.TAG_NAME, "body"))
    time.sleep(3)

    if not enter_iframe(driver): return False

    time.sleep(2)
    # 1. Landing page "Start Quiz"
    for xp in ["//button[contains(normalize-space(),'Start Quiz')]", "//button[contains(text(),'Start Quiz')]"]:
        try:
            b = driver.find_element(By.XPATH, xp)
            if b.is_displayed():
                js(driver, b); ok("Clicked 'Start Quiz' (landing)"); time.sleep(4); break
        except Exception: pass

    # 2. Instructions page "Start" (try multiple times because page loading can be slow)
    for _ in range(3):
        try:
            b = driver.find_element(By.ID, "startBtn")
            if b.is_displayed():
                js(driver, b); ok("Clicked 'Start' (instruct)"); time.sleep(3); break
        except Exception:
            try:
                clicked = False
                for btn in driver.find_elements(By.TAG_NAME, "button"):
                    if btn.text.strip() == "Start" and btn.is_displayed():
                        js(driver, btn); ok("Clicked 'Start' (text)"); clicked = True; break
                if clicked: break
            except Exception: pass
        time.sleep(2)
    
    return True


def read_q(driver):
    q = ""
    opts = []
    
    # Extract the question text
    for sel in ["div.rightQuestionContent p", "div.rightQuestionContent",
                ".question-content p", "#questions p"]:
        els = driver.find_elements(By.CSS_SELECTOR, sel)
        for el in els:
            if el.is_displayed():
                q = el.text.strip()
                if q: break
        if q: break

    # Extract the options
    for sel in ["span.list.option", "span.option", ".quesOptions span.list"]:
        oels = driver.find_elements(By.CSS_SELECTOR, sel)
        if oels:
            for oel in oels:
                if not oel.is_displayed():
                    continue
                sub = oel.find_elements(By.CSS_SELECTOR, "span.list-title p, .list-title p, p")
                txt = ""
                for s in sub:
                    if s.is_displayed():
                        txt = s.text.strip()
                        if txt: break
                if not txt:
                    txt = oel.text.strip()
                
                if txt:
                    opts.append({"text": txt, "el": oel})
            if opts: break
            
    return q, opts


def pick(driver, opts, idx):
    i = idx - 1
    if 0 <= i < len(opts):
        el = opts[i]["el"]
        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'end'});", el)
        time.sleep(1)
        
        cls = el.get_attribute("class") or ""
        selected = "active" in cls or "marked" in cls
        
        if not selected:
            # Safely click the container via JS to trigger the app's event listeners
            driver.execute_script("arguments[0].click();", el)
                
        time.sleep(1)
        ok(f"Selected {idx}: {opts[i]['text'][:50]}")
        return True
    err(f"Option {idx} out of range")
    return False


def solve(driver):
    time.sleep(2)
    # Find the actual question numbers in the palette
    palette = driver.find_elements(By.CSS_SELECTOR, "div.questionMatrix span.shortcut")
    if not palette:
        palette = [e for e in driver.find_elements(By.CSS_SELECTOR, "span.shortcut") if e.text.strip().isdigit()]
    
    total = len(palette) if palette else 5
    log(f"\n📝 Questions: {total}", C.B)

    for q in range(1, total+1):
        hdr(f"Q{q}/{total}")
        qt, opts = read_q(driver)
        if not qt:
            warn(f"Can't read Q{q}")
            try: js(driver, driver.find_element(By.ID, "saveNextBtn"))
            except Exception: pass
            time.sleep(2); continue

        log(f"\n❓ {qt}", C.BD)
        texts = []
        for i, o in enumerate(opts, 1):
            log(f"   {i}. {o['text']}", C.CY)
            texts.append(o["text"])

        log("\n🤖 Groq...", C.Y)
        ans = ask_groq(qt, texts)
        log(f"   → {ans}", C.G+C.BD)
        pick(driver, opts, ans)
        time.sleep(1)

        if q == total:
            # LAST: Save first, then Submit
            log("   💾 Save last Q...", C.Y)
            try:
                sb = driver.find_elements(By.ID, "saveBtn")
                if sb:
                    js(driver, sb[0]); ok("Save")
                else:
                    for btn in driver.find_elements(By.TAG_NAME, "button"):
                        if btn.text.strip() == "Save":
                            js(driver, btn); ok("Save (text)"); break
            except Exception as e: warn(f"Save: {e}")
            time.sleep(2)
        else:
            try:
                js(driver, driver.find_element(By.ID, "saveNextBtn"))
                ok("Save & Next")
            except NoSuchElementException:
                found = False
                for btn in driver.find_elements(By.TAG_NAME, "button"):
                    if btn.is_displayed():
                        t = btn.text.strip().lower()
                        if "save & next" in t or "continue" in t or "next" in t:
                            js(driver, btn); ok(f"Save & Next/Continue ({btn.text.strip()})"); found = True; break
                if not found: warn("S&N/Continue not found")
            time.sleep(2)

    # Submit
    hdr("SUBMIT")
    try:
        sb = driver.find_elements(By.ID, "submitBtn")
        if sb:
            js(driver, sb[0])
            ok("Submit!")
        else:
            warn("No main submitBtn")
        time.sleep(3)
        
        # Click the modal confirmation button
        modal_cmds = driver.find_elements(By.CSS_SELECTOR, "button.submitTest")
        if modal_cmds:
            for btn in modal_cmds:
                if btn.is_displayed():
                    js(driver, btn)
                    ok("Confirmed via .submitTest!")
                    break
        else:
            for btn in driver.find_elements(By.TAG_NAME, "button"):
                try:
                    t = btn.text.strip()
                    if t in ["Yes", "OK", "Confirm"] and btn.is_displayed():
                        js(driver, btn); ok("Confirmed via text!"); break
                except Exception: continue
        time.sleep(5)
    except Exception as e: warn(f"Submit error: {e}")
    driver.switch_to.default_content()
    return True


def do_article(driver):
    log("   📄 Article → Next/Continue", C.CY)
    time.sleep(2)
    for xp in [
        "//button[contains(normalize-space(),'Next')]", 
        "//button[contains(normalize-space(),'Continue')]",
        "//a[contains(normalize-space(),'Next')]", 
        "//a[contains(normalize-space(),'Continue')]",
        "//*[contains(@class,'next')]", 
        "//*[contains(@class,'continue')]"
    ]:
        try:
            els = driver.find_elements(By.XPATH, xp)
            for el in els:
                if el.is_displayed():
                    js(driver, el); ok("Next/Continue"); time.sleep(3); return True
        except Exception: pass
    warn("No Next/Continue btn")
    return False


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    if len(sys.argv) < 2:
        print("Usage: python quiz_solver.py <course_url>\nClose Chrome first!")
        sys.exit(1)

    url = sys.argv[1]
    if not GROQ_API_KEY:
        err("GROQ_API_KEY not in .env!"); sys.exit(1)

    hdr("GRAPHY QUIZ SOLVER")
    log(f"URL: {url}", C.CY)
    log(f"Model: {GROQ_MODEL}", C.CY)

    driver = None
    try:
        driver = make_driver()
        log("\n🌐 Loading course...", C.B)
        driver.get(url)
        time.sleep(5)

        url_lower = driver.current_url.lower()
        if any(x in url_lower for x in ["login", "signin", "authenticate", "auth", "secure"]):
            log("\\n⚠️ Not logged in! A new Chrome window opened.", C.Y)
            log("Please log in MANUALLY in that window.", C.Y)
            input(">>> Press ENTER here AFTER you have successfully logged in... ")
            driver.get(url)
            time.sleep(8)

        ok(f"Loaded: {driver.title}")

        items = find_items(driver)
        if not items:
            warn("No items, scrolling...")
            try:
                sb = driver.find_element(By.ID, "happening-soon-scrollable")
                for _ in range(10):
                    driver.execute_script("arguments[0].scrollBy(0, 300);", sb)
                    time.sleep(0.3)
            except Exception: pass
            items = find_items(driver)

        if not items:
            driver.save_screenshot("debug.png")
            err("No items found!"); return

        solved = art = fail = 0
        for i, item in enumerate(items, 1):
            hdr(f"[{i}/{len(items)}] {item['type'].upper()}: {item['name'][:50]}")
            try:
                if not click_item(driver, item["name"]):
                    fail += 1; continue
                if item["type"] == "quiz":
                    if start_quiz(driver) and solve(driver):
                        solved += 1; ok(f"Done: {item['name'][:40]}")
                    else: fail += 1
                else:
                    if do_article(driver): art += 1
                    else: fail += 1
            except Exception as e:
                err(f"Error: {e}"); fail += 1
                driver.switch_to.default_content()
            time.sleep(2)
            driver.get(url); time.sleep(5)

        hdr("RESULTS")
        log(f"✅ Quizzes: {solved}", C.G)
        log(f"✅ Articles: {art}", C.G)
        if fail: log(f"❌ Failed: {fail}", C.R)
        ok("Done! 🎉")

    except KeyboardInterrupt: warn("\nStopped")
    except Exception as e:
        err(f"Fatal: {e}")
        import traceback; traceback.print_exc()
    finally:
        if driver:
            log("\n🔒 Closing...", C.B)
            driver.quit()

if __name__ == "__main__":
    main()
