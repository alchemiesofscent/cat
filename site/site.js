// Header filter on every page, global search on the index, sortable tables, order switches.
(() => {
  const root = document.currentScript.dataset.root || "";
  const fold = s => (s || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const box = document.getElementById("filter");
  const hits = document.getElementById("hits");

  // ---- filter this page
  const items = () => [
    ...document.querySelectorAll("section.work, #mslist details, table.authors tbody tr, ol.toc li"),
  ];
  const cache = new Map();
  const text = el => cache.get(el) ?? (cache.set(el, fold(el.textContent)), cache.get(el));
  function filterPage(q) {
    const terms = fold(q).split(/\s+/).filter(Boolean);
    for (const el of items()) {
      const show = terms.every(t => text(el).includes(t));
      el.hidden = !show;
      if (show && terms.length && el.tagName === "DETAILS") el.open = true;
    }
    for (const sec of document.querySelectorAll("section.city"))
      sec.hidden = terms.length > 0 && !sec.querySelector("details:not([hidden])");
  }

  // ---- global search (index page)
  let data = null;
  async function globalSearch(q) {
    if (!hits) return;
    const terms = fold(q).split(/\s+/).filter(Boolean);
    hits.innerHTML = "";
    if (!terms.length) return;
    data = data || (await (await fetch(root + "search.json")).json()).map(d => ({ ...d, k: fold([d.t, d.g, d.b, d.a].join(" ")) }));
    data.filter(d => terms.every(t => d.k.includes(t))).slice(0, 40).forEach(d => {
      const li = document.createElement("li");
      li.innerHTML = '<a></a> <span class="a"></span>';
      li.firstChild.href = root + d.u;
      li.firstChild.textContent = d.t + (d.b ? ` (${d.b})` : "");
      li.lastChild.textContent = `${d.a}${d.n ? " · " + d.n + " mss" : ""}`;
      hits.appendChild(li);
    });
  }

  if (box) {
    const q0 = new URLSearchParams(location.search).get("q");
    if (q0 && hits) box.value = q0;
    const run = () => { filterPage(box.value); globalSearch(box.value); };
    box.addEventListener("input", run);
    box.form.addEventListener("submit", e => { if (hits) { e.preventDefault(); run(); } });
    if (box.value) run();
  }

  const lookup = document.getElementById("lookup");
  if (lookup) {
    const matches = document.getElementById("matches");
    const edition = lookup.elements.edition;
    const volume = lookup.elements.volume;
    const number = lookup.elements.page;
    const standalone = location.pathname.endsWith("/finder.html");
    let index, request = 0;
    function setVolumes() {
      const lit = edition.value === "littre";
      const copies = lookup.parentElement.querySelector("details");
      if (copies) copies.hidden = lit;
      Array.from(volume.options).forEach((opt, i) => {
        opt.disabled = opt.hidden = lit && i >= 9;
      });
      if (volume.selectedOptions[0]?.disabled) volume.selectedIndex = 0;
    }
    function addLink(parent, url, text, external = false) {
      const a = document.createElement("a");
      a.href = url;
      a.textContent = text;
      if (external) { a.target = "_blank"; a.rel = "noopener"; }
      parent.append(a);
    }
    function note(text) {
      const p = document.createElement("p");
      p.textContent = text;
      matches.append(p);
    }
    async function findPage() {
      const token = ++request;
      const lit = edition.value === "littre";
      const author = lit ? "hippocrates" : "galenus";
      const opt = volume.selectedOptions[0], v = opt.value, n = number.valueAsNumber;
      const q = new URLSearchParams(new FormData(lookup));
      const href = root + "finder.html?" + q;
      if (standalone) history.replaceState(null, "", href);
      matches.textContent = "Looking up page…";
      try {
        index ??= await (await fetch(root + "passages.json")).json();
      } catch {
        if (token === request) matches.textContent = "Could not load the index. Please retry.";
        return;
      }
      if (token !== request) return;
      matches.replaceChildren();
      addLink(matches, href, (lit ? "Littré " : "Kühn ") + v + " " + n + " · permanent link");
      if (!lit) {
        const run = JSON.parse(opt.dataset.runs).find(([a,b]) => a <= n && n <= b);
        if (run) addLink(matches, opt.dataset.url + "&seq=" + (run[2] + n - run[0]), "Open scan in HathiTrust", true);
      }
      const page = lit && n % 2 ? n - 1 : n;
      const covers = ([vol, a, b]) => v === vol && a <= page && page <= b;
      let found = false;
      for (const [id, work] of Object.entries(index.works)) {
        if (!id.startsWith(author + "-") || !work.pages.some(r => covers(r) || (r[0] === v && r[1] <= n && n <= r[2]))) continue;
        if (!found && n !== page) note("Facing Greek page " + page + " shown as a guide for p. " + n + ". French divisions may differ.");
        found = true;
        const result = document.createElement("section");
        const heading = document.createElement("strong");
        const base = root + "authors/" + author + ".html#" + id;
        addLink(heading, base, work.title);
        result.append(heading);
        const parts = work.parts.filter(covers);
        const groups = new Map();
        for (const [,, ,source,book,ch,aph,sec] of parts) {
          const key = [source,book,ch,aph].join("/");
          if (!groups.has(key)) groups.set(key, []);
          if (sec) groups.get(key).push(sec);
        }
        for (const [key, sections] of groups) {
          const [source,book,ch,aph] = key.split("/");
          if (book && !ch && !aph && !sections.length && parts.some(r => r[3] === source && r[4] === book && (r[5] || r[6] || r[7]))) continue;
          const labels = [];
          if (id === "hippocrates-004" && source === "tlg005") labels.push("Appendix");
          if (id === "hippocrates-024") labels.push(source === "tlg019" ? "De natura hominis" : "De salubri victus ratione");
          if (id === "galenus-078") labels.push("Epidemics " + ({tlg089:"I",tlg090:"III",tlg091:"VI"})[source]);
          if (book) labels.push("Book " + book);
          if (ch) labels.push(/^\d/.test(ch) ? (id === "hippocrates-064" ? "Letter " : lit && source === "tlg055" ? "First1KGreek division " : "Chapter ") + ch : ch.replace(/^case/, "Case "));
          if (aph) labels.push("Aphorism " + aph);
          if (sections.length) labels.push((sections.length > 1 ? "Sections " : "Section ") + sections.join(", "));
          const label = labels.join(" · ");
          if (!lit && ch) addLink(result, base + "-" + source + (book ? "-b" + book : "") + "-c" + ch, label);
          else {
            const line = document.createElement("div");
            line.textContent = label;
            result.append(line);
          }
        }
        if (!parts.length) result.append("No numbered division verified for this page.");
        matches.append(result);
      }
      if (!found) note("No catalogue work indexed for this page. Check the edition, volume and page.");
    }
    lookup.hidden = false;
    lookup.addEventListener("input", () => { ++request; matches.replaceChildren(); setVolumes(); });
    lookup.addEventListener("submit", e => { e.preventDefault(); findPage(); });
    if (standalone) {
      const q = new URLSearchParams(location.search);
      if (q.get("edition") === "littre") edition.value = "littre";
      const input = q.get("volume")?.toUpperCase();
      const v = Array.from(volume.options).find(o => o.dataset.number === input)?.value || input;
      if (v) volume.value = v;
      number.value = q.get("page") || "";
      setVolumes();
      if (v && volume.value === v && number.value && lookup.checkValidity()) findPage();
      else if (v && volume.value !== v) { volume.selectedIndex = 0; note("Choose a volume for this edition."); }
    } else setVolumes();

    function revealChapter() {
      const row = document.getElementById(location.hash.slice(1));
      if (!row?.dataset.range) return;
      if (row.closest(".work").hidden) {
        box.value = "";
        filterPage("");
      }
      for (let el = row.parentElement; el; el = el.parentElement)
        if (el.tagName === "DETAILS") el.open = true;
      row.scrollIntoView({block: "center"});
    }
    window.addEventListener("hashchange", revealChapter);
    revealChapter();
  }
  // ---- sortable tables: click a header
  for (const table of document.querySelectorAll("table.sortable")) {
    table.querySelectorAll("th").forEach((th, i) => {
      th.addEventListener("click", () => {
        const tb = table.tBodies[0];
        const dir = th.dataset.dir === "asc" ? -1 : 1;
        table.querySelectorAll("th").forEach(h => delete h.dataset.dir);
        th.dataset.dir = dir === 1 ? "asc" : "desc";
        const val = tr => { const c = tr.children[i]; return c ? (c.dataset.v ?? c.textContent.trim()) : ""; };
        [...tb.rows].sort((a, b) => dir * val(a).localeCompare(val(b), undefined, { numeric: true }))
          .forEach(r => tb.appendChild(r));
      });
    });
  }

  // ---- order switches
  for (const sw of document.querySelectorAll(".sortsw")) {
    const target = document.getElementById(sw.dataset.target);
    if (!target) continue;
    const toc = document.querySelector("ol.toc");
    const kids = [...target.children];
    kids.forEach((k, i) => (k.dataset.i = i));
    const num = (el, key, dflt) => (el.dataset[key] !== undefined && el.dataset[key] !== "" ? +el.dataset[key] : dflt);
    sw.addEventListener("click", e => {
      const b = e.target.closest("button");
      if (!b) return;
      sw.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
      const mode = b.dataset.mode;
      if (sw.dataset.target === "works") {
        const key = {
          cat: el => [num(el, "i", 0)],
          chron: el => [num(el, "year", 1e6), num(el, "order", 1e6), num(el, "i", 0)],
          ed: el => [num(el, "ed", 1e9), num(el, "i", 0)],
        }[mode];
        const cmp = (a, b) => { const x = key(a), y = key(b); for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] - y[i]; return 0; };
        const sorted = [...target.children].sort(cmp);
        sorted.forEach(el => target.appendChild(el));
        if (toc) {
          sorted.forEach(el => { const li = toc.querySelector(`li[data-for="${el.id}"]`); if (li) toc.appendChild(li); });
          toc.classList.toggle("mode-ed", mode === "ed");
          toc.classList.toggle("mode-chron", mode === "chron");
        }
      } else {
        // manuscripts page: by city (original grouping) or one list by date
        if (mode === "date") {
          const all = [...target.querySelectorAll("details")];
          all.forEach(d => (d.dataset.home = d.dataset.home || [...document.querySelectorAll("section.city")].indexOf(d.closest("section.city"))));
          let flat = document.getElementById("flat");
          if (!flat) { flat = document.createElement("div"); flat.id = "flat"; target.prepend(flat); }
          all.sort((a, b) => (+a.dataset.c - +b.dataset.c) || a.textContent.localeCompare(b.textContent, undefined, { numeric: true }))
            .forEach(d => {
              if (!d.querySelector(".cityname")) {
                const s = document.createElement("span");
                s.className = "cityname n";
                s.textContent = d.closest("section.city")?.querySelector("h2")?.textContent || "";
                d.querySelector("summary").prepend(s);
              }
              flat.appendChild(d);
            });
          document.querySelectorAll("section.city").forEach(s => (s.hidden = true));
          document.querySelector(".cities").hidden = true;
        } else {
          const secs = [...document.querySelectorAll("section.city")];
          [...target.querySelectorAll("details")].sort((a, b) => +a.dataset.i - +b.dataset.i);
          document.querySelectorAll("#flat details").forEach(d => secs[+d.dataset.home].appendChild(d));
          secs.forEach(s => {
            [...s.querySelectorAll("details")].sort((a, b) => +a.dataset.order - +b.dataset.order).forEach(d => s.appendChild(d));
            s.hidden = false;
          });
          document.querySelectorAll(".cityname").forEach(x => x.remove());
          document.querySelector(".cities").hidden = false;
        }
      }
    });
  }
  // remember original order of manuscripts within each city
  document.querySelectorAll("section.city").forEach(s => s.querySelectorAll("details").forEach((d, i) => (d.dataset.order = i)));
})();
