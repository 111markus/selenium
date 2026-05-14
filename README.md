# Google'i otsingu automatiseerimine Seleniumiga (Python)

See repo on väike näide, kuidas Seleniumiga Google'is otsingut automatiseerida:

- avab Google'i avalehe
- leiab otsingukasti ja sisestab päringu
- esitab otsingu
- (valikuline) klõpsab esimesel tulemuse lingil
- (valikuline) liigub järgmisele tulemuste lehele

## Nõuded

- Python 3.10+ (sobib ka uuem)
- Google Chrome (või kohanda kood Firefoxi jaoks)

## Paigaldus

### 1) Python

Kui Python pole paigaldatud, siis üks juhend (Windows):
https://www.digitalocean.com/community/tutorials/install-python-windows-10

(macOS-is on lihtne kasutada ka `brew install python`, kui Homebrew on olemas.)

### 2) Sõltuvused

Repo kasutab `requirements.txt` faili.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### 3) WebDriver (ChromeDriver)

Selenium 4.6+ kasutab vaikimisi **Selenium Manager**'it, mis leiab sobiva ChromeDriveri automaatselt.
Kui sul tekib driveri viga, siis alternatiivid:

- uuenda Seleniumit (`pip install -U selenium`)
- paigalda ChromeDriver käsitsi ja lisa PATH-i
- veendu, et Chrome on masinas ning versioon sobib driveriga

## Käivitamine

### Lihtne otsing

```bash
python main.py
```

### Oma päring

```bash
python main.py --query "Selenium Python"
```

### Headless režiim

```bash
python main.py --headless
```

### Valikulised sammud

```bash
python main.py --click-first
python main.py --next-page
python main.py --click-first --next-page
```

### Täiustatud ülesanded (1–5)

Kõik allolevad ülesanded on samas failis (`main.py`) ja neid saab käivitada `--task` lipuga.

> Google võib mõnikord Seleniumi (eriti headless) suunata botikaitsele (`/sorry`).
> See pole "viga" sinu koodis – see on Google'i kaitsemehhanism.

#### Ülesanne 1 – Google otsing + screenshot

- Avab Google'i, sisestab otsingusse sinu nime (kasuta `--query`) ja teeb screenshot'i.

```bash
python main.py --task assignment-1 --query "Sinu Nimi" --screenshot --screenshot-dir .
```

Tulemus: `screens-.../minu_otsing-YYYYMMDD-HHMMSS.png`

#### Ülesanne 2 – Leia mitu elementi (quotes.toscrape.com)

```bash
python main.py --task assignment-2
```

Tulemus: terminali väljund, kus on tsitaadid ja autorid.

#### Ülesanne 3 – Nuppudele klõpsamine (add/remove elements)

```bash
python main.py --task assignment-3
```

Tulemus: terminali väljund (mitu delete nuppu tekitati ja kustutati).

#### Ülesanne 4 – Vormitäitmine (login) + kontroll

```bash
python main.py --task assignment-4
```

Tulemus: terminalis `PASS` või `FAIL`.

#### Ülesanne 5 – Navigatsioon + checkboxid

```bash
python main.py --task assignment-5
```

Tulemus: terminalis teade, kas mõlemad checkboxid märgiti, ning `driver.back()` teeb tagasi-navigeerimise.

## Koodi selgitus (lühidalt)

- `build_driver(...)` – loob Chrome WebDriveri (vajadusel headless)
- `perform_search(...)` – avab Google'i ja teeb otsingu
- `accept_cookies_if_present(...)` – proovib küpsise-dialoogi nupu ära klõpsata
- `click_first_result_if_requested(...)` – klõpsab esimesel tulemusel
- `go_to_next_page_if_requested(...)` – liigub "Next" nupuga järgmisele lehele

## Väike testimisplaan

1. **Baassmoke-test (GUI):**
   - Käivita `python main.py`.
   - Ootus: avaneb Chrome, Google laeb, otsing tehakse, skript lõpetab ilma veata.

2. **Päringu variatsioon:**
   - Käivita `python main.py --query "ilm Tallinn"`.
   - Ootus: tulemuste lehel on näha sisestatud päring.

3. **Headless smoke-test:**
   - Käivita `python main.py --headless`.
   - Ootus: skript lõpetab ilma veata ka ilma brauseriaknata.

4. **Esimese tulemuse klõps:**
   - Käivita `python main.py --click-first`.
   - Ootus: avatakse üks tulemuse leht (URL muutub Google'i tulemuste URL-ist).

5. **Paginatsioon:**
   - Käivita `python main.py --next-page`.
   - Ootus: liikuda 2. lehele (kui "Next" on olemas). Kui mitte, kuvatakse teavitus.

6. **Negatiivne/robustsuse test:**
   - Keera internet korraks kinni või kasuta võrgu-blokeerimist.
   - Ootus: skript võib timeout'ida, kuid sulgeb brauseri korralikult (ei jää rippuma).

## Märkused

- Google'i HTML/selektorid muutuvad. Kui midagi katki läheb, kohanda selektoreid (`By.CSS_SELECTOR` jne).
- Kui Google botikaitse/robot-check ilmub, vähenda kiirust, proovi GUI režiimi või kasuta teist võrku.

Kui tahad sama otsingu-harjutust teha vähem "CAPTCHA" riskiga, proovi harjutamiseks ka Bing'i või DuckDuckGo'd.
