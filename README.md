# swiss-tool-app

Dva alata u jednoj aplikaciji:

1. **Nekretnine** — scrape prodaje u CG (Realitica, Estitor, Oglasi.rs, Pazar3, Freshestate, Patuljak, Oglasi.me)
2. **Vozila** — export oglasi sa [avto.net](https://www.avto.net/) i [mobile.de](https://www.mobile.de/)

Vozila (default): Tiguan, Kodiaq, Stelvio, Tarraco, XC60, RAV4 · od 2017 · 12–19k € · samo export

---

## Pokretanje

```bash
cd nekretnine
docker compose up --build
```

Browser:

- **http://swiss-tool-app:3847** (ako je hosts podešen)
- ili **http://localhost:3847**

API (opciono): **http://localhost:5847**

### Hosts (jednom)

Windows (`C:\Windows\System32\drivers\etc\hosts`) — pokreni Notepad kao Admin:

```
127.0.0.1   swiss-tool-app
```

---

## Portovi

| Servis   | Host port |
|----------|-----------|
| Frontend | **3847**  |
| Backend  | **5847**  |

Ne koristi 3000 / 5000.

---

## API

```
GET http://swiss-tool-app:3847/api/scrape?tip=plac&max_cijena=50000
GET http://swiss-tool-app:3847/api/cars?models=tiguan,kodiaq&min_cijena=12000&max_cijena=19000&min_godiste=2017
GET http://localhost:5847/api/health
```

---

## Napomena

- Na avto.net se uzimaju samo oglasi sa označenom **Export** cijenom.
- mobile.de često blokira botske zahtjeve (Akamai); UI uvijek nudi direktne filtrirane linkove.
