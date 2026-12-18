(() => {
  "use strict";

  const cards = Array.from(document.querySelectorAll(".studio"));
  const schedItems = Array.from(document.querySelectorAll(".sclass, .ttblk"));
  const buttons = Array.from(document.querySelectorAll(".filter"));
  const viewBtns = Array.from(document.querySelectorAll(".viewbtn"));
  const dayBtns = Array.from(document.querySelectorAll(".daytab"));
  const sdays = Array.from(document.querySelectorAll(".sday"));
  const countEl = document.getElementById("count");
  const listPane = document.getElementById("sched-list");
  const calPane = document.getElementById("sched-cal");
  const mapEl = document.getElementById("map");
  const mapDataEl = document.getElementById("mapdata");
  const dayTabs = document.querySelector(".daytabs");
  const cityNames = { banjarbaru: "Banjarbaru", banjarmasin: "Banjarmasin" };
  const params = new URLSearchParams(window.location.search);

  // "Hari ini" = today's weekday in WITA (UTC+8); 0 = Senin … 6 = Minggu
  const wd = new Date().toLocaleDateString("en-GB", { timeZone: "Asia/Makassar", weekday: "short" });
  const today = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].indexOf(wd);

  let activeDay = null;
  let currentCity = "all";
  let map = null;
  let mapCluster = null;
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

  function applyCity(city) {
    currentCity = city;
    let shown = 0;
    for (const card of cards) {
      const visible = city === "all" || card.dataset.city === city;
      card.hidden = !visible;
      if (visible) shown += 1;
    }
    for (const item of schedItems) {
      item.hidden = !(city === "all" || item.dataset.city === city);
    }
    showMapCity(city);
    updateDayCounts();
    renderDay();
    for (const btn of buttons) {
      btn.setAttribute("aria-pressed", String(btn.dataset.filter === city));
    }
    if (countEl) {
      countEl.textContent = city === "all"
        ? `${shown} studio di dua kota`
        : `${shown} studio di ${cityNames[city] || city}`;
    }
  }

  function setCity(city, remember) {
    if (!buttons.some((btn) => btn.dataset.filter === city)) city = "all";
    applyCity(city);
    if (remember) {
      const url = new URL(window.location.href);
      if (city === "all") url.searchParams.delete("kota");
      else url.searchParams.set("kota", city);
      history.replaceState(null, "", url);
    }
  }

  for (const btn of buttons) {
    btn.addEventListener("click", () => setCity(btn.dataset.filter, true));
  }

  function setView(view, remember) {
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
    return L.divIcon({
      className: "jeda-cluster-wrap",
      html: '<div class="jeda-cluster" data-city="' + city + '"><span>' + c.getChildCount() + "</span></div>",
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

  function showMapCity(city) {
    if (!map || !mapCluster) return;
    mapCluster.clearLayers();
    const vis = mapMarkers.filter((m) => city === "all" || m.jedaCity === city);
    mapCluster.addLayers(vis);
    if (vis.length === 1) map.setView(vis[0].getLatLng(), 15);
    else if (vis.length) map.fitBounds(L.featureGroup(vis).getBounds().pad(0.12), { maxZoom: 15 });
  }

  function initMap() {
    if (!mapEl || !mapDataEl || !window.L || !window.L.markerClusterGroup) return;
    let pts = [];
    try { pts = JSON.parse(mapDataEl.textContent || "[]"); } catch (e) { return; }
    if (!pts.length) return;

    map = L.map(mapEl, { scrollWheelZoom: false });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
      className: "jeda-tiles",
    }).addTo(map);

    mapCluster = L.markerClusterGroup({
      showCoverageOnHover: false,
      maxClusterRadius: 60,
      iconCreateFunction: clusterIcon,
    });
    mapCluster.on("clusterclick", (e) => e.layer.zoomToBounds({ padding: [24, 24] }));

    for (const p of pts) {
      const m = L.marker([p.lat, p.lng], { icon: mapPinIcon(p.city), title: p.name, alt: p.name });
      m.jedaCity = p.city;
      m.on("click", () => openStudio(p.id));
      mapMarkers.push(m);
    }
    map.addLayer(mapCluster);
    showMapCity(currentCity);
    setTimeout(() => map.invalidateSize(), 250);
  }

  initMap();

  if (today >= 0) {
    document
      .querySelectorAll(`.sday[data-day="${today}"], .tt__day[data-day="${today}"], .daytab[data-day="${today}"]`)
      .forEach((el) => el.classList.add("is-today"));
  }

  setCity(params.get("kota") || "all", false);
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
})();
