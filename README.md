# Vaizdo įrašų katalogai (ClipNote)

Saityno taikomųjų programų projektavimo (`T120B165`) laboratorinių darbų ir inžinerinio projekto ataskaita.

---

## 1. Sprendžiamo uždavinio aprašymas

### 1.1. Sistemos paskirtis

Sistemos tikslas – palengvinti vaizdo įrašų organizavimą, pakartotinį peržiūrėjimą ir informacijos paiešką „YouTube“ platformoje. Naudotojai gali grupuoti vaizdo įrašus į katalogus, rašyti anotacijas konkretiems laiko intervalams, peržiūrėti stenogramas ir atlikti semantinę paiešką katalogo lygmenyje.

Hierarchinis taikomosios srities duomenų sąryšis (vienas su daug):
`Catalog` → `Video` → `Annotation` (papildomai `Video` → `TranscriptChunk`).

### 1.2. Funkciniai reikalavimai

**Svečias (neprisijungęs naudotojas):**
1. Peržiūrėti pagrindinį puslapį ir viešus vaizdo įrašų katalogus, jų įrašus, stenogramas bei anotacijas.
2. Atlikti paiešką viešuose kataloguose.
3. Užsiregistruoti ir prisijungti (įskaitant pasirinktiną 2FA TOTP).

**Prisijungęs naudotojas – `viewer` (žiūrovas):**
1. Atlikti visus svečio veiksmus.
2. Kurti, redaguoti ir trinti savo anotacijas konkrečiam vaizdo įrašo laiko intervalui.
3. Atnaujinti prisijungimo sesiją (`refresh token`), įsijungti 2FA ir atsijungti.

**Prisijungęs naudotojas – `creator` (kūrėjas):**
1. Atlikti visus `viewer` veiksmus.
2. Kurti, redaguoti, trinti savo katalogus ir keisti jų viešumą (`public` / `private`).
3. Pridėti, redaguoti ir šalinti „YouTube“ vaizdo įrašus savo kataloguose.
4. Automatiškai parsiųsti arba rankiniu būdu įvesti/redaguoti vaizdo įrašų stenogramas.
5. Atlikti semantinę paiešką katalogo lygmenyje pagal stenogramas ir anotacijas.

**Administratorius – `admin`:**
1. Peržiūrėti, redaguoti ir šalinti visų naudotojų katalogus, vaizdo įrašus bei anotacijas.
2. Valdyti naudotojų paskyras ir jų roles (`/admin` moderavimo skydelyje).

---

## 2. Sistemos architektūra ir diegimo diagrama

- **Kliento pusė (`client/`):** Vue 3 + TypeScript + Vite + Tailwind CSS (CSR SPA), talpinama **Firebase Hosting**.
- **Serverio pusė (`backend/`):** Python 3.12 + FastAPI + SQLAlchemy (ORM), autentifikacija su PyJWT (HS256), `pwdlib[argon2]` ir `pyotp` (TOTP 2FA), talpinama **GCP Cloud Run** konteineryje.
- **Duomenų bazė ir semantinė paieška:** **Neon Serverless PostgreSQL** su `pgvector` plėtiniu (HNSW kosinuso indeksai) ir **Vertex AI Text Embedding** (`gemini-embedding-001`, 768 dim.). Lokaliai be išorinių raktų palaikomas SQLite + raktažodinės paieškos atsarginis režimas.
- **Slaptų raktų valdymas:** **GCP Secret Manager** (`DATABASE_URL`, `JWT_SECRET_KEY`).

![Diegimo diagrama](./docs/diegimo-diagrama.png)

- **Veikianti sistema (Frontend):** [https://vid-catalogue.web.app/](https://vid-catalogue.web.app/)

---

## 3. Naudotojo sąsajos projektas

### 3.1. Sąsajos maketai (Wireframes)

**Pagrindinis puslapis ir viešų katalogų sąrašas:**

![Pagrindinio puslapio wireframe](./wireframes/home.jpg)

**Naudotojo katalogų valdymo ir vaizdo įrašų pridėjimo langas:**

![Mano katalogų wireframe](./wireframes/my-catalogs.jpg)

**Katalogo darbo aplinka (grotuvas, paieška, stenograma ir anotacijos):**

![Katalogo peržiūros wireframe](./wireframes/catalog-view.jpg)

### 3.2. Realizuotos naudotojo sąsajos ekranvaizdžiai

**Pagrindinis puslapis ir viešų katalogų sąrašas:**

![Pagrindinis puslapis](./screenshots/home-page-web.jpg)

**Naudotojo katalogų valdymo ir vaizdo įrašų pridėjimo langas:**

![Mano katalogai](./screenshots/my-catalogs-web.jpg)

**Katalogo darbo aplinka (semantinė paieška, įterptas „YouTube“ grotuvas ir stenograma):**

![Katalogo darbo aplinka – viršutinė dalis](./screenshots/catalog-view-1-web.jpg)

**Katalogo vaizdo įrašų sąrašas ir anotacijų pridėjimo forma:**

![Katalogo darbo aplinka – vaizdo įrašų sąrašas](./screenshots/catalog-view-2-web.jpg)

---

## 4. API specifikacija (OpenAPI)

- **Skaitoma OpenAPI dokumentacija su užklausų/atsakų pavyzdžiais:** [`docs/api.md`](./docs/api.md)
- **Raw OpenAPI 3.1 JSON specifikacija:** [`backend/openapi.json`](./backend/openapi.json) ir [`backend/openapi.yaml`](./backend/openapi.yaml)
- **Bruno užklausų kolekcija:** [`bruno/`](./bruno/)
- **Interaktyvus Swagger UI (lokaliai):** `http://127.0.0.1:8000/docs`

---

## 5. Projekto struktūra ir paleidimas

- `backend/` – FastAPI REST API, SQLAlchemy modeliai, autentifikacija, semantinė paieška ir `Dockerfile`.
- `client/` – Vue 3 + TypeScript CSR kliento aplikacija.
- `bruno/` – Bruno API testavimo kolekcija.
- `docs/` – diegimo diagrama ir OpenAPI dokumentacija (`docs/api.md`).
- `wireframes/` – naudotojo sąsajos wireframe maketai.
- `screenshots/` – realizuotos naudotojo sąsajos ekranvaizdžiai.
- `deploy.sh`, `deploy.env.example`, `DEPLOYMENT.md` – diegimo į Neon, GCP Cloud Run ir Firebase Hosting skriptas bei instrukcija.

### Lokalus paleidimas

```bash
# 1. Backend (SQLite numatytasis režimas; Neon/Vertex AI: uv run --env-file .env uvicorn main:app --reload)
cd backend
uv sync
uv run python seed.py
uv run uvicorn main:app --reload

# 2. Frontend
cd client
npm ci
npm run dev
```

Diegimo į debesiją instrukcija pateikta faile [`DEPLOYMENT.md`](./DEPLOYMENT.md).

---

## 6. Išvados

1. Suprojektuota ir įgyvendinta vaizdo įrašų katalogų sudarymo ir paieškos programa. Darbo suskaidymas į trejas dalis (REST API modeliavimas, autorizacija ir kliento sąsaja) leido geriau įsigilinti fokusuojantis į siauresnės apimties pakeitimus ir pasitelkiant praėjusių dalių rezultatus kaip atramą.
2. *Code-first* būdu aprašyta trijų hierarchijos lygio (katalogų, vaizdo įrašų, vaizdo anotacijų) FastAPI sąsaja su autorizacija užtikrino paprastą ir standartinį duomenų manipuliavimą, tai padėjo rašant naudotojo sąsają, nes buvo aiškiai apibrėžti galimi veiksmai, atsakymai ir klaidos.
3. Kliento sąsajos realizacijai pasitelkti tinkami įrankiai palengvino darbą neprarandant kūrybinės laisvės. Naudoti [coolors.co](https://coolors.co/545e75-cdd5d1-304d6d-c98ca7-e76d83), grafinės sąsajos maketai (wireframes, 3.1.) ir Google Stitch norimo dizaino išgryninimui. Toliau Antigravity CLI gautą dizainą (html failų ir DESIGN.md dokumento) pritaikė prie jau esamos sąsajos. Rankiniu būdu prireikė keisti tik kelis mažesnius niuansus.
4. Panaudojus GCP debesijos paslaugas svetainė prieinama internetu [https://vid-catalogue.web.app/](https://vid-catalogue.web.app/).