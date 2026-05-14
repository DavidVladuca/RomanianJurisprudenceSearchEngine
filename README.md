# JurisFilter — Căutare Jurisprudență Românească

> Facut pentru mama mea, care este avocat și pierdea mult timp căutând jurisprudență pe mai multe site-uri diferite.
> Construit în mare parte prin **vibecoding** cu Claude Code și subagents.

---

## Ce face

JurisFilter caută simultan prin trei surse publice de jurisprudență românească și afișează rezultatele într-un singur loc, sortate cronologic, fără duplicate.

Introduci un termen — de exemplu `viol`, `furt`, `divorț`, `trafic de persoane` — și aplicația returnează hotărâri, dosare și spețe relevante din:

| Sursă | Ce conține | Tehnică |
|---|---|---|
| **rejust.ro** | Hotărâri judecătorești cu text integral | Selenium (login Keycloak) |
| **jurisprudenta.com** | Spețe cu instanță, tip document și titlu | Selenium (search form) |
| **portal.just.ro** | Dosare cu obiect, stadiu procesual și părți | SOAP API (`portalquery.just.ro`) |

Rezultatele sunt deduplicate (după URL și după hash titlu+dată), sortate de la cel mai recent la cel mai vechi, și pot fi limitate la 20 / 40 / 60 / 100.

---

## Cum se folosește

### Prima rulare (o singură dată)

1. Instalați [Python](https://www.python.org/downloads/) — bifați **"Add Python to PATH"** la instalare
2. Instalați [Google Chrome](https://www.google.com/chrome/) dacă nu îl aveți deja

### Rulare zilnică

**Dublu-click pe `start.bat`** — se deschide automat browserul cu aplicația.

Nu este nevoie de terminal, IDE, sau altceva.

### Credențiale rejust.ro

Prima dată, deschideți fișierul `credentials.json` și completați cu datele contului dvs. de pe rejust.ro:

```json
{
  "email": "adresa@email.ro",
  "password": "parola"
}
```

Fișierul este ignorat de git (nu se va încărca pe internet).

---

## Arhitectură

```
jurisprudence-filter/
│
├── app.py                    # Server Flask — rutele / și /cauta
├── search.py                 # Căutare și deduplicare pe date locale (sample)
│
├── rejust_scraper.py         # Selenium: login Keycloak → search → BeautifulSoup parse
├── jurisprudenta_scraper.py  # Selenium: JS form submit → BeautifulSoup parse
├── portal_just_scraper.py    # requests + SOAP → xml.etree parse (fără browser)
│
├── cache.py                  # SQLite: cache per (query, sursă), TTL 24h, requested_max
│
├── templates/
│   └── index.html            # UI complet (CSS animations, Intersection Observer, scroll bar)
│
├── data/
│   └── sample_docs.json      # Date locale pentru teste
│
├── credentials.json          # Email + parolă rejust.ro (ignorat de git)
├── cache.db                  # Cache SQLite generat automat (ignorat de git)
│
└── start.bat                 # Launcher: instalează dependențe, pornește serverul, deschide browserul
```

### Fluxul unei căutări

```
User tastează "viol" + apasă Caută
    │
    ▼
app.py /cauta
    │
    ├─ Pentru fiecare sursă selectată: verifică cache.db
    │       ├─ Cache valid (< 24h, fetched_max ≥ cerut) → servit instant
    │       └─ Cache inexistent / expirat → adăugat la lista de fetch
    │
    ├─ Fetch surse lipsă în PARALEL (ThreadPoolExecutor)
    │       ├─ rejust_scraper        → Chrome (Selenium) ~15-30s
    │       ├─ jurisprudenta_scraper → Chrome (Selenium) ~10s
    │       └─ portal_just_scraper   → HTTP SOAP request ~2s
    │
    ├─ Merge rezultate → sort după dată desc → dedup → slice la max_results
    │
    └─ Render index.html cu rezultatele
```

### Cache

Rezultatele sunt stocate în SQLite (`cache.db`) per `(query, sursă)`. TTL: 24 ore.

Logica de invalidare:
- `requested_max` este salvat la fiecare fetch — dacă ai cerut 20 și ai primit 17, cache-ul acceptă că 17 este tot ce există și nu mai re-fetchează la aceeași cerere
- Dacă ceri mai mult decât `requested_max` anterior (ex: 20 → 40), se re-fetchează automat
- Butonul „Reîmprospătează" forțează re-fetch indiferent

### De ce Selenium pentru două surse?

- **rejust.ro** — aplicație Blazor WebAssembly cu autentificare Keycloak, protecție Cloudflare Turnstile și AES-CBC encryption pe request-uri. Singurul mod de acces este un browser real.
- **jurisprudenta.com** — formularul POST returnează 500 din orice client HTTP; funcționează doar prin submit nativ în browser. Selenium rezolvă ambele.
- **portal.just.ro** — expune un serviciu SOAP public (`portalquery.just.ro/query.asmx`), deci nu are nevoie de browser.

---

## Dependențe

```
flask
selenium        # automatizare browser (rejust.ro, jurisprudenta.com)
beautifulsoup4  # parse HTML static
requests        # HTTP pentru portal.just.ro SOAP
```

Chrome trebuie instalat. Selenium Manager (inclus în Selenium 4.6+) descarcă ChromeDriver automat.

---

## Limitări cunoscute

- **rejust.ro** necesită cont (gratuit). Fără cont, această sursă nu funcționează.
- **jurisprudenta.com** nu are căutare keyword server-side funcțională; filtrăm client-side prin listing-ul lor cronologic — pentru termeni rari, rezultatele pot fi puține.
- **portal.just.ro** returnează dosare (metadate caz), nu textul integral al hotărârilor.
- Fiecare căutare nouă (fără cache) deschide 1-2 ferestre Chrome vizibile timp de ~30 secunde.
- Aplicația este concepută pentru un singur utilizator local, nu pentru deployment public.

---

## Cum a fost construit

Proiectul a fost construit prin **vibecoding** — adică am descris ce vreau în cuvinte, iar [Claude Code](https://claude.ai/code) a scris și corectat codul iterativ, folosind subagents specializați:

- `planner-agent` pentru planificarea fazelor
- `implementation-agent` pentru cod
- `tester-agent` pentru teste
- `code-reviewer-agent` pentru review

Fiecare sursă nouă a necesitat investigație live (scripturi de discovery care deschid browserul și inspectează DOM-ul), debug iterativ al selectorilor CSS, și ajustarea logicii de wait pentru Blazor / SharePoint.

Codul nu e perfect, dar face treaba. Mama are acum un singur loc unde caută.

---

*Construit cu ❤ pentru un avocat care merita un tool mai bun.*
