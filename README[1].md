# Dot Game - Email Registration Version

Pilnai funkcionuojantis clicker žaidimas su email registracija, patvirtinimu ir progreso saugojimu.

## Funkcijos

✅ **Email registracija su patvirtinimu**
- Registracija su el. paštu
- Automatinis patvirtinimo laiško siuntimas per SendGrid
- **FALLBACK: Automatiškas kodo rodymas ekrane jei email nepavyksta**
- Resend funkcionalumas su manual kodu
- Saugus email patvirtinimas per URL arba kodą
- Prisijungimas tik su patvirtintais email

✅ **Pilnas žaidimas**
- Clicker mechanika su damage, crit chance, accuracy upgrades
- Energy sistema su recovery time
- Level progression su XP
- 5x5 inventory grid su item drops
- Auto-save kas 30 sekundžių
- Progreso saugojimas PostgreSQL duomenų bazėje

✅ **Saugi autentifikacija**
- Hashinti slaptažodžiai (SHA-256)
- Session management
- User progress isolation

## Setup

### 1. Duomenų bazė
Reikia PostgreSQL duomenų bazės. Nustatykite `DATABASE_URL` environment variable.

### 2. Email siuntimas
Reikia SendGrid API rakto. Nustatykite `SENDGRID_API_KEY` environment variable.

### 3. Paleidimas
```bash
python auth-server.py
```

Serveris paleidžiamas ant porto 5000.

## Failų struktūra

- `auth-server.py` - Pagrindinis serveris su autentifikacija ir API
- `auth-game-complete.html` - Frontend su žaidimo logika
- `game.js` - Originalus žaidimo failas (reference)
- `index.html` - Paprastas žaidimas be autentifikacijos
- `styles.css` - Žaidimo stiliai
- `complete-dot-game.html` - Pilnas žaidimas be auth

## API Endpoints

- `POST /api/register` - Registracija su email
- `POST /api/login` - Prisijungimas su email/password
- `POST /api/verify-email` - Email patvirtinimas (JSON)
- `GET /verify?token=...` - Email patvirtinimas per URL
- `POST /api/save-progress` - Progreso saugojimas
- `GET /api/load-progress/{user_id}` - Progreso užkrovimas

## Duomenų bazės schema

```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(64) NOT NULL,
    email_verified BOOLEAN DEFAULT FALSE,
    verification_token VARCHAR(64),
    token_expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE game_progress (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    game_data JSONB NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id)
);
```

## Technologijos

- **Backend**: Python HTTP Server, psycopg2, SendGrid
- **Frontend**: Vanilla HTML5, CSS3, JavaScript
- **Database**: PostgreSQL
- **Email**: SendGrid API
- **Security**: SHA-256 password hashing, HTTPS ready

---

**Autorius**: AI Assistant (Claude)
**Data**: 2025-08-15
**Versija**: Email Registration v1.0