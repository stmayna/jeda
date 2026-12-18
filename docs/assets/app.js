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
  const mapPane = document.getElementById("sched-map");
  const mapBlocks = Array.from(document.querySelectorAll(".mapblock"));
  const legendEl = document.querySelector(".sched__legend");
  const dayTabs = document.querySelector(".daytabs");
  const cityNames = { banjarbaru: "Banjarbaru", banjarmasin: "Banjarmasin" };
  const params = new URLSearchParams(window.location.search);

  // "Hari ini" = today's weekday in WITA (UTC+8); 0 = Senin … 6 = Minggu
  const wd = new Date().toLocaleDateString("en-GB", { timeZone: "Asia/Makassar", weekday: "short" });
  const today = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].indexOf(wd);

  let activeDay = null;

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
    let shown = 0;
    for (const card of cards) {
      const visible = city === "all" || card.dataset.city === city;
      card.hidden = !visible;
      if (visible) shown += 1;
    }
    for (const item of schedItems) {
      item.hidden = !(city === "all" || item.dataset.city === city);
    }
    for (const block of mapBlocks) {
      block.hidden = !(city === "all" || block.dataset.city === city);
    }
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
    if (mapPane) mapPane.hidden = view !== "peta";
    if (dayTabs) dayTabs.hidden = view !== "list";
    if (legendEl) legendEl.hidden = view === "peta";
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
