<<<<<<< HEAD
# adplacelooker
=======
# 🏡 Nekretnine CG — Scraper Aplikacija

Pretraga oglasa za placeve i kuće u Crnoj Gori.

**Sajtovi**: Realitica · Estitor · Oglasi.rs · Pazar3.me

---

## 🚀 Pokretanje

```bash
# Uđi u folder
cd nekretnine

# Pokreni sve
docker compose up --build
```

Otvori browser: **http://localhost:3000**

---

## 🔍 Kako koristiti

1. Odaberi tip: **Sve / Placevi / Kuće**
2. Unesi max cijenu (default: 120.000 €)
3. Opciono upiši lokaciju (Podgorica, Bar, Budva...)
4. Odaberi broj stranica po sajtu (više = sporije ali više rezultata)
5. Klikni **Pretraži**

---

## ⚙️ Filteri u URL-u (direktno na API)

```
GET http://localhost:5000/api/scrape?tip=plac&max_cijena=50000&lokacija=podgorica&stranice=3
```

Parametri:
- `tip` — `plac`, `kuca`, `sve`
- `max_cijena` — broj u EUR (za kuće; placevi bez filtera)
- `lokacija` — grad ili naselje
- `stranice` — 1–5 (default: 2)

---

## 🛑 Zaustavljanje

```bash
docker compose down
```

---

## 📁 Struktura

```
nekretnine/
├── backend/
│   ├── app.py           # Flask API + scrapers
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/App.js       # React UI
│   ├── public/
│   ├── nginx.conf
│   └── Dockerfile
└── docker-compose.yml
```

---

## ⚠️ Napomena

Scraper koristi HTML parsing. Ako sajt promijeni strukturu ili koristi
JavaScript rendering, možda vrati manje rezultata. U tom slučaju
backend može biti dopunjen Playwright-om za full browser scraping.
>>>>>>> 3ea7054 (Initial commit: nekretnine scraper app)
