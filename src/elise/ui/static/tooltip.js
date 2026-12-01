// LoL-style hover card for item and rune icons that carry data-short / data-desc.
// The icon's title (its name) is moved into the card so the browser's own tooltip
// doesn't show on top of it.
(() => {
  const card = document.createElement("div");
  card.className = "tip-card";
  card.setAttribute("role", "tooltip");
  card.hidden = true;
  document.body.appendChild(card);

  const line = (cls, text) => {
    const el = document.createElement("div");
    el.className = cls;
    el.textContent = text;
    return el;
  };

  function show(icon) {
    if (icon.title) {
      icon.dataset.name = icon.title;
      icon.removeAttribute("title");
    }
    const { name, cost, short, desc } = icon.dataset;
    const head = line("tip-head", "");
    head.appendChild(line("tip-name", name || icon.alt));
    if (cost) head.appendChild(line("tip-cost", cost));
    card.replaceChildren(head);
    if (short) card.appendChild(line("tip-short", short));
    if (desc) card.appendChild(line("tip-desc", desc));
    card.hidden = false;
    const r = icon.getBoundingClientRect();
    const w = card.offsetWidth, h = card.offsetHeight, pad = 8;
    let left = Math.min(Math.max(pad, r.left + r.width / 2 - w / 2), innerWidth - w - pad);
    let top = r.top - h - pad;
    if (top < pad) top = r.bottom + pad;
    card.style.left = `${left + scrollX}px`;
    card.style.top = `${top + scrollY}px`;
  }

  document.addEventListener("pointerover", (e) => {
    const icon = e.target.closest("[data-tip]");
    if (icon) show(icon);
  });
  document.addEventListener("pointerout", (e) => {
    if (e.target.closest("[data-tip]")) card.hidden = true;
  });
  addEventListener("scroll", () => { card.hidden = true; }, true);
})();
