// Champion picker: a custom dropdown for every input[data-combobox].
// Matches English names, Korean names, Data Dragon IDs and Korean initials (ㅁㅅㅌ → 마스터 이),
// hides champions already picked in another box, and shows each champion's icon.
(() => {
  const champs = JSON.parse(document.getElementById("champion-data").textContent);
  const norm = (s) => s.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
  const CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ";
  const initials = (s) => [...s].map((ch) => {
    const code = ch.charCodeAt(0) - 0xac00;
    return code >= 0 && code < 11172 ? CHO[Math.floor(code / 588)] : "";
  }).join("");
  for (const c of champs) {
    c.keys = [norm(c.en), norm(c.ko), norm(c.id)].filter(Boolean);
    c.cho = initials(c.ko);
  }
  const iconUrl = (c) => `/icons/champion/${encodeURIComponent(c.id)}.png`;
  const inputs = [...document.querySelectorAll("input[data-combobox]")];

  const find = (value) => {
    const q = norm(value);
    return q ? champs.find((c) => c.keys.includes(q)) : undefined;
  };

  const matches = (query, taken) => {
    const q = norm(query);
    const jamoOnly = q && [...q].every((ch) => CHO.includes(ch));
    const scored = [];
    for (const c of champs) {
      if (taken.has(c.id)) continue;
      let score = q ? Infinity : 0;
      for (const k of c.keys) {
        const i = k.indexOf(q);
        if (i === 0) score = Math.min(score, 0);
        else if (i > 0) score = Math.min(score, 1);
      }
      if (jamoOnly && c.cho.startsWith(q)) score = Math.min(score, 0);
      else if (jamoOnly && c.cho.includes(q)) score = Math.min(score, 1);
      if (score !== Infinity) scored.push([score, c]);
    }
    scored.sort((a, b) => a[0] - b[0]);
    return scored.map(([, c]) => c);
  };

  const showPicked = (input) => {
    const c = find(input.value);
    input.classList.toggle("picked", !!c);
    input.style.setProperty("--champ-icon", c ? `url(${iconUrl(c)})` : "none");
  };

  inputs.forEach((input, n) => {
    const wrap = document.createElement("div");
    wrap.className = "combo";
    input.replaceWith(wrap);
    wrap.append(input);
    const list = document.createElement("ul");
    list.className = "listbox";
    list.id = `champ-list-${n}`;
    list.setAttribute("role", "listbox");
    list.hidden = true;
    wrap.append(list);
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-autocomplete", "list");
    input.setAttribute("aria-controls", list.id);
    input.setAttribute("aria-expanded", "false");

    let shown = [];
    let active = -1;

    const setActive = (i) => {
      const items = list.children;
      if (items[active]) items[active].setAttribute("aria-selected", "false");
      active = i;
      if (items[active]) {
        items[active].setAttribute("aria-selected", "true");
        items[active].scrollIntoView({ block: "nearest" });
        input.setAttribute("aria-activedescendant", items[active].id);
      } else {
        input.removeAttribute("aria-activedescendant");
      }
    };

    const close = () => {
      list.hidden = true;
      input.setAttribute("aria-expanded", "false");
      setActive(-1);
    };

    const open = () => {
      const taken = new Set(inputs.filter((o) => o !== input).map((o) => find(o.value)?.id));
      shown = matches(input.value, taken);
      list.replaceChildren(...shown.map((c, i) => {
        const li = document.createElement("li");
        li.id = `${list.id}-${i}`;
        li.setAttribute("role", "option");
        li.setAttribute("aria-selected", "false");
        const img = document.createElement("img");
        img.src = iconUrl(c);
        img.alt = "";
        img.loading = "lazy";
        img.addEventListener("error", () => img.classList.add("missing"));
        const en = document.createElement("span");
        en.textContent = c.en;
        li.append(img, en);
        if (c.ko) {
          const ko = document.createElement("span");
          ko.className = "ko";
          ko.textContent = c.ko;
          li.append(ko);
        }
        li.addEventListener("mousedown", (e) => {
          e.preventDefault(); // keep focus in the input
          choose(c);
        });
        return li;
      }));
      if (!shown.length) {
        const li = document.createElement("li");
        li.className = "empty";
        li.textContent = "No champion matches";
        list.append(li);
      }
      list.hidden = false;
      input.setAttribute("aria-expanded", "true");
      active = -1;
      if (input.value.trim() && shown.length) setActive(0);
    };

    const choose = (c) => {
      input.value = c.en;
      showPicked(input);
      close();
      const next = inputs[inputs.indexOf(input) + 1];
      if (next && !next.value) next.focus();
    };

    input.addEventListener("focus", open);
    input.addEventListener("input", () => { showPicked(input); open(); });
    input.addEventListener("blur", () => {
      close();
      const c = find(input.value);
      if (c) { input.value = c.en; showPicked(input); }
    });
    input.addEventListener("keydown", (e) => {
      if (e.isComposing) return; // Korean IME still composing a syllable
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (list.hidden) open();
        if (!shown.length) return;
        const step = e.key === "ArrowDown" ? 1 : -1;
        setActive((active + step + shown.length) % shown.length);
      } else if (e.key === "Enter" && !list.hidden && shown[active]) {
        e.preventDefault();
        choose(shown[active]);
      } else if (e.key === "Tab" && !list.hidden && shown[active] && input.value.trim()) {
        input.value = shown[active].en;
        showPicked(input);
      } else if (e.key === "Escape" && !list.hidden) {
        e.preventDefault();
        close();
      }
    });
    showPicked(input);
  });
})();
