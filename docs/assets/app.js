(() => {
  "use strict";

  const cards = Array.from(document.querySelectorAll(".studio"));
  const schedItems = Array.from(document.querySelectorAll(".sclass, .ttblk"));
  const buttons = Array.from(document.querySelectorAll(".filter"));
  const viewBtns = Array.from(document.querySelectorAll(".viewbtn"));
  const countEl = document.getElementById("count");
  const listPane = document.getElementById("sched-list");
  const calPane = document.getElementById("sched-cal");
  const cityNames = { banjarbaru: "Banjarbaru", banjarmasin: "Banjarmasin" };
  const params = new URLSearchParams(window.location.search);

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
    for (const day of document.querySelectorAll(".sday")) {
      let n = 0;
      for (const item of day.querySelectorAll(".sclass")) if (!item.hidden) n += 1;
      day.hidden = n === 0;
      const c = day.querySelector(".sday__count");
      if (c) c.textContent = n + " kelas";
    }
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

  // "Hari ini" = today's weekday in WITA (UTC+8); 0 = Senin … 6 = Minggu
  const wd = new Date().toLocaleDateString("en-GB", { timeZone: "Asia/Makassar", weekday: "short" });
  const today = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].indexOf(wd);
  if (today >= 0) {
    document
      .querySelectorAll(`.sday[data-day="${today}"], .tt__day[data-day="${today}"]`)
      .forEach((el) => el.classList.add("is-today"));
  }

  // List view: start the week at today (Senin..Minggu order rotates), so today's classes are first.
  if (listPane && today > 0) {
    for (const day of Array.from(listPane.children)) {
      if (Number(day.dataset.day) < today) listPane.appendChild(day);
    }
  }

  setCity(params.get("kota") || "all", false);
  setView(params.get("tampilan") || "list", false);
})();
