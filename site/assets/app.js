(() => {
  "use strict";

  const cards = Array.from(document.querySelectorAll(".studio"));
  const buttons = Array.from(document.querySelectorAll(".filter"));
  const countEl = document.getElementById("count");
  const cityNames = { banjarbaru: "Banjarbaru", banjarmasin: "Banjarmasin" };

  function apply(city) {
    let shown = 0;
    for (const card of cards) {
      const visible = city === "all" || card.dataset.city === city;
      card.hidden = !visible;
      if (visible) shown += 1;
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
    apply(city);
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

  const initial = new URLSearchParams(window.location.search).get("kota") || "all";
  setCity(initial, false);
})();
