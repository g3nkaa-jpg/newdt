# Deploy į cloud (universalus)

Yra du keliai:

## A) Be Docker: per Git (Koyeb/Render/Railway ir pan.)
1. Įkelk šiuos failus į GitHub repo (`auth_server_local.py`, `requirements.txt`, `Procfile`, statiniai HTML/CSS/JS).
2. Platformoje sukurk naują „Web Service“ iš Git repo.
3. Build: `pip install -r requirements.txt`
4. Run komandą nustatyk `python auth_server_local.py` (arba palik `Procfile` jei platforma jį automatiškai naudoja).
5. Nustatyk `PORT` env (dauguma platformų paduoda automatiškai).
6. (Pasirinktinai) jei nori **išliekamos DB**, nurodyk `DOTGAME_DB` į nuolatinės atminties kelią (pvz. `/data/dotgame.db`) IR
   platformoje prijunk „volume“/„disk“. Jei to nenaudosi, SQLite failas gali prapulti po redeploy.

## B) Su Docker
1. `docker build -t dotgame:latest .`
2. `docker run -p 8080:8080 -e PORT=8080 dotgame:latest`
3. Atidaryk `http://localhost:8080/auth-game-complete.html`

### Pastabos
- **El. pašto patvirtinimas** šiame variante lokaliai *echo*'inamas atsakyme/konsolėje. Produkcijai prijunk Resend/Brevo ir vietoje echo
  išsiųsk kodą el. paštu.
- **DB**: pagal nutylėjimą `dotgame.db` SQLite failas tame pačiame kataloge. Cloud'e naudok „volume“ arba išorinę DB, kitaip duomenys gali dingti po redeploy.
