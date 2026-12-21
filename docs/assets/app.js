(() => {
  "use strict";

  const cards = Array.from(document.querySelectorAll(".studio"));
  const schedItems = Array.from(document.querySelectorAll(".sclass, .ttblk"));
  const buttons = Array.from(document.querySelectorAll(".filter[data-filter]"));
  const catButtons = Array.from(document.querySelectorAll(".filter[data-cat]"));
  const viewBtns = Array.from(document.querySelectorAll(".viewbtn"));
  const dayBtns = Array.from(document.querySelectorAll(".daytab"));
  const sdays = Array.from(document.querySelectorAll(".sday"));
  const countEl = document.getElementById("count");
  const petaSub = document.getElementById("peta-sub");
  const schedSub = document.getElementById("sched-sub");
  const emptyEl = document.getElementById("studios-empty");
  const legendEl = document.querySelector(".sched__legend");
  const ajakBanner = document.getElementById("ajak-banner");
  const studioPick = document.getElementById("studio-pick");
  const listPane = document.getElementById("sched-list");
  const calPane = document.getElementById("sched-cal");
  const mapEl = document.getElementById("map");
  const mapDataEl = document.getElementById("mapdata");
  const dayTabs = document.querySelector(".daytabs");
  const cityNames = { banjarbaru: "Banjarbaru", banjarmasin: "Banjarmasin" };
  const params = new URLSearchParams(window.location.search);

  // Tanya click tracker: every ask link carries data-tanya (event path like /tanya/<studio>/<day>-<time>-<class>).
  // Only fires when window.goatcounter is loaded (GoatCounter site code set in scripts/build_site.py); no cookies,
  // no personal data — just which class/studio button was tapped. Capture phase so it runs before the new tab opens.
  document.addEventListener(
    "click",
    (e) => {
      const a = e.target instanceof Element ? e.target.closest("a[data-tanya]") : null;
      if (!a) return;
      const gc = window.goatcounter;
      if (gc && typeof gc.count === "function") {
        try {
          gc.count({
            path: a.getAttribute("data-tanya"),
            title: a.getAttribute("data-tanya-title") || undefined,
            event: true,
          });
        } catch (err) {}
      }
    },
    true
  );

  // "Hari ini" = today's weekday in WITA (UTC+8); 0 = Senin … 6 = Minggu
  const wd = new Date().toLocaleDateString("en-GB", { timeZone: "Asia/Makassar", weekday: "short" });
  const today = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].indexOf(wd);

  let activeDay = null;
  let currentCity = "all";
  let currentCat = "all";
  let currentStudio = "all";
  let map = null;
  const cityGroups = {};
  let shownMapKey = null;
  const mapMarkers = [];

  function dayTabNum(day) {
    const b = dayBtns.find((x) => x.dataset.day === String(day));
    return b ? b.querySelector(".n") : null;
  }

  function updateDayCounts() {
    for (const day of sdays) {
      let n = 0;
      for (const item of day.querySelectorAll(".sclass")) if (!item.hidden) n += 1;
      const c = day.querySelector(".sday__count");
      if (c) c.textContent = n + " kelas";
      const nEl = dayTabNum(day.dataset.day);
      if (nEl) nEl.textContent = n;
    }
  }

  function renderDay() {
    if (activeDay === null) return;
    for (const day of sdays) {
      const on = Number(day.dataset.day) === activeDay;
      day.hidden = !on;
      if (!on) continue;
      const n = [...day.querySelectorAll(".sclass")].filter((li) => !li.hidden).length;
      const list = day.querySelector(".sday__list");
      const empty = day.querySelector(".sday__empty");
      if (list) list.hidden = n === 0;
      if (empty) empty.hidden = n > 0;
    }
  }

  function setDay(day, remember) {
    if (remember) clearAjakTarget();
    if (!dayBtns.some((b) => b.dataset.day === String(day))) day = today >= 0 ? today : 0;
    activeDay = Number(day);
    for (const b of dayBtns) {
      b.setAttribute("aria-pressed", String(Number(b.dataset.day) === activeDay));
    }
    renderDay();
    if (remember) {
      const url = new URL(window.location.href);
      url.searchParams.set("hari", String(activeDay));
      history.replaceState(null, "", url);
    }
  }

  for (const b of dayBtns) b.addEventListener("click", () => setDay(b.dataset.day, true));

  function matchesFilter(el, city, cat) {
    if (city !== "all" && el.dataset.city !== city) return false;
    if (cat !== "all" && !(el.dataset.cats || "").split(" ").includes(cat)) return false;
    return true;
  }

  function countCards(city, cat) {
    let n = 0;
    for (const card of cards) if (matchesFilter(card, city, cat)) n += 1;
    return n;
  }

  function catLabel(cat) {
    const b = catButtons.find((x) => x.dataset.cat === cat);
    return b ? b.dataset.label || b.textContent.trim() : cat;
  }

  function studioLabel(id) {
    if (!studioPick || id === "all") return "";
    const opt = Array.from(studioPick.options).find((o) => o.value === id);
    return opt ? opt.textContent.split(" · ")[0] : id;
  }

  function applyFilters() {
    let shown = 0;
    for (const card of cards) {
      const visible = matchesFilter(card, currentCity, currentCat);
      card.hidden = !visible;
      if (visible) shown += 1;
    }
    if (emptyEl) emptyEl.hidden = shown > 0;
    let nClass = 0;
    for (const item of schedItems) {
      const visible = matchesFilter(item, currentCity, currentCat) &&
        (currentStudio === "all" || item.dataset.studioId === currentStudio);
      item.hidden = !visible;
      if (visible && item.classList.contains("sclass")) nClass += 1;
    }
    if (petaSub) {
      petaSub.textContent = currentCity === "all"
        ? `${shown} studio · Banjarbaru ${countCards("banjarbaru", currentCat)} · Banjarmasin ${countCards("banjarmasin", currentCat)} · ketuk pin untuk buka studio`
        : `${shown} studio · ketuk pin untuk buka studio`;
    }
    if (schedSub) {
      schedSub.textContent = currentStudio === "all"
        ? `${nClass} kelas dari ${shown} studio`
        : `${nClass} kelas · ${studioLabel(currentStudio)}`;
    }
    if (legendEl) legendEl.hidden = currentStudio !== "all";
    showMapFilter(currentCity, currentCat);
    updateDayCounts();
    renderDay();
    for (const btn of buttons) {
      btn.setAttribute("aria-pressed", String(btn.dataset.filter === currentCity));
      const n = btn.querySelector(".n");
      if (n) n.textContent = countCards(btn.dataset.filter, currentCat);
    }
    for (const btn of catButtons) {
      btn.setAttribute("aria-pressed", String(btn.dataset.cat === currentCat));
      const n = btn.querySelector(".n");
      if (n) n.textContent = countCards(currentCity, btn.dataset.cat);
    }
    if (countEl) {
      const where = currentCity === "all" ? "di dua kota" : `di ${cityNames[currentCity] || currentCity}`;
      countEl.textContent = currentCat === "all"
        ? `${shown} studio ${where}`
        : `${shown} studio ${where} · ${catLabel(currentCat)}`;
    }
  }

  function setCity(city, remember) {
    if (remember) clearAjakTarget();
    if (!buttons.some((btn) => btn.dataset.filter === city)) city = "all";
    currentCity = city;
    applyFilters();
    if (remember) {
      const url = new URL(window.location.href);
      if (city === "all") url.searchParams.delete("kota");
      else url.searchParams.set("kota", city);
      history.replaceState(null, "", url);
    }
  }

  function setCat(cat, remember) {
    if (remember) clearAjakTarget();
    if (!catButtons.some((btn) => btn.dataset.cat === cat)) cat = "all";
    currentCat = cat;
    applyFilters();
    if (remember) {
      const url = new URL(window.location.href);
      if (cat === "all") url.searchParams.delete("jenis");
      else url.searchParams.set("jenis", cat);
      history.replaceState(null, "", url);
    }
  }

  function setStudio(id, remember) {
    if (remember) clearAjakTarget();
    if (!studioPick || !Array.from(studioPick.options).some((o) => o.value === id)) id = "all";
    currentStudio = id;
    if (studioPick && studioPick.value !== id) studioPick.value = id;
    applyFilters();
    if (remember) {
      const url = new URL(window.location.href);
      if (id === "all") url.searchParams.delete("studio");
      else url.searchParams.set("studio", id);
      history.replaceState(null, "", url);
    }
  }

  if (studioPick) studioPick.addEventListener("change", () => setStudio(studioPick.value, true));

  document.addEventListener("click", (e) => {
    const a = e.target && e.target.closest ? e.target.closest("[data-pick-studio]") : null;
    if (a) setStudio(a.dataset.pickStudio, true);
  });

  for (const btn of buttons) {
    btn.addEventListener("click", () => setCity(btn.dataset.filter, true));
  }
  for (const btn of catButtons) {
    btn.addEventListener("click", () => setCat(btn.dataset.cat, true));
  }

  function setView(view, remember) {
    if (remember) clearAjakTarget();
    if (!viewBtns.some((b) => b.dataset.view === view)) view = "list";
    if (listPane) listPane.hidden = view !== "list";
    if (calPane) calPane.hidden = view !== "kalender";
    if (dayTabs) dayTabs.hidden = view !== "list";
    for (const btn of viewBtns) {
      btn.setAttribute("aria-pressed", String(btn.dataset.view === view));
    }
    if (remember) {
      const url = new URL(window.location.href);
      if (view === "list") url.searchParams.delete("tampilan");
      else url.searchParams.set("tampilan", view);
      history.replaceState(null, "", url);
    }
  }

  for (const btn of viewBtns) {
    btn.addEventListener("click", () => setView(btn.dataset.view, true));
  }

  // ---------- ajak teman: shareable ?kelas= link + chat template (Grab/Gojek-style "ajak") ----------

  function ajakLink(key) {
    // Always share the primary domain, even when the page is opened on the github.io mirror.
    const onGitHub = /\.github\.io$/i.test(window.location.hostname);
    const base = onGitHub ? "https://jeda.mayden.id/" : window.location.origin + window.location.pathname;
    return base + "?kelas=" + encodeURIComponent(key);
  }

  function trackAjak(key, title) {
    const gc = window.goatcounter;
    if (gc && typeof gc.count === "function") {
      try { gc.count({ path: "/ajak/" + key, title: title || "Ajak teman", event: true }); } catch (err) {}
    }
  }

  function shareAjak(btn) {
    const key = btn.dataset.ajak;
    if (!key) return;
    const text = (btn.dataset.ajakText || "Yuk ikut kelas ini bareng!") + "\n" + ajakLink(key);
    trackAjak(key, btn.dataset.ajakText);
    if (navigator.share) {
      navigator.share({ text }).catch((err) => {
        if (err && err.name === "AbortError") return;
        window.open("https://wa.me/?text=" + encodeURIComponent(text), "_blank", "noopener");
      });
      return;
    }
    window.open("https://wa.me/?text=" + encodeURIComponent(text), "_blank", "noopener");
  }

  document.addEventListener("click", (e) => {
    const btn = e.target instanceof Element ? e.target.closest("[data-ajak]") : null;
    if (btn) shareAjak(btn);
  });

  function clearAjakTarget() {
    document.querySelectorAll(".sclass.is-ajak").forEach((el) => el.classList.remove("is-ajak"));
    if (ajakBanner) ajakBanner.hidden = true;
    const url = new URL(window.location.href);
    if (url.searchParams.has("kelas")) {
      url.searchParams.delete("kelas");
      history.replaceState(null, "", url);
    }
  }

  function showAjakTarget() {
    const key = params.get("kelas");
    if (!key) return;
    const row = Array.from(document.querySelectorAll(".sclass[data-kelas]")).find((el) => el.dataset.kelas === key);
    if (!row) return;
    const day = row.closest(".sday") ? Number(row.closest(".sday").dataset.day) : 0;
    setCity("all", false);
    setCat("all", false);
    setStudio("all", false);
    setView("list", false);
    setDay(day, false);
    row.classList.add("is-ajak");
    if (ajakBanner) {
      const nameEl = row.querySelector(".sclass__name");
      const metaEl = row.querySelector(".sclass__meta");
      const name = nameEl && nameEl.firstChild ? nameEl.firstChild.textContent.trim() : "kelas ini";
      const studio = metaEl && metaEl.firstChild ? metaEl.firstChild.textContent.replace(/\s*·\s*$/, "").trim() : "";
      ajakBanner.textContent = "Kamu diajak ikut " + name + (studio ? " · " + studio : "") + " — tanya slot lewat tombol Tanya.";
      ajakBanner.hidden = false;
    }
    if (dayTabs) {
      const active = dayBtns.find((b) => b.getAttribute("aria-pressed") === "true");
      if (active) {
        const r = active.getBoundingClientRect();
        const tr = dayTabs.getBoundingClientRect();
        dayTabs.scrollLeft += Math.round(r.left - tr.left) - 8;
      }
    }
    requestAnimationFrame(() => row.scrollIntoView({ block: "center" }));
  }


  // ---------- peta (Leaflet + markercluster, vendored) ----------

  function mapPinIcon(city) {
    const fill = city === "banjarbaru" ? "#5E4F75" : "#A9586A";
    return L.divIcon({
      className: "jeda-pin-wrap",
      html:
        '<svg width="28" height="36" viewBox="0 0 28 36" aria-hidden="true">' +
        '<path d="M14 1.8C7.7 1.8 2.6 6.8 2.6 13c0 8.6 11.4 20.2 11.4 20.2S25.4 21.6 25.4 13C25.4 6.8 20.3 1.8 14 1.8z" fill="' + fill + '" stroke="#fff" stroke-width="2"/>' +
        '<circle cx="14" cy="13" r="4.4" fill="#fff"/></svg>',
      iconSize: [28, 36],
      iconAnchor: [14, 34],
    });
  }

  function clusterIcon(c) {
    const cities = new Set(c.getAllChildMarkers().map((m) => m.jedaCity));
    const city = cities.size === 1 ? Array.from(cities)[0] : "";
    const names = c.getAllChildMarkers().map((m) => m.options.title || "").filter(Boolean).join(", ");
    return L.divIcon({
      className: "jeda-cluster-wrap",
      html: '<div class="jeda-cluster" data-city="' + city + '" title="' + names.replace(/"/g, "&quot;") + '"><span>' + c.getChildCount() + "</span></div>",
      iconSize: [34, 34],
      iconAnchor: [17, 17],
    });
  }

  function openStudio(id) {
    const el = document.getElementById(id);
    if (!el) return;
    document.querySelectorAll(".studio.is-target").forEach((x) => x.classList.remove("is-target"));
    el.classList.add("is-target");
    el.scrollIntoView({ behavior: "smooth", block: "center" });
    try { history.replaceState(null, "", "#" + id); } catch (e) {}
  }

  function showMapFilter(city, cat) {
    if (!map) return;
    if (city !== "all" && !cityGroups[city]) city = "all";
    const key = city + "|" + cat;
    if (shownMapKey === key) return;
    shownMapKey = key;
    const vis = [];
    for (const m of mapMarkers) {
      const on = (city === "all" || m.jedaCity === city) &&
        (cat === "all" || (m.jedaCats || "").split(" ").includes(cat));
      const g = cityGroups[m.jedaCity];
      if (!g) continue;
      if (on) {
        if (!g.hasLayer(m)) g.addLayer(m);
        vis.push(m);
      } else if (g.hasLayer(m)) {
        g.removeLayer(m);
      }
    }
    for (const c of Object.keys(cityGroups)) {
      const g = cityGroups[c];
      const want = vis.some((m) => m.jedaCity === c);
      if (want && !map.hasLayer(g)) map.addLayer(g);
      if (!want && map.hasLayer(g)) map.removeLayer(g);
    }
    if (!vis.length) return;
    map.fitBounds(L.latLngBounds(vis.map((m) => m.getLatLng())).pad(0.12), { animate: false, maxZoom: 15 });
  }

  const OSM_ATTR = '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors';
  const VEC_ATTR = '&copy; <a href="https://openfreemap.org" target="_blank" rel="noopener">OpenFreeMap</a> &copy; <a href="https://www.openmaptiles.org/" target="_blank" rel="noopener">OpenMapTiles</a> Data from <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>';
  const VEC_STYLE = "https://tiles.openfreemap.org/styles/positron";
  let baseRaster = null;

  function webglOk() {
    try { const c = document.createElement("canvas"); return !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (e) { return false; }
  }

  function loadOnce(src, isCss) {
    const sel = isCss ? 'link[href="' + src + '"]' : 'script[src="' + src + '"]';
    const found = document.querySelector(sel);
    if (found && found._p) return found._p;
    const el = document.createElement(isCss ? "link" : "script");
    const p = new Promise((res, rej) => { el.onload = res; el.onerror = rej; });
    if (isCss) { el.rel = "stylesheet"; el.href = src; } else { el.src = src; el.async = false; }
    el._p = p;
    document.head.appendChild(el);
    return p;
  }

  // Base map: vector (OpenFreeMap Positron, MapLibre GL) first; raster OSM stays as the fallback.
  function useVectorBase() {
    if (!map || !webglOk()) return;
    loadOnce("vendor/maplibre/maplibre-gl.css", true).catch(() => {});
    loadOnce("vendor/maplibre/maplibre-gl.js", false)
      .then(() => loadOnce("vendor/maplibre/leaflet-maplibre-gl.js", false))
      .then(() => {
        if (!map || !window.maplibregl || !L.maplibreGL) return;
        let vec;
        try { vec = L.maplibreGL({ style: VEC_STYLE, attributionControl: false, interactive: false, fadeDuration: 0 }); } catch (e) { return; }
        vec.addTo(map);
        map.attributionControl.addAttribution(VEC_ATTR);
        const gl = vec.getMaplibreMap();
        let got = false, errs = 0;
        const drop = () => {
          if (got) return;
          clearTimeout(timer);
          try { map.removeLayer(vec); } catch (e) {}
          map.attributionControl.removeAttribution(VEC_ATTR);
        };
        const timer = setTimeout(drop, 8000);
        gl.on("error", () => { errs += 1; if (errs >= 3 || !gl.isStyleLoaded()) drop(); });
        gl.on("data", (e) => {
          if (got || e.dataType !== "source" || !e.tile) return;
          got = true;
          clearTimeout(timer);
          map.attributionControl.removeAttribution(OSM_ATTR);
          if (baseRaster) { map.removeLayer(baseRaster); baseRaster = null; }
        });
      })
      .catch(() => {});
  }

  // Pin name labels: above the pin by default; slide sideways to stay inside the map, or flip to
  // bottom/right/left, when they would overlap other labels or pins (lowest overlap cost wins).
  function boxesOverlap(a, b) {
    return overlapArea(a, b) > 0;
  }

  function overlapArea(a, b) {
    const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
    const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    return w > 0 && h > 0 ? w * h : 0;
  }

  function placeMapLabels() {
    if (!map || !mapEl) return;
    const bounds0 = mapEl.getBoundingClientRect();
    const items = [];
    for (const m of mapMarkers) {
      const el = m.getElement ? m.getElement() : null;
      const tip = m.getTooltip ? m.getTooltip() : null;
      const tel = tip && tip.getElement ? tip.getElement() : null;
      if (!el || !tel || !tip._updatePosition) continue;
      const pin = el.getBoundingClientRect();
      // ignore markers sitting outside the visible map (their DOM elements still exist off-screen)
      if (pin.right < bounds0.left - 40 || pin.left > bounds0.right + 40 ||
          pin.bottom < bounds0.top - 60 || pin.top > bounds0.bottom + 60) continue;
      items.push({ tip, tel, pin });
    }
    if (!items.length) return;
    const bounds = bounds0;
    const pins = items.map((it) => it.pin);
    const placed = [];
    const order = items.slice().sort((a, b) => a.pin.top - b.pin.top || a.pin.left - b.pin.left);
    for (const it of order) {
      const w = it.tel.offsetWidth, h = it.tel.offsetHeight;
      const cx = (it.pin.left + it.pin.right) / 2 - bounds.left;
      const naturalLeft = cx - w / 2;
      const dx = Math.min(Math.max(naturalLeft, 2), Math.max(2, bounds.width - 2 - w)) - naturalLeft;
      const cands = [
        ["top", [dx, -34]],
        ["bottom", [dx, 8]],
        ["right", [18, -18]],
        ["left", [-18, -18]],
        ["bottom", [dx - 24, 8]],
        ["bottom", [dx + 24, 8]],
        ["top", [dx - 24, -34]],
        ["top", [dx + 24, -34]],
        ["bottom", [dx - 48, 8]],
        ["bottom", [dx + 48, 8]],
      ];
      let best = null;
      for (const [dir, off] of cands) {
        it.tip.options.direction = dir;
        it.tip.options.offset = off;
        it.tip._updatePosition();
        const r = it.tel.getBoundingClientRect();
        let cost = 0;
        if (r.left < bounds.left + 2) cost += (bounds.left + 2 - r.left) * r.height;
        if (r.right > bounds.right - 2) cost += (r.right - (bounds.right - 2)) * r.height;
        if (r.top < bounds.top + 2) cost += (bounds.top + 2 - r.top) * r.width;
        if (r.bottom > bounds.bottom - 2) cost += (r.bottom - (bounds.bottom - 2)) * r.width;
        for (const p of pins) if (p !== it.pin) cost += overlapArea(r, p);
        for (const l of placed) cost += overlapArea(r, l);
        if (!best || cost < best.cost) best = { dir, off, cost };
        if (cost === 0) break;
      }
      it.tip.options.direction = best.dir;
      it.tip.options.offset = best.off;
      it.tip._updatePosition();
      placed.push(it.tel.getBoundingClientRect());
    }
  }

  let mapLabelTimer = null;
  function scheduleMapLabels() {
    clearTimeout(mapLabelTimer);
    mapLabelTimer = setTimeout(placeMapLabels, 60);
  }

  function initMap() {
    if (!mapEl || !mapDataEl || !window.L || !window.L.markerClusterGroup) return;
    let pts = [];
    try { pts = JSON.parse(mapDataEl.textContent || "[]"); } catch (e) { return; }
    if (!pts.length) return;

    map = L.map(mapEl, { scrollWheelZoom: false, maxZoom: 19 });
    baseRaster = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      detectRetina: true,
      attribution: OSM_ATTR,
      className: "jeda-tiles",
    }).addTo(map);

    for (const city of ["banjarbaru", "banjarmasin"]) {
      const g = L.markerClusterGroup({
        showCoverageOnHover: false,
        maxClusterRadius: (zoom) => (zoom >= 13 ? 44 : 60),
        animate: false,
        iconCreateFunction: clusterIcon,
      });
      g.on("clusterclick", (e) => e.layer.zoomToBounds({ padding: [24, 24] }));
      cityGroups[city] = g;
    }

    // Short map labels: drop the trailing city, unless two studios share the base name
    // (then add BJB/BJM so they stay distinguishable). Full name stays in title/alt.
    const baseOf = (name) => name.replace(/\s+(Banjarbaru|Banjarmasin)$/i, "");
    const baseCount = {};
    for (const p of pts) {
      const b = baseOf(p.name);
      baseCount[b] = (baseCount[b] || 0) + 1;
    }
    const mapLabel = (p) => {
      const b = baseOf(p.name);
      return baseCount[b] > 1 ? b + (p.city === "banjarbaru" ? " BJB" : " BJM") : b;
    };

    for (const p of pts) {
      const m = L.marker([p.lat, p.lng], { icon: mapPinIcon(p.city), title: p.name, alt: p.name });
      m.jedaCity = p.city;
      m.jedaCats = p.cats || "";
      // Permanent name label above the pin so the map is readable without tapping.
      m.bindTooltip(mapLabel(p), {
        permanent: true,
        direction: "top",
        offset: [0, -34],
        className: "jeda-mapname",
        opacity: 1,
      });
      m.on("click", () => openStudio(p.id));
      mapMarkers.push(m);
      if (cityGroups[p.city]) cityGroups[p.city].addLayer(m);
    }
    map.on("zoomend moveend", scheduleMapLabels);
    map.on("zoomend", () => setTimeout(scheduleMapLabels, 300));
    for (const c of Object.keys(cityGroups)) {
      cityGroups[c].on("animationend spiderfied unspiderfied", scheduleMapLabels);
    }
    setTimeout(() => map.invalidateSize(), 250);
    useVectorBase();
  }

  initMap();

  if (today >= 0) {
    document
      .querySelectorAll(`.sday[data-day="${today}"], .tt__day[data-day="${today}"], .daytab[data-day="${today}"]`)
      .forEach((el) => el.classList.add("is-today"));
  }

  setCity(params.get("kota") || "all", false);
  setCat(params.get("jenis") || "all", false);
  setStudio(params.get("studio") || "all", false);
  setView(params.get("tampilan") || "list", false);
  if (dayBtns.length) {
    setDay(params.get("hari") !== null ? params.get("hari") : today >= 0 ? today : 0, false);
    const active = dayBtns.find((b) => b.getAttribute("aria-pressed") === "true");
    if (active && dayTabs) {
      const r = active.getBoundingClientRect();
      const tr = dayTabs.getBoundingClientRect();
      dayTabs.scrollLeft += Math.round(r.left - tr.left) - 8;
    }
  }
  showAjakTarget();
})();
