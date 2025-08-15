# Lokalinis serveris (be el. pašto paslaugų)

Šis `auth_server_local.py` leidžia paleisti žaidimą lokaliai **nekeičiant dizaino ar gameplay** ir pilnai ištestuoti:
- registraciją,
- el. pašto patvirtinimą (kodas **parodomas atsakyme/konsolėje**),
- prisijungimą,
- progreso saugojimą/krovimą,
- ir **resend** (su 60 s cooldown).

## Greitas startas (Windows / macOS / Linux)

```bash
# (rekomenduojama) sukurkite virtualią aplinką
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

# Paleiskite serveryje tame pačiame kataloge kaip ir HTML/JS/CSS failai
python auth_server_local.py
```

Atidarykite naršyklėje: http://localhost:5000/auth-game-complete.html  
(arba kitą jūsų HTML, kuris turi registraciją).

## API keliai (galimi alias'ai)

- `POST /api/register` → body: `{ "email": "...", "password": "..." }`  
  **Atsakyme grįžta `echo_code`** – patvirtinimo kodas lokaliam testavimui.

- `POST /api/verify-email` (alias: `/api/verify`) → `{ "email": "...", "code": "123456" }`

- `POST /api/login` → `{ "email": "...", "password": "..." }`  
  Atsakyme: `{ "ok": true, "token": "..." }`

- `POST /api/save` (alias: `/api/save-progress`) → `{ "token": "...", "progress": { ... } }`

- `GET/POST /api/load` (alias: `/api/load-progress`) → `{ "token": "..." }`  
  Arba per GET query `?token=...`

- `POST /api/resend-verification` (alias: `/api/resend`) → `{ "email": "..." }`  
  **Cooldown 60 s**, atsakyme vėl grįžta `echo_code` lokaliam testavimui.

> Pastaba: Jei jūsų frontendas naudoja kiek kitus kelius ar laukų pavadinimus – šiame serveryje sutvarkyti keli **alias'ai**, todėl dažniausiai nieko keisti nereikės.

## Tipinės problemos ir sprendimai

- **Nepasileidžia dėl port konflikto**:  
  Pabandykite `set PORT=5001` (Windows) arba `export PORT=5001` (macOS/Linux) ir paleiskite iš naujo.

- **CORS klaidos**:  
  Šis serveris tiekia **ir statinius failus, ir API** iš to paties adreso (`localhost:5000`), todėl CORS neturėtų kilti.

- **Resend neveikia**:  
  Bandant dažniau nei kas 60 s gausite 429 su likusiu sekundžių skaičiumi. Tai padaryta specialiai, kad būtų galima testuoti be flood'inimo.

- **Kur matyti patvirtinimo kodą?**  
  Jis grįžta API atsakyme lauke `echo_code`, taip pat išspausdinamas konsolėje, kur bėga serveris.

Sėkmės testuojant! 😎
