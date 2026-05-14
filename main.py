"""Seleniumi harjutused (Google + lisaharjutused).

Repo algne eesmärk oli automatiseerida Google'i otsing:

1) avab Google'i avalehe
2) nõustub küpsistega (kui dialoog kuvatakse)
3) leiab otsingukasti ja sisestab päringu
4) esitab otsingu
5) (valikuline) klõpsab esimesel tulemusel
6) (valikuline) liigub järgmisele tulemuste lehele

Lisaks on siia faili lisatud "Täiustatud ülesanded" (1–5) lahendused:

- ülesanne 1: Google'is otsing + screenshot
- ülesanne 2: quotes.toscrape.com tsitaadid + autorid (terminali väljund)
- ülesanne 3: add/remove elements klõpsud
- ülesanne 4: login kontroll + PASS/FAIL (terminali väljund)
- ülesanne 5: navigatsioon + checkboxid

Märkus: Google'i DOM ja botikaitse võivad piirkonniti erineda.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from dataclasses import dataclass

from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


@dataclass(frozen=True)
class RunConfig:
    query: str
    headless: bool
    click_first_result: bool
    go_next_page: bool
    timeout_s: int
    screenshot: bool
    screenshot_dir: str
    run_all: bool


def build_driver(headless: bool) -> webdriver.Chrome:
    """Loob Chrome WebDriveri.

    Selenium 4.6+ kasutab vaikimisi Selenium Manager'it ja leiab/paigaldab sobiva
    chromedriver'i automaatselt (kui Chrome on masinas olemas).
    """

    options = webdriver.ChromeOptions()
    if headless:
        # "new" headless on Chrome'i uuem režiim.
        options.add_argument("--headless=new")

    # Väiksed stabiilsuse lipud (eriti CI/VM).
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1280,900")

    return webdriver.Chrome(options=options)


def accept_cookies_if_present(driver: webdriver.Chrome, timeout_s: int) -> bool:
    """Püüab sulgeda Google'i küpsiste dialoogi, kui see ilmub."""

    # Google kasutab eri regioondes erinevaid nuppe/selektoreid.
    possible_buttons = [
        (By.ID, "L2AGLb"),  # "I agree" / "Nõustun" (EU)
        (By.CSS_SELECTOR, "button#W0wltc"),
    ]

    for by, value in possible_buttons:
        try:
            btn = WebDriverWait(driver, timeout_s).until(EC.element_to_be_clickable((by, value)))
            btn.click()
            return True
        except TimeoutException:
            continue

    return False


def open_google_home(driver: webdriver.Chrome) -> None:
    driver.get("https://www.google.com")


def find_search_box(driver: webdriver.Chrome, timeout_s: int):
    return WebDriverWait(driver, timeout_s).until(EC.presence_of_element_located((By.NAME, "q")))


def submit_query(search_box, query: str) -> None:
    search_box.clear()
    search_box.send_keys(query)
    search_box.send_keys(Keys.RETURN)


def wait_for_results(driver: webdriver.Chrome, timeout_s: int) -> None:
    # Tulemuste lehe "search" konteiner ei pruugi alati kohe ilmuda (või markup võib muutuda).
    # Seetõttu kasutame mitut "best effort" tingimust.
    try:
        WebDriverWait(driver, timeout_s).until(lambda d: "google" in d.title.lower())
        WebDriverWait(driver, timeout_s).until(
            EC.any_of(
                EC.presence_of_element_located((By.ID, "search")),
                EC.presence_of_element_located((By.CSS_SELECTOR, "#search a h3")),
                EC.presence_of_element_located((By.CSS_SELECTOR, "a h3")),
            )
        )
    except TimeoutException as e:
        raise TimeoutException(
            f"Otsingutulemused ei laadinud õigeaegselt. title={driver.title!r} url={driver.current_url!r}"
        ) from e


def perform_search(driver: webdriver.Chrome, query: str, timeout_s: int) -> None:
    """Avab Google'i ja esitab otsingu."""

    open_google_home(driver)
    accept_cookies_if_present(driver, timeout_s=3)

    search_box = find_search_box(driver, timeout_s=timeout_s)
    submit_query(search_box, query=query)
    wait_for_results(driver, timeout_s=timeout_s)


def click_first_result_if_requested(driver: webdriver.Chrome, timeout_s: int) -> None:
    """Klõpsab esimesel orgaanilisel otsingutulemusel (kui võimalik)."""

    # Google'i markup muutub ajas; see selektor on "best effort".
    first_result = WebDriverWait(driver, timeout_s).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "#search a h3"))
    )
    first_result.click()


def go_to_next_page_if_requested(driver: webdriver.Chrome, timeout_s: int) -> None:
    """Liigub tulemuste lehel järgmisele lehele, kui "Next" link on olemas."""

    # "pnnext" on olnud pikka aega kasutuses; kui see kaob, siis lihtsalt ei liigu.
    next_link = WebDriverWait(driver, timeout_s).until(
        EC.element_to_be_clickable((By.ID, "pnnext"))
    )
    next_link.click()
    WebDriverWait(driver, timeout_s).until(EC.presence_of_element_located((By.ID, "search")))


def parse_args(argv: list[str]) -> RunConfig:
    parser = argparse.ArgumentParser(description="Automatiseeri Google'i otsing Seleniumiga")
    parser.add_argument(
        "--task",
        choices=["google", "assignment-1", "assignment-2", "assignment-3", "assignment-4", "assignment-5"],
        default="google",
        help=(
            "Mida käivitada: 'google' (default) või 'assignment-1..5' vastavalt harjutustele. "
            "(Google'i botikaitse tõttu võivad mõned jooksud katkeda.)"
        ),
    )
    parser.add_argument(
        "--query",
        default=os.environ.get("QUERY", "Selenium Python automation"),
        help="Otsingupäring (või env QUERY)",
    )
    parser.add_argument("--headless", action="store_true", help="Käivitab Chrome'i headless režiimis")
    parser.add_argument("--click-first", action="store_true", help="Klõpsab esimesel otsingutulemusel")
    parser.add_argument("--next-page", action="store_true", help="Liigub järgmisele tulemuste lehele")
    parser.add_argument("--timeout", type=int, default=10, help="Ootamise timeout sekundites")
    parser.add_argument(
        "--screenshot",
        action="store_true",
        help="Salvestab jooksu lõpus screenshot'i projekti kausta (ka veajuhtudel)",
    )
    parser.add_argument(
        "--screenshot-dir",
        default=os.environ.get("SCREENSHOT_DIR", "."),
        help="Kaust kuhu screenshot salvestada (default: projekti juur / env SCREENSHOT_DIR)",
    )
    parser.add_argument(
        "--run-all",
        action="store_true",
        help="Jookseb demo/test-režiimis läbi kõik sammud ning teeb igast sammust screenshotid",
    )
    ns = parser.parse_args(argv)

    return RunConfig(
        query=ns.query,
        headless=ns.headless,
        click_first_result=ns.click_first,
        go_next_page=ns.next_page,
        timeout_s=ns.timeout,
        screenshot=ns.screenshot,
        screenshot_dir=ns.screenshot_dir,
        run_all=ns.run_all,
    )


def _is_selected(el) -> bool:
    try:
        return bool(el.is_selected())
    except Exception:
        return False


def assignment_1_google_search_screenshot(driver: webdriver.Chrome, cfg: RunConfig) -> int:
    """Ülesanne 1 – Ava Google ja sisesta otsing + screenshot.

    Nõue: "Sisesta otsingusse oma nimi". Kasutame `cfg.query` väärtust.
    """

    open_google_home(driver)
    accept_cookies_if_present(driver, timeout_s=3)
    search_box = find_search_box(driver, timeout_s=cfg.timeout_s)
    submit_query(search_box, query=cfg.query)
    wait_for_results(driver, timeout_s=cfg.timeout_s)

    screenshot_step(driver, cfg, "minu_otsing")
    print(f"[Ü1] Otsing tehtud: {cfg.query!r}")
    return 0


def assignment_2_quotes_print(driver: webdriver.Chrome, cfg: RunConfig) -> int:
    """Ülesanne 2 – Leia mitu elementi (quotes + author) ja prindi välja."""

    driver.get("https://quotes.toscrape.com/")
    WebDriverWait(driver, cfg.timeout_s).until(EC.presence_of_element_located((By.CSS_SELECTOR, ".quote")))
    screenshot_step(driver, cfg, "u2-quotes")

    quotes = driver.find_elements(By.CSS_SELECTOR, ".quote")
    print(f"[Ü2] Leidsin tsitaate: {len(quotes)}")
    for i, q in enumerate(quotes, start=1):
        text = q.find_element(By.CSS_SELECTOR, ".text").text
        author = q.find_element(By.CSS_SELECTOR, ".author").text
        print(f"{i:02d}. {text} — {author}")

    return 0


def assignment_3_add_remove_elements(driver: webdriver.Chrome, cfg: RunConfig) -> int:
    """Ülesanne 3 – Add Element 5x, siis kustuta kõik lisatud elemendid."""

    driver.get("https://the-internet.herokuapp.com/add_remove_elements/")
    add_btn = WebDriverWait(driver, cfg.timeout_s).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "button[onclick='addElement()']"))
    )
    screenshot_step(driver, cfg, "u3-page-open")

    for _ in range(5):
        add_btn.click()

    screenshot_step(driver, cfg, "u3-added-5")

    delete_buttons = driver.find_elements(By.CSS_SELECTOR, "button.added-manually")
    print(f"[Ü3] Tekitasin delete nuppe: {len(delete_buttons)}")

    # Kustutame ükshaaval (DOM muutub, seega otsime igal ringil uuesti).
    deleted = 0
    while True:
        buttons = driver.find_elements(By.CSS_SELECTOR, "button.added-manually")
        if not buttons:
            break
        buttons[0].click()
        deleted += 1

    screenshot_step(driver, cfg, "u3-deleted-all")
    print(f"[Ü3] Kustutasin kokku: {deleted}")
    return 0


def assignment_4_login_check(driver: webdriver.Chrome, cfg: RunConfig) -> int:
    """Ülesanne 4 – Vormitäitmine + kontroll kas login õnnestus."""

    driver.get("https://the-internet.herokuapp.com/login")
    screenshot_step(driver, cfg, "u4-login-page")

    user = WebDriverWait(driver, cfg.timeout_s).until(EC.presence_of_element_located((By.ID, "username")))
    pwd = driver.find_element(By.ID, "password")
    user.clear()
    pwd.clear()
    user.send_keys("tomsmith")
    pwd.send_keys("SuperSecretPassword!")
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    flash = WebDriverWait(driver, cfg.timeout_s).until(EC.presence_of_element_located((By.ID, "flash")))
    ok_text = "You logged into a secure area!"
    success = ok_text in flash.text

    screenshot_step(driver, cfg, "u4-after-login")

    print(f"[Ü4] Login kontroll: {'PASS' if success else 'FAIL'}")
    if not success:
        print(f"[Ü4] Flash tekst oli: {flash.text!r}")
        return 1
    return 0


def assignment_5_navigation_checkboxes(driver: webdriver.Chrome, cfg: RunConfig) -> int:
    """Ülesanne 5 – Navigatsioon + checkboxid + back."""

    driver.get("https://the-internet.herokuapp.com/")
    screenshot_step(driver, cfg, "u5-home")
    link = WebDriverWait(driver, cfg.timeout_s).until(
        EC.element_to_be_clickable((By.LINK_TEXT, "Checkboxes"))
    )
    link.click()

    screenshot_step(driver, cfg, "u5-checkboxes-page")

    boxes = WebDriverWait(driver, cfg.timeout_s).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "#checkboxes input[type='checkbox']"))
    )
    # Märgime mõlemad ära (idempotentne)
    for b in boxes:
        if not _is_selected(b):
            b.click()

    screenshot_step(driver, cfg, "u5-after-check")

    # Väike kontroll
    after = driver.find_elements(By.CSS_SELECTOR, "#checkboxes input[type='checkbox']")
    both_selected = len(after) >= 2 and _is_selected(after[0]) and _is_selected(after[1])
    print(f"[Ü5] Mõlemad checkboxid märgitud: {both_selected}")

    driver.back()
    WebDriverWait(driver, cfg.timeout_s).until(EC.presence_of_element_located((By.LINK_TEXT, "Checkboxes")))
    screenshot_step(driver, cfg, "u5-after-back")
    return 0


def save_screenshot(driver: webdriver.Chrome, out_dir: str, prefix: str) -> str | None:
    """Salvestab PNG screenshot'i ja tagastab faili tee (või None, kui ebaõnnestus)."""

    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}-{ts}.png")
    try:
        ok = driver.save_screenshot(path)
        return path if ok else None
    except Exception:
        return None


def screenshot_step(driver: webdriver.Chrome, cfg: RunConfig, name: str) -> None:
    if not cfg.screenshot:
        return
    shot = save_screenshot(driver, cfg.screenshot_dir, prefix=name)
    if shot:
        print(f"Salvestasin screenshot'i: {shot}")


def ensure_screenshot_dir(cfg: RunConfig) -> RunConfig:
    if not cfg.screenshot:
        return cfg
    # Kui kasutaja annab '.', siis teeme sinna alla ajatempli-kataloogi,
    # et igast testist jääks eraldi komplekt pilte.
    base = cfg.screenshot_dir
    if base in (".", "./"):
        base = os.path.join(base, f"screens-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
    os.makedirs(base, exist_ok=True)
    return RunConfig(
        query=cfg.query,
        headless=cfg.headless,
        click_first_result=cfg.click_first_result,
        go_next_page=cfg.go_next_page,
        timeout_s=cfg.timeout_s,
        screenshot=cfg.screenshot,
        screenshot_dir=base,
        run_all=cfg.run_all,
    )


def run_all_steps_with_screenshots(driver: webdriver.Chrome, cfg: RunConfig) -> int:
    # 1) Ava Google
    open_google_home(driver)
    screenshot_step(driver, cfg, "01-open-google")

    # 2) Cookies (kui on)
    accepted = accept_cookies_if_present(driver, timeout_s=3)
    screenshot_step(driver, cfg, "02-after-cookies" if accepted else "02-no-cookies")

    # 3) Leia otsingukast
    search_box = find_search_box(driver, timeout_s=cfg.timeout_s)
    screenshot_step(driver, cfg, "03-found-search-box")

    # 4) Sisesta päring (enne submit)
    search_box.clear()
    search_box.send_keys(cfg.query)
    screenshot_step(driver, cfg, "04-typed-query")

    # 5) Esita otsing
    search_box.send_keys(Keys.RETURN)
    wait_for_results(driver, timeout_s=cfg.timeout_s)
    screenshot_step(driver, cfg, "05-results")

    # 6) (valikuline) klõpsa esimesel tulemusel
    if cfg.click_first_result:
        click_first_result_if_requested(driver, timeout_s=cfg.timeout_s)
        screenshot_step(driver, cfg, "06-clicked-first-result")

    # 7) (valikuline) järgmine leht
    if cfg.go_next_page:
        try:
            go_to_next_page_if_requested(driver, timeout_s=cfg.timeout_s)
            screenshot_step(driver, cfg, "07-next-page")
        except TimeoutException:
            screenshot_step(driver, cfg, "07-next-page-not-found")
            print("Järgmise lehe linki ei leitud (või Google muutis markup'i).")

    return 0


def main(argv: list[str]) -> int:
    # NB! `--task` on CLI tasemel, aga `RunConfig` jääb väikseks.
    ns = argparse.ArgumentParser(add_help=False)
    ns.add_argument("--task")
    known, _ = ns.parse_known_args(argv)

    cfg = ensure_screenshot_dir(parse_args(argv))
    driver = build_driver(headless=cfg.headless)

    try:
        task = (known.task or "google").strip().lower()
        if task == "assignment-1":
            return assignment_1_google_search_screenshot(driver, cfg)
        if task == "assignment-2":
            return assignment_2_quotes_print(driver, cfg)
        if task == "assignment-3":
            return assignment_3_add_remove_elements(driver, cfg)
        if task == "assignment-4":
            return assignment_4_login_check(driver, cfg)
        if task == "assignment-5":
            return assignment_5_navigation_checkboxes(driver, cfg)

        if cfg.run_all:
            try:
                return run_all_steps_with_screenshots(driver, cfg)
            except TimeoutException:
                url = driver.current_url or ""
                screenshot_step(driver, cfg, "error")
                if "google.com/sorry" in url:
                    print(
                        "Google suunas botikaitse (captcha) lehele. Proovi uuesti GUI režiimis või teise võrguga."
                    )
                    print(f"URL: {url}")
                    return 2
                raise

        try:
            perform_search(driver, query=cfg.query, timeout_s=cfg.timeout_s)
        except TimeoutException as e:
            # Kui Google suunab botikaitse lehele, siis tulemusi ei tulegi.
            url = driver.current_url or ""
            screenshot_step(driver, cfg, "error")
            if "google.com/sorry" in url:
                print("Google suunas botikaitse (captcha) lehele. Proovi uuesti GUI režiimis või teise võrguga.")
                print(f"URL: {url}")
                return 2
            raise
        print(f"Otsing sooritatud: {cfg.query!r}")

        if cfg.click_first_result:
            click_first_result_if_requested(driver, timeout_s=cfg.timeout_s)
            print("Klõpsasin esimesel tulemusel.")

        if cfg.go_next_page:
            try:
                go_to_next_page_if_requested(driver, timeout_s=cfg.timeout_s)
                print("Liikusin järgmisele tulemuste lehele.")
            except TimeoutException:
                print("Järgmise lehe linki ei leitud (või Google muutis markup'i).")

        screenshot_step(driver, cfg, "success")
        return 0
    finally:
        driver.quit()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))