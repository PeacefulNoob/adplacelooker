import React, { useState, useCallback, useEffect } from "react";

const PO_STRANICI = 24;
const API = process.env.REACT_APP_API_URL || "";

const SAJTOVI_BOJE = {
  "Realitica":   "#3B82F6",
  "Estitor":     "#A855F7",
  "Oglasi.rs":   "#F59E0B",
  "Pazar3.me":   "#EC4899",
  "Freshestate": "#10B981",
  "Patuljak":    "#EF4444",
  "Oglasi.me":   "#0EA5E9",
  "Avto.net":    "#DC2626",
  "mobile.de":   "#F97316",
  "TehnoPlus":   "#22C55E",
  "Multicom":    "#3B82F6",
  "Tehnomax":    "#EF4444",
  "PC Gamer":    "#A855F7",
  "Tehnoplanet": "#F59E0B",
};

const TIP_BOJE = {
  "Plac":  "#22C55E",
  "Kuća":  "#FB923C",
  "Stan":  "#38BDF8",
};

const CAR_TIP_BOJE = {
  "VW Tiguan":          "#3B82F6",
  "Škoda Kodiaq":       "#22C55E",
  "Alfa Romeo Stelvio": "#EF4444",
  "Seat Tarraco":       "#F59E0B",
  "Volvo XC60":         "#6366F1",
  "Toyota RAV4":        "#14B8A6",
};

const OPSTINE = [
  "Podgorica", "Budva", "Bar", "Kotor", "Tivat", "Herceg Novi", "Cetinje",
  "Nikšić", "Danilovgrad", "Kolašin", "Ulcinj", "Bijelo Polje", "Žabljak",
  "Plužine", "Šavnik", "Pljevlja", "Mojkovac", "Berane", "Andrijevica",
  "Plav", "Rožaje", "Tuzi", "Petnjica", "Gusinje",
];

const NASELJA = {
  "Podgorica":   ["Tološi", "Zabjelo", "Stari Aerodrom", "Konik", "Gorica", "Donja Gorica", "Mareza", "Veruša", "Brskut"],
  "Budva":       ["Bečići", "Rafailovići", "Pržno", "Sveti Stefan", "Petrovac", "Buljarica", "Reževići"],
  "Bar":         ["Šušanj", "Tomba", "Zaljevo", "Mišići", "Veliki Pijesak", "Bartula"],
  "Kotor":       ["Dobrota", "Muo", "Prčanj", "Risan", "Perast", "Škaljari"],
  "Tivat":       ["Donja Lastva", "Krašići", "Radovići", "Đuraševići", "Gornja Lastva"],
  "Herceg Novi": ["Igalo", "Topla", "Savina", "Meljine", "Đenovići", "Kumbor", "Luštica", "Bijela"],
  "Cetinje":     ["Bajice", "Dobrska Župa", "Njeguši"],
  "Nikšić":      ["Trebjesa", "Grahovo"],
  "Danilovgrad": ["Spuž", "Martinići", "Grlić", "Novo Selo", "Daljam", "Velje Polje", "Kosić", "Ćurilac"],
  "Kolašin":     ["Mateševo", "Lipovo", "Smailagića Polje", "Morača", "Lijeva Rijeka", "Bare Kraljske", "Dragovića Polje", "Bakovići", "Trebaljevo", "Mioska", "Ravni", "Crkvine"],
  "Mojkovac":    ["Brskovo", "Štitarica", "Podbišće", "Prošćenje"],
  "Ulcinj":      ["Ada Bojana", "Valdanos", "Štoj", "Zoganje"],
};

const DEFAULT_CAR_MODELS = [
  { id: "tiguan", name: "VW Tiguan" },
  { id: "kodiaq", name: "Škoda Kodiaq" },
  { id: "stelvio", name: "Alfa Romeo Stelvio" },
  { id: "tarraco", name: "Seat Tarraco" },
  { id: "xc60", name: "Volvo XC60" },
  { id: "rav4", name: "Toyota RAV4" },
];

function Scanner({ text = "Pretražujem oglase..." }) {
  return (
    <div style={styles.scannerWrap}>
      <div style={styles.scannerGrid}>
        {Array.from({ length: 48 }).map((_, i) => (
          <div key={i} style={{
            ...styles.scannerDot,
            animationDelay: `${(i * 0.04).toFixed(2)}s`,
            opacity: Math.random() > 0.5 ? 0.6 : 0.15,
          }} />
        ))}
      </div>
      <div style={styles.scannerLine} />
      <p style={styles.scannerText}>{text}</p>
    </div>
  );
}

function formatCijena(txt) {
  if (!txt) return "—";
  const cleaned = txt.replace(/\s+/g, " ").trim();
  if (!cleaned.includes("€") && !cleaned.toLowerCase().includes("eur")) {
    return cleaned + " €";
  }
  return cleaned;
}

function OglasKartica({ oglas, idx, tipColors }) {
  const sajt_boja = SAJTOVI_BOJE[oglas.sajt] || "#6B7280";
  const tip_boja = (tipColors || TIP_BOJE)[oglas.tip] || "#6B7280";

  return (
    <div style={{ ...styles.kartica, animationDelay: `${idx * 0.04}s` }} className="kartica-anim">
      {oglas.slika && (
        <img
          src={oglas.slika}
          alt={oglas.naslov}
          style={styles.slika}
          loading="lazy"
          onError={e => { e.target.style.display = "none"; }}
        />
      )}

      <div style={styles.karticaHeader}>
        <span style={{ ...styles.badge, background: sajt_boja + "22", color: sajt_boja, border: `1px solid ${sajt_boja}44` }}>
          {oglas.sajt}
        </span>
        <span style={{ ...styles.badge, background: tip_boja + "22", color: tip_boja, border: `1px solid ${tip_boja}44` }}>
          {oglas.tip}
        </span>
        {oglas.export && (
          <span style={{ ...styles.badge, background: "#F59E0B22", color: "#F59E0B", border: "1px solid #F59E0B44" }}>
            Export
          </span>
        )}
      </div>

      <div style={styles.cijena}>
        {oglas.cijena
          ? <span style={styles.cijenaText}>{formatCijena(oglas.cijena)}</span>
          : <span style={styles.cijenaNA}>Cijena na upit</span>}
      </div>

      <p style={styles.naslov}>{oglas.naslov}</p>

      {(oglas.lokacija || oglas.godiste || oglas.km) && (
        <p style={styles.lokacija}>
          <span style={styles.pinIcon}>📍</span>
          {[
            oglas.lokacija,
            oglas.godiste ? String(oglas.godiste) : null,
            oglas.km ? `${oglas.km.toLocaleString("de-DE")} km` : null,
            oglas.kvadratura ? `${oglas.kvadratura.toLocaleString("de-DE")} m²` : null,
          ].filter(Boolean).join(" · ")}
        </p>
      )}

      {oglas.vrijeme && (
        <p style={styles.vrijeme}>
          <span style={styles.pinIcon}>🕒</span>
          {oglas.vrijeme}
        </p>
      )}

      {oglas.link && (
        <a href={oglas.link} target="_blank" rel="noopener noreferrer" style={styles.link}>
          Pogledaj oglas →
        </a>
      )}
    </div>
  );
}

function StatBar({ oglasi, tipColors }) {
  const bySajt = {};
  const byTip = {};
  oglasi.forEach(o => {
    bySajt[o.sajt] = (bySajt[o.sajt] || 0) + 1;
    byTip[o.tip] = (byTip[o.tip] || 0) + 1;
  });

  const cijene = oglasi.map(o => o.cijena_num).filter(Boolean);
  const avg = cijene.length ? Math.round(cijene.reduce((a, b) => a + b, 0) / cijene.length) : null;
  const min = cijene.length ? Math.min(...cijene) : null;
  const colors = tipColors || TIP_BOJE;

  return (
    <div style={styles.statBar}>
      <div style={styles.statItem}>
        <span style={styles.statNum}>{oglasi.length}</span>
        <span style={styles.statLabel}>Oglasi</span>
      </div>
      {Object.entries(bySajt).map(([sajt, n]) => (
        <div key={sajt} style={styles.statItem}>
          <span style={{ ...styles.statNum, color: SAJTOVI_BOJE[sajt] || "#fff" }}>{n}</span>
          <span style={styles.statLabel}>{sajt}</span>
        </div>
      ))}
      {Object.entries(byTip).map(([tip, n]) => (
        <div key={tip} style={styles.statItem}>
          <span style={{ ...styles.statNum, color: colors[tip] || "#fff" }}>{n}</span>
          <span style={styles.statLabel}>{tip}</span>
        </div>
      ))}
      {avg && (
        <div style={styles.statItem}>
          <span style={{ ...styles.statNum, fontFamily: "'JetBrains Mono', monospace", fontSize: 14 }}>
            ⌀ {avg.toLocaleString("hr")} €
          </span>
          <span style={styles.statLabel}>Prosjek</span>
        </div>
      )}
      {min && (
        <div style={styles.statItem}>
          <span style={{ ...styles.statNum, color: "#22C55E", fontFamily: "'JetBrains Mono', monospace", fontSize: 14 }}>
            ↓ {min.toLocaleString("hr")} €
          </span>
          <span style={styles.statLabel}>Najniža</span>
        </div>
      )}
    </div>
  );
}

function ResultsToolbar({ searchText, setSearchText, searching, sortBy, setSortBy, count }) {
  return (
    <div style={styles.toolbar}>
      <div style={styles.searchWrap}>
        <input
          type="text"
          value={searchText}
          onChange={e => setSearchText(e.target.value)}
          placeholder="Pretraži rezultate..."
          style={{ ...styles.input, width: 220 }}
        />
        {searching && <span style={styles.searchSpinner} />}
      </div>
      <select value={sortBy} onChange={e => setSortBy(e.target.value)} style={styles.select} aria-label="Sortiranje oglasa">
        <option value="default">Bez sortiranja</option>
        <option value="cijena_asc">Cijena: jeftinije</option>
        <option value="cijena_desc">Cijena: skuplje</option>
        <option value="vrijeme_desc">Objava: najnovije</option>
        <option value="vrijeme_asc">Objava: najstarije</option>
      </select>
      <span style={styles.countLabel}>{count} oglasa</span>
    </div>
  );
}

function Pagination({ page, setPage, ukupnoStranica }) {
  if (ukupnoStranica <= 1) return null;
  return (
    <div style={styles.pagination}>
      <button
        onClick={() => setPage(p => Math.max(1, p - 1))}
        disabled={page === 1}
        style={{ ...styles.pageBtn, ...(page === 1 ? styles.pageBtnDisabled : {}) }}
      >
        ← Prethodna
      </button>
      <span style={styles.pageInfo}>Stranica {page} / {ukupnoStranica}</span>
      <button
        onClick={() => setPage(p => Math.min(ukupnoStranica, p + 1))}
        disabled={page === ukupnoStranica}
        style={{ ...styles.pageBtn, ...(page === ukupnoStranica ? styles.pageBtnDisabled : {}) }}
      >
        Sljedeća →
      </button>
    </div>
  );
}

function useSortedPaged(oglasi, { requirePrice = true } = {}) {
  const [sortBy, setSortBy] = useState("default");
  const [searchText, setSearchText] = useState("");
  const [page, setPage] = useState(1);
  const [searching, setSearching] = useState(false);

  let prikazani = requirePrice ? oglasi.filter(o => o.cijena_num != null) : [...oglasi];
  if (searchText) {
    const q = searchText.toLowerCase();
    prikazani = prikazani.filter(o =>
      o.naslov?.toLowerCase().includes(q) ||
      o.lokacija?.toLowerCase().includes(q) ||
      o.tip?.toLowerCase().includes(q)
    );
  }

  if (sortBy === "cijena_asc") prikazani.sort((a, b) => (a.cijena_num || 9e9) - (b.cijena_num || 9e9));
  if (sortBy === "cijena_desc") prikazani.sort((a, b) => (b.cijena_num || 0) - (a.cijena_num || 0));
  if (sortBy === "vrijeme_desc" || sortBy === "vrijeme_asc") {
    prikazani.sort((a, b) => {
      const av = Number.isFinite(a.vrijeme_ts) ? a.vrijeme_ts : null;
      const bv = Number.isFinite(b.vrijeme_ts) ? b.vrijeme_ts : null;
      if (av == null && bv == null) return 0;
      if (av == null) return 1;
      if (bv == null) return -1;
      return sortBy === "vrijeme_desc" ? bv - av : av - bv;
    });
  }

  const ukupnoStranica = Math.max(1, Math.ceil(prikazani.length / PO_STRANICI));
  const trenutnaStranica = Math.min(page, ukupnoStranica);
  const stranicaItems = prikazani.slice((trenutnaStranica - 1) * PO_STRANICI, trenutnaStranica * PO_STRANICI);

  useEffect(() => { setPage(1); }, [oglasi, searchText, sortBy]);
  useEffect(() => {
    if (!searchText) { setSearching(false); return; }
    setSearching(true);
    const t = setTimeout(() => setSearching(false), 300);
    return () => clearTimeout(t);
  }, [searchText]);

  return {
    prikazani, stranicaItems, ukupnoStranica, trenutnaStranica,
    sortBy, setSortBy, searchText, setSearchText, searching, setPage,
  };
}

function NekretninePanel() {
  const [filters, setFilters] = useState({
    tip: "sve",
    min_cijena: "",
    max_cijena: "120000",
    min_kvadratura: "",
    max_kvadratura: "",
    lokacija: "",
    stranice: "2",
  });
  const [oglasi, setOglasi] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [searched, setSearched] = useState(false);
  const [aktivnoNaselje, setAktivnoNaselje] = useState(null);

  const handleSearch = useCallback(async () => {
    setLoading(true);
    setError(null);
    setSearched(true);

    const params = new URLSearchParams();
    if (filters.tip) params.append("tip", filters.tip);
    if (filters.min_cijena) params.append("min_cijena", filters.min_cijena);
    if (filters.max_cijena) params.append("max_cijena", filters.max_cijena);
    if (filters.min_kvadratura) params.append("min_kvadratura", filters.min_kvadratura);
    if (filters.max_kvadratura) params.append("max_kvadratura", filters.max_kvadratura);
    if (filters.lokacija) params.append("lokacija", filters.lokacija);
    if (filters.stranice) params.append("stranice", filters.stranice);

    try {
      const res = await fetch(`${API}/api/scrape?${params}`);
      const text = await res.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch {
        throw new Error(
          "Pretraga je predugačka ili je server pao. Smanji broj stranica ili odaberi jedan tip (npr. samo Stanovi)."
        );
      }
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setOglasi(data.oglasi || []);
    } catch (e) {
      setError("Greška pri dohvatanju podataka: " + e.message);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  const list = useSortedPaged(oglasi);
  let { prikazani } = list;

  if (aktivnoNaselje === "OSTALO") {
    const poznata = (NASELJA[filters.lokacija] || []).map(n => n.toLowerCase());
    prikazani = prikazani.filter(o => {
      const text = `${o.naslov || ""} ${o.lokacija || ""}`.toLowerCase();
      return !poznata.some(n => text.includes(n));
    });
  } else if (list.searchText && aktivnoNaselje && aktivnoNaselje !== "OSTALO") {
    // already filtered via searchText set by toggle
  }

  const ukupnoStranica = Math.max(1, Math.ceil(prikazani.length / PO_STRANICI));
  const trenutnaStranica = Math.min(list.trenutnaStranica, ukupnoStranica);
  const stranicaItems = prikazani.slice((trenutnaStranica - 1) * PO_STRANICI, trenutnaStranica * PO_STRANICI);

  useEffect(() => { setAktivnoNaselje(null); }, [filters.lokacija]);

  const naselja = NASELJA[filters.lokacija] || [];
  const toggleNaselje = (naselje) => {
    if (aktivnoNaselje === naselje) {
      setAktivnoNaselje(null);
      list.setSearchText("");
    } else {
      setAktivnoNaselje(naselje);
      list.setSearchText(naselje === "OSTALO" ? "" : naselje);
    }
  };

  return (
    <>
      <div style={styles.filterPanel}>
        <div style={styles.filterGrid}>
          <div style={styles.filterGroup}>
            <label style={styles.label}>Tip</label>
            <div style={styles.btnGroup}>
              {[["sve", "Sve"], ["plac", "Placevi"], ["kuca", "Kuće"], ["stan", "Stanovi"]].map(([v, l]) => (
                <button key={v} onClick={() => setFilters(f => ({ ...f, tip: v }))}
                  style={{ ...styles.toggleBtn, ...(filters.tip === v ? styles.toggleBtnActive : {}) }}>
                  {l}
                </button>
              ))}
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Cijena (€)</label>
            <div style={styles.btnGroup}>
              <input type="number" value={filters.min_cijena}
                onChange={e => setFilters(f => ({ ...f, min_cijena: e.target.value }))}
                placeholder="Min" style={{ ...styles.input, width: "50%" }} />
              <input type="number" value={filters.max_cijena}
                onChange={e => setFilters(f => ({ ...f, max_cijena: e.target.value }))}
                placeholder="Max" style={{ ...styles.input, width: "50%" }} />
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Kvadratura (m²)</label>
            <div style={styles.btnGroup}>
              <input type="number" value={filters.min_kvadratura}
                onChange={e => setFilters(f => ({ ...f, min_kvadratura: e.target.value }))}
                placeholder="Min" style={{ ...styles.input, width: "50%" }} />
              <input type="number" value={filters.max_kvadratura}
                onChange={e => setFilters(f => ({ ...f, max_kvadratura: e.target.value }))}
                placeholder="Max" style={{ ...styles.input, width: "50%" }} />
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Lokacija (opština)</label>
            <select value={filters.lokacija}
              onChange={e => setFilters(f => ({ ...f, lokacija: e.target.value }))}
              style={styles.select}>
              <option value="">Sve opštine</option>
              {OPSTINE.map(o => <option key={o} value={o}>{o}</option>)}
            </select>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label} title="Broj stranica rezultata koje se preuzimaju sa svakog sajta.">
              Stranice po sajtu ⓘ
            </label>
            <div style={styles.btnGroup}>
              {["1", "2", "3", "5"].map(v => (
                <button key={v} onClick={() => setFilters(f => ({ ...f, stranice: v }))}
                  style={{ ...styles.toggleBtn, ...(filters.stranice === v ? styles.toggleBtnActive : {}) }}>
                  {v}
                </button>
              ))}
            </div>
          </div>
        </div>

        {naselja.length > 0 && (
          <div style={styles.naseljaTabs}>
            {naselja.map(n => (
              <button key={n} onClick={() => toggleNaselje(n)}
                style={{ ...styles.naseljeTab, ...(aktivnoNaselje === n ? styles.naseljeTabActive : {}) }}>
                {n}
              </button>
            ))}
            <button onClick={() => toggleNaselje("OSTALO")}
              style={{ ...styles.naseljeTab, ...(aktivnoNaselje === "OSTALO" ? styles.naseljeTabActive : {}) }}>
              Ostalo
            </button>
          </div>
        )}

        <button onClick={handleSearch} disabled={loading}
          style={{ ...styles.searchBtn, ...(loading ? styles.searchBtnDisabled : {}) }}>
          {loading ? "Pretražujem..." : "🔍 Pretraži nekretnine"}
        </button>
      </div>

      <div style={styles.main}>
        {loading && <Scanner />}
        {error && <div style={styles.error}>{error}</div>}
        {!loading && searched && prikazani.length === 0 && !error && (
          <div style={styles.empty}>Nema rezultata za zadane filtere.</div>
        )}
        {!loading && prikazani.length > 0 && (
          <>
            <StatBar oglasi={prikazani} />
            <ResultsToolbar
              searchText={list.searchText} setSearchText={list.setSearchText}
              searching={list.searching} sortBy={list.sortBy} setSortBy={list.setSortBy}
              count={prikazani.length}
            />
            <div style={styles.grid}>
              {stranicaItems.map((oglas, i) => (
                <OglasKartica key={oglas.link || i} oglas={oglas} idx={i} />
              ))}
            </div>
            <Pagination page={trenutnaStranica} setPage={list.setPage} ukupnoStranica={ukupnoStranica} />
          </>
        )}
        {!searched && !loading && (
          <div style={styles.welcome}>
            <div style={styles.welcomeIcon}>🏡</div>
            <p style={styles.welcomeText}>Postavi filtere i klikni <strong>Pretraži</strong></p>
            <p style={styles.welcomeSub}>Prodaja · Realitica · Estitor · Oglasi.rs · Pazar3 · Freshestate · Patuljak · Oglasi.me</p>
          </div>
        )}
      </div>
    </>
  );
}

function VozilaPanel() {
  const [models] = useState(DEFAULT_CAR_MODELS);
  const [selected, setSelected] = useState(() => DEFAULT_CAR_MODELS.map(m => m.id));
  const [filters, setFilters] = useState({
    min_cijena: "12000",
    max_cijena: "19000",
    min_godiste: "2017",
    max_km: "150000",
    stranice: "2",
    sources: "avto,mobile",
    cockpit: false,
    camera: false,
    sensors: false,
  });
  const [oglasi, setOglasi] = useState([]);
  const [searchLinks, setSearchLinks] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [searched, setSearched] = useState(false);

  const list = useSortedPaged(oglasi, { requirePrice: false });

  const toggleModel = (id) => {
    setSelected(prev => prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]);
  };

  const toggleEq = (key) => {
    setFilters(f => ({ ...f, [key]: !f[key] }));
  };

  const handleSearch = useCallback(async () => {
    if (!selected.length) {
      setError("Odaberi barem jedan model.");
      return;
    }
    setLoading(true);
    setError(null);
    setSearched(true);

    const params = new URLSearchParams();
    params.append("models", selected.join(","));
    params.append("min_cijena", filters.min_cijena);
    params.append("max_cijena", filters.max_cijena);
    params.append("min_godiste", filters.min_godiste);
    if (filters.max_km) params.append("max_km", filters.max_km);
    params.append("stranice", filters.stranice);
    params.append("sources", filters.sources);
    if (filters.cockpit) params.append("cockpit", "1");
    if (filters.camera) params.append("camera", "1");
    if (filters.sensors) params.append("sensors", "1");

    try {
      const res = await fetch(`${API}/api/cars?${params}`);
      const text = await res.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch {
        throw new Error("Pretraga je predugačka ili je server pao.");
      }
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setOglasi(data.oglasi || []);
      setSearchLinks(data.search_links || []);
    } catch (e) {
      setError("Greška pri dohvatanju vozila: " + e.message);
    } finally {
      setLoading(false);
    }
  }, [selected, filters]);

  return (
    <>
      <div style={styles.filterPanel}>
        <div style={styles.filterGrid}>
          <div style={{ ...styles.filterGroup, flex: "1 1 100%" }}>
            <label style={styles.label}>Modeli</label>
            <div style={{ ...styles.btnGroup, flexWrap: "wrap" }}>
              {models.map(m => (
                <button key={m.id} onClick={() => toggleModel(m.id)}
                  style={{ ...styles.toggleBtn, ...(selected.includes(m.id) ? styles.toggleBtnActive : {}) }}>
                  {m.name}
                </button>
              ))}
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Cijena export (€)</label>
            <div style={styles.btnGroup}>
              <input type="number" value={filters.min_cijena}
                onChange={e => setFilters(f => ({ ...f, min_cijena: e.target.value }))}
                style={{ ...styles.input, width: 90 }} />
              <input type="number" value={filters.max_cijena}
                onChange={e => setFilters(f => ({ ...f, max_cijena: e.target.value }))}
                style={{ ...styles.input, width: 90 }} />
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Godište od</label>
            <input type="number" value={filters.min_godiste}
              onChange={e => setFilters(f => ({ ...f, min_godiste: e.target.value }))}
              style={{ ...styles.input, width: 90 }} />
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Max km</label>
            <input type="number" value={filters.max_km}
              onChange={e => setFilters(f => ({ ...f, max_km: e.target.value }))}
              placeholder="npr. 150000"
              style={{ ...styles.input, width: 110 }} />
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Oprema</label>
            <div style={{ ...styles.btnGroup, flexWrap: "wrap" }}>
              {[
                ["cockpit", "Digital cockpit"],
                ["camera", "Zadnja kamera"],
                ["sensors", "Senzori"],
              ].map(([k, l]) => (
                <button key={k} onClick={() => toggleEq(k)}
                  style={{ ...styles.toggleBtn, ...(filters[k] ? styles.toggleBtnActive : {}) }}>
                  {l}
                </button>
              ))}
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Izvori</label>
            <div style={styles.btnGroup}>
              {[
                ["avto,mobile", "Oba"],
                ["avto", "Avto.net"],
                ["mobile", "mobile.de"],
              ].map(([v, l]) => (
                <button key={v} onClick={() => setFilters(f => ({ ...f, sources: v }))}
                  style={{ ...styles.toggleBtn, ...(filters.sources === v ? styles.toggleBtnActive : {}) }}>
                  {l}
                </button>
              ))}
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Stranice (avto.net)</label>
            <div style={styles.btnGroup}>
              {["1", "2", "3"].map(v => (
                <button key={v} onClick={() => setFilters(f => ({ ...f, stranice: v }))}
                  style={{ ...styles.toggleBtn, ...(filters.stranice === v ? styles.toggleBtnActive : {}) }}>
                  {v}
                </button>
              ))}
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Uvjet</label>
            <span style={{ ...styles.badge, background: "#F59E0B22", color: "#F59E0B", border: "1px solid #F59E0B44", alignSelf: "center", padding: "6px 10px" }}>
              Samo export
            </span>
          </div>
        </div>

        <button onClick={handleSearch} disabled={loading}
          style={{ ...styles.searchBtn, ...(loading ? styles.searchBtnDisabled : {}) }}>
          {loading ? "Pretražujem vozila..." : "🚗 Pretraži vozila"}
        </button>
      </div>

      <div style={styles.main}>
        {loading && <Scanner text="Pretražujem avto.net / mobile.de..." />}
        {error && <div style={styles.error}>{error}</div>}

        {!loading && searchLinks.length > 0 && (
          <div style={styles.linkBar}>
            <span style={styles.linkBarLabel}>Direktni linkovi:</span>
            {searchLinks.map(l => (
              <span key={l.id} style={styles.linkChip}>
                <strong style={{ color: CAR_TIP_BOJE[l.name] || "#E2E8F0" }}>{l.name}</strong>
                {" "}
                <a href={l.avto} target="_blank" rel="noopener noreferrer" style={styles.miniLink}>avto.net</a>
                {" · "}
                <a href={l.mobile} target="_blank" rel="noopener noreferrer" style={styles.miniLink}>mobile.de</a>
              </span>
            ))}
          </div>
        )}

        {!loading && searched && list.prikazani.length === 0 && !error && (
          <div style={styles.empty}>
            Nema scrapanih rezultata. mobile.de često blokira botove — koristi direktne linkove iznad.
          </div>
        )}

        {!loading && list.prikazani.length > 0 && (
          <>
            <StatBar oglasi={list.prikazani} tipColors={CAR_TIP_BOJE} />
            <ResultsToolbar
              searchText={list.searchText} setSearchText={list.setSearchText}
              searching={list.searching} sortBy={list.sortBy} setSortBy={list.setSortBy}
              count={list.prikazani.length}
            />
            <div style={styles.grid}>
              {list.stranicaItems.map((oglas, i) => (
                <OglasKartica key={oglas.link || i} oglas={oglas} idx={i} tipColors={CAR_TIP_BOJE} />
              ))}
            </div>
            <Pagination page={list.trenutnaStranica} setPage={list.setPage} ukupnoStranica={list.ukupnoStranica} />
          </>
        )}

        {!searched && !loading && (
          <div style={styles.welcome}>
            <div style={styles.welcomeIcon}>🚗</div>
            <p style={styles.welcomeText}>Export vozila · 2017+ · 12–19k €</p>
            <p style={styles.welcomeSub}>Tiguan · Kodiaq · Stelvio · Tarraco · XC60 · RAV4 · avto.net · mobile.de</p>
          </div>
        )}
      </div>
    </>
  );
}

function TehnikaPanel() {
  const [query, setQuery] = useState("mašinica za brijanje");
  const [filters, setFilters] = useState({
    min_cijena: "20",
    max_cijena: "200",
  });
  const [oglasi, setOglasi] = useState([]);
  const [searchLinks, setSearchLinks] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [searched, setSearched] = useState(false);

  const tipColors = {
    "Top 1": "#22C55E",
    "Top 2": "#3B82F6",
    "Top 3": "#A855F7",
    "Top 4": "#F59E0B",
    "Top 5": "#EF4444",
  };

  const handleSearch = useCallback(async () => {
    if (!query.trim()) {
      setError("Unesi šta tražiš.");
      return;
    }
    setLoading(true);
    setError(null);
    setSearched(true);

    const params = new URLSearchParams();
    params.append("q", query.trim());
    params.append("min_cijena", filters.min_cijena || "0");
    params.append("max_cijena", filters.max_cijena || "999999");
    params.append("top", "5");

    try {
      const res = await fetch(`${API}/api/tech?${params}`);
      const text = await res.text();
      let data;
      try {
        data = JSON.parse(text);
      } catch {
        throw new Error("Pretraga je predugačka ili je server pao.");
      }
      if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
      setOglasi(data.oglasi || []);
      setSearchLinks(data.search_links || []);
    } catch (e) {
      setError("Greška pri pretrazi tehnike: " + e.message);
    } finally {
      setLoading(false);
    }
  }, [query, filters]);

  return (
    <>
      <div style={styles.filterPanel}>
        <div style={styles.filterGrid}>
          <div style={{ ...styles.filterGroup, flex: "1 1 280px" }}>
            <label style={styles.label}>Šta tražiš</label>
            <input
              type="text"
              value={query}
              onChange={e => setQuery(e.target.value)}
              onKeyDown={e => e.key === "Enter" && handleSearch()}
              placeholder="npr. mašinica za brijanje"
              style={{ ...styles.input, width: "100%", minWidth: 220 }}
            />
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Cijena (€)</label>
            <div style={styles.btnGroup}>
              <input type="number" value={filters.min_cijena}
                onChange={e => setFilters(f => ({ ...f, min_cijena: e.target.value }))}
                style={{ ...styles.input, width: 90 }} />
              <input type="number" value={filters.max_cijena}
                onChange={e => setFilters(f => ({ ...f, max_cijena: e.target.value }))}
                style={{ ...styles.input, width: 90 }} />
            </div>
          </div>

          <div style={styles.filterGroup}>
            <label style={styles.label}>Rezultat</label>
            <span style={{ ...styles.badge, background: "#22C55E22", color: "#22C55E", border: "1px solid #22C55E44", alignSelf: "center", padding: "6px 10px" }}>
              Top 5 lokalno
            </span>
          </div>
        </div>

        <button onClick={handleSearch} disabled={loading}
          style={{ ...styles.searchBtn, ...(loading ? styles.searchBtnDisabled : {}) }}>
          {loading ? "Tražim po shopovima..." : "🔌 Pretraži tehniku"}
        </button>
      </div>

      <div style={styles.main}>
        {loading && <Scanner text="TehnoPlus · Multicom · Tehnomax · PC Gamer · Tehnoplanet..." />}
        {error && <div style={styles.error}>{error}</div>}

        {!loading && searchLinks.length > 0 && (
          <div style={styles.linkBar}>
            {searchLinks.map(l => (
              <a key={l.id} href={l.url} target="_blank" rel="noopener noreferrer"
                style={{ ...styles.linkChip, color: "#38BDF8", textDecoration: "none" }}>
                {l.name} ↗
              </a>
            ))}
          </div>
        )}

        {!loading && searched && !error && (
          <>
            <StatBar oglasi={oglasi} tipColors={tipColors} />
            <div style={styles.grid}>
              {oglasi.map((o, i) => (
                <OglasKartica key={o.link + i} oglas={o} idx={i} tipColors={tipColors} />
              ))}
            </div>
            {oglasi.length === 0 && (
              <div style={styles.welcome}>
                <p style={styles.welcomeTitle}>Nema pogodaka u tom rasponu cijene</p>
                <p style={styles.welcomeSub}>Probaj širi budget ili drugačiji upit. Shop linkovi iznad i dalje rade.</p>
              </div>
            )}
          </>
        )}

        {!loading && !searched && (
          <div style={styles.welcome}>
            <p style={styles.welcomeTitle}>Tehnika CG</p>
            <p style={styles.welcomeSub}>Unesi proizvod · filter cijene · top 5 sa lokalnih shopova</p>
          </div>
        )}
      </div>
    </>
  );
}

export default function App() {
  const [mode, setMode] = useState("tehnika");

  const subtitle =
    mode === "nekretnine"
      ? "Nekretnine CG · Prodaja placeva, kuća i stanova"
      : mode === "vozila"
        ? "Vozila · Export · avto.net · mobile.de"
        : "Tehnika · Top 5 · lokalni shopovi CG";

  return (
    <div style={styles.app}>
      <header style={styles.header}>
        <div style={styles.headerInner}>
          <div>
            <h1 style={styles.h1}>
              <span style={styles.h1Accent}>swiss</span>-tool-app
            </h1>
            <p style={styles.subtitle}>{subtitle}</p>
          </div>
          <div style={styles.navTabs}>
            <button
              onClick={() => setMode("nekretnine")}
              style={{ ...styles.navTab, ...(mode === "nekretnine" ? styles.navTabActive : {}) }}
            >
              Nekretnine
            </button>
            <button
              onClick={() => setMode("vozila")}
              style={{ ...styles.navTab, ...(mode === "vozila" ? styles.navTabActive : {}) }}
            >
              Vozila
            </button>
            <button
              onClick={() => setMode("tehnika")}
              style={{ ...styles.navTab, ...(mode === "tehnika" ? styles.navTabActive : {}) }}
            >
              Tehnika
            </button>
            <div style={styles.headerDot} />
          </div>
        </div>
      </header>

      {mode === "nekretnine" ? <NekretninePanel /> : mode === "vozila" ? <VozilaPanel /> : <TehnikaPanel />}

      <style>{`
        * { box-sizing: border-box; }
        body { margin: 0; background: #0F1117; }
        @keyframes scanLine {
          0%   { top: 0%; }
          100% { top: 100%; }
        }
        @keyframes dotPulse {
          0%, 100% { opacity: 0.1; }
          50%       { opacity: 0.7; }
        }
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
        @keyframes fadeUp {
          from { opacity: 0; transform: translateY(16px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        .kartica-anim {
          animation: fadeUp 0.35s ease both;
        }
        input:focus, select:focus { outline: none; border-color: #22C55E !important; }
        button:hover:not(:disabled) { filter: brightness(1.15); }
      `}</style>
    </div>
  );
}

const styles = {
  app: {
    minHeight: "100vh",
    background: "#0F1117",
    fontFamily: "'Inter', sans-serif",
    color: "#E2E8F0",
  },
  header: {
    borderBottom: "1px solid #1E2330",
    padding: "24px 32px 20px",
    background: "linear-gradient(180deg, #13161F 0%, #0F1117 100%)",
  },
  headerInner: {
    maxWidth: 1200,
    margin: "0 auto",
    display: "flex",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 16,
    flexWrap: "wrap",
  },
  h1: {
    margin: 0,
    fontSize: 28,
    fontWeight: 700,
    letterSpacing: "-0.5px",
    color: "#F1F5F9",
  },
  h1Accent: {
    color: "#22C55E",
    fontFamily: "'JetBrains Mono', monospace",
  },
  subtitle: {
    margin: "4px 0 0",
    fontSize: 13,
    color: "#64748B",
    letterSpacing: "0.3px",
  },
  navTabs: {
    display: "flex",
    alignItems: "center",
    gap: 8,
  },
  navTab: {
    background: "#1E2330",
    border: "1px solid #2A3040",
    color: "#94A3B8",
    padding: "8px 16px",
    borderRadius: 8,
    fontSize: 13,
    fontWeight: 600,
    cursor: "pointer",
  },
  navTabActive: {
    background: "#22C55E22",
    border: "1px solid #22C55E66",
    color: "#22C55E",
  },
  headerDot: {
    width: 10, height: 10,
    borderRadius: "50%",
    background: "#22C55E",
    boxShadow: "0 0 12px #22C55E88",
    marginLeft: 4,
  },
  filterPanel: {
    background: "#13161F",
    borderBottom: "1px solid #1E2330",
    padding: "20px 32px",
  },
  filterGrid: {
    maxWidth: 1200,
    margin: "0 auto 16px",
    display: "flex",
    flexWrap: "wrap",
    gap: 20,
    alignItems: "flex-end",
  },
  filterGroup: {
    display: "flex",
    flexDirection: "column",
    gap: 6,
  },
  label: {
    fontSize: 11,
    fontWeight: 600,
    color: "#64748B",
    textTransform: "uppercase",
    letterSpacing: "0.8px",
  },
  btnGroup: {
    display: "flex",
    gap: 4,
  },
  toggleBtn: {
    background: "#1E2330",
    border: "1px solid #2A3040",
    color: "#94A3B8",
    padding: "6px 14px",
    borderRadius: 6,
    fontSize: 13,
    cursor: "pointer",
    transition: "all 0.15s",
  },
  toggleBtnActive: {
    background: "#22C55E22",
    border: "1px solid #22C55E66",
    color: "#22C55E",
  },
  naseljaTabs: {
    maxWidth: 1200,
    margin: "0 auto 16px",
    display: "flex",
    flexWrap: "wrap",
    gap: 6,
  },
  naseljeTab: {
    background: "#1E2330",
    border: "1px solid #2A3040",
    color: "#94A3B8",
    padding: "5px 12px",
    borderRadius: 16,
    fontSize: 12,
    cursor: "pointer",
    transition: "all 0.15s",
  },
  naseljeTabActive: {
    background: "#3B82F622",
    border: "1px solid #3B82F666",
    color: "#3B82F6",
  },
  searchWrap: {
    position: "relative",
    display: "flex",
    alignItems: "center",
  },
  searchSpinner: {
    position: "absolute",
    right: 10,
    width: 13,
    height: 13,
    border: "2px solid #2A3040",
    borderTopColor: "#22C55E",
    borderRadius: "50%",
    animation: "spin 0.6s linear infinite",
  },
  input: {
    background: "#1E2330",
    border: "1px solid #2A3040",
    color: "#E2E8F0",
    padding: "7px 12px",
    borderRadius: 6,
    fontSize: 13,
    transition: "border-color 0.15s",
  },
  select: {
    background: "#1E2330",
    border: "1px solid #2A3040",
    color: "#E2E8F0",
    padding: "7px 12px",
    borderRadius: 6,
    fontSize: 13,
    cursor: "pointer",
  },
  searchBtn: {
    display: "block",
    maxWidth: 1200,
    margin: "0 auto",
    width: "100%",
    padding: "12px",
    background: "linear-gradient(135deg, #16A34A, #22C55E)",
    border: "none",
    borderRadius: 8,
    color: "#fff",
    fontSize: 15,
    fontWeight: 600,
    cursor: "pointer",
    letterSpacing: "0.3px",
    transition: "all 0.2s",
  },
  searchBtnDisabled: {
    opacity: 0.5,
    cursor: "not-allowed",
  },
  main: {
    maxWidth: 1200,
    margin: "0 auto",
    padding: "24px 32px 48px",
  },
  linkBar: {
    display: "flex",
    flexWrap: "wrap",
    gap: 10,
    alignItems: "center",
    marginBottom: 20,
    padding: "12px 16px",
    background: "#13161F",
    border: "1px solid #1E2330",
    borderRadius: 10,
  },
  linkBarLabel: {
    fontSize: 12,
    color: "#64748B",
    textTransform: "uppercase",
    letterSpacing: "0.6px",
    marginRight: 4,
  },
  linkChip: {
    fontSize: 12,
    color: "#94A3B8",
    background: "#1E2330",
    padding: "4px 10px",
    borderRadius: 6,
  },
  miniLink: {
    color: "#3B82F6",
    textDecoration: "none",
  },
  scannerWrap: {
    position: "relative",
    height: 220,
    borderRadius: 12,
    border: "1px solid #22C55E33",
    overflow: "hidden",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    background: "#0D1015",
    marginBottom: 24,
  },
  scannerGrid: {
    position: "absolute",
    inset: 0,
    display: "grid",
    gridTemplateColumns: "repeat(12, 1fr)",
    gap: 8,
    padding: 16,
  },
  scannerDot: {
    width: 4, height: 4,
    borderRadius: "50%",
    background: "#22C55E",
    animation: "dotPulse 1.4s ease-in-out infinite",
    justifySelf: "center",
    alignSelf: "center",
  },
  scannerLine: {
    position: "absolute",
    left: 0, right: 0,
    height: 2,
    background: "linear-gradient(90deg, transparent, #22C55E, transparent)",
    animation: "scanLine 1.6s linear infinite",
    boxShadow: "0 0 12px #22C55E",
  },
  scannerText: {
    position: "relative",
    zIndex: 2,
    fontFamily: "'JetBrains Mono', monospace",
    color: "#22C55E",
    fontSize: 13,
    letterSpacing: "2px",
  },
  statBar: {
    display: "flex",
    flexWrap: "wrap",
    gap: 1,
    background: "#13161F",
    borderRadius: 10,
    border: "1px solid #1E2330",
    padding: "12px 20px",
    marginBottom: 20,
  },
  statItem: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
    padding: "0 16px",
    borderRight: "1px solid #1E2330",
  },
  statNum: {
    fontSize: 18,
    fontWeight: 700,
    color: "#F1F5F9",
    fontFamily: "'JetBrains Mono', monospace",
  },
  statLabel: {
    fontSize: 11,
    color: "#64748B",
    textTransform: "uppercase",
    letterSpacing: "0.6px",
    marginTop: 2,
  },
  toolbar: {
    display: "flex",
    alignItems: "center",
    gap: 12,
    marginBottom: 20,
    flexWrap: "wrap",
  },
  countLabel: {
    marginLeft: "auto",
    fontSize: 13,
    color: "#64748B",
    fontFamily: "'JetBrains Mono', monospace",
  },
  pagination: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: 16,
    marginTop: 28,
  },
  pageBtn: {
    background: "#1E2330",
    border: "1px solid #2A3040",
    color: "#E2E8F0",
    padding: "8px 16px",
    borderRadius: 6,
    fontSize: 13,
    cursor: "pointer",
    transition: "all 0.15s",
  },
  pageBtnDisabled: {
    opacity: 0.4,
    cursor: "not-allowed",
  },
  pageInfo: {
    fontSize: 13,
    color: "#94A3B8",
    fontFamily: "'JetBrains Mono', monospace",
  },
  grid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))",
    gap: 16,
  },
  kartica: {
    background: "#13161F",
    border: "1px solid #1E2330",
    borderRadius: 10,
    padding: "16px",
    display: "flex",
    flexDirection: "column",
    gap: 8,
    transition: "border-color 0.2s, transform 0.2s",
    cursor: "default",
  },
  slika: {
    width: "100%",
    height: 160,
    objectFit: "cover",
    borderRadius: 8,
    background: "#0D1015",
  },
  karticaHeader: {
    display: "flex",
    gap: 6,
    flexWrap: "wrap",
  },
  badge: {
    fontSize: 10,
    fontWeight: 600,
    padding: "2px 8px",
    borderRadius: 4,
    textTransform: "uppercase",
    letterSpacing: "0.6px",
  },
  cijena: {
    marginTop: 4,
  },
  cijenaText: {
    fontFamily: "'JetBrains Mono', monospace",
    fontSize: 20,
    fontWeight: 700,
    color: "#22C55E",
    letterSpacing: "-0.5px",
  },
  cijenaNA: {
    fontFamily: "'JetBrains Mono', monospace",
    fontSize: 13,
    color: "#64748B",
    fontStyle: "italic",
  },
  naslov: {
    margin: 0,
    fontSize: 13,
    color: "#CBD5E1",
    lineHeight: 1.5,
    display: "-webkit-box",
    WebkitLineClamp: 3,
    WebkitBoxOrient: "vertical",
    overflow: "hidden",
  },
  lokacija: {
    margin: 0,
    fontSize: 12,
    color: "#64748B",
    display: "flex",
    alignItems: "center",
    gap: 4,
  },
  vrijeme: {
    margin: 0,
    marginTop: 4,
    fontSize: 11,
    color: "#94A3B8",
    display: "flex",
    alignItems: "center",
    gap: 4,
  },
  pinIcon: { fontSize: 11 },
  link: {
    marginTop: 4,
    fontSize: 12,
    color: "#3B82F6",
    textDecoration: "none",
    fontWeight: 500,
  },
  error: {
    background: "#1F0A0A",
    border: "1px solid #7F1D1D",
    color: "#FCA5A5",
    padding: 16,
    borderRadius: 8,
    fontSize: 13,
  },
  empty: {
    textAlign: "center",
    color: "#64748B",
    padding: "60px 0",
    fontSize: 15,
  },
  welcome: {
    textAlign: "center",
    padding: "80px 0",
  },
  welcomeIcon: {
    fontSize: 48,
    marginBottom: 16,
  },
  welcomeText: {
    fontSize: 16,
    color: "#94A3B8",
    margin: 0,
  },
  welcomeSub: {
    fontSize: 13,
    color: "#4B5563",
    marginTop: 8,
    fontFamily: "'JetBrains Mono', monospace",
  },
};
