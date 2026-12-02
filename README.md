# Swipe dotazník

Běžící aplikace: https://swipe.sidd1337.dev

Webová aplikace vyvinutá v rámci diplomové práce na téma vývoje softwaru pro mobilní zařízení umožňující swipování při odpovídání na online dotazníky s adaptivní prezentací položek a vyhodnocováním dat.

Systém umožňuje psychologům vytvářet dotazníky, respondentům na ně odpovídat prostřednictvím swipe rozhraní a administrátorům spravovat uživatele a sledovat výsledky. Součástí je statistická analýza odpovědí pomocí Item Response Theory (IRT) a fuzzy logiky.

## Technologie

| Vrstva | Technologie |
|---|---|
| Frontend | React 19, Next.js 15, TypeScript, Tailwind CSS |
| Backend | Python 3.12, FastAPI, SQLAlchemy |
| Databáze | PostgreSQL 16 |
| Kontejnerizace | Docker, Docker Compose |

## Požadavky

**Doporučený způsob (Docker):**
- [Docker](https://www.docker.com/) a Docker Compose

**Ruční spuštění:**
- Node.js 20+
- Python 3.12+
- PostgreSQL 16

## Spuštění přes Docker Compose (doporučeno)

```bash
docker-compose up
```

Po spuštění jsou dostupné:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/docs
- Databáze: localhost:5433

## Ruční spuštění

### Backend

```bash
cd backend

# Vytvoření a aktivace virtuálního prostředí
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Instalace závislostí
pip install -r requirements.txt

# Spuštění vývojového serveru
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend API poté běží na http://localhost:8000. Dokumentace je dostupná na http://localhost:8000/docs.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend poté běží na http://localhost:3000.

## Proměnné prostředí

Před spuštěním backendu zkopírujte `backend/.env.example` na `backend/.env` a upravte hodnoty:

```bash
cp backend/.env.example backend/.env
```

```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5433/swipe_dotaznik
SECRET_KEY=                          # legacy, k podpisu JWT se nepoužívá (viz JWT klíče níže)
FIRST_ADMIN_EMAIL=admin@example.com
FIRST_ADMIN_PASSWORD=                # heslo pro výchozího administrátora
CORS_ORIGINS=["http://localhost:3000"]
```

## Migrace databáze

Na čisté databázi vytvoří kompletní schéma automaticky `Base.metadata.create_all` při startu backendu (`app/main.py`). Pozdější změny schématu na již existující databázi se aplikují ručně pomocí číslovaných SQL skriptů v adresáři `backend/migrations/`, v pořadí podle čísla a každý jednou na každé prostředí (dev, produkce):

```bash
psql "$DATABASE_URL" -f backend/migrations/001_rename_response_enum_unknown_to_dk.sql
```

Skripty jsou idempotentní (`IF NOT EXISTS`) a na konci každého z nich je zakomentovaný postup pro downgrade.

## JWT klíče

Backend podepisuje přihlašovací tokeny algoritmem RS256. Před prvním spuštěním je nutné vygenerovat pár klíčů (vytvoří soubory `backend/keys/jwt_private.pem` a `backend/keys/jwt_public.pem`, které nejsou součástí repozitáře):

```bash
cd backend
python scripts/generate_jwt_keys.py
```

Bez vygenerovaných klíčů backend nastartuje, ale každé přihlášení skončí chybou serveru.

## Výchozí přihlašovací údaje

Po prvním spuštění je automaticky vytvořen administrátorský účet podle hodnot `FIRST_ADMIN_EMAIL` a `FIRST_ADMIN_PASSWORD` nastavených v souboru `.env`.

## Struktura projektu

```
swipe-dotaznik/
├── backend/              # FastAPI aplikace, databázové modely, IRT analýza
│   ├── app/
│   │   ├── api/v1/       # REST endpointy (auth, dotazníky, respondenti, export)
│   │   ├── models/       # SQLAlchemy modely
│   │   ├── schemas/      # Pydantic schémata
│   │   └── services/     # Byznys logika (IRT, fuzzy logika, export)
│   ├── migrations/       # SQL migrační skripty
│   └── requirements.txt
├── frontend/             # Next.js 15 aplikace
│   ├── src/
│   │   ├── app/          # App Router stránky (admin, dotazník, přihlášení)
│   │   ├── components/   # React komponenty (swipe karty, grafy, admin panel)
│   │   └── i18n/         # Lokalizace (cs, en)
│   └── package.json
└── docker-compose.yml
```
