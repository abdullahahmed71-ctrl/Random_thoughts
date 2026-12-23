/* Public reader. All imported post text is rendered as text, never HTML. */
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const data = window.POST_LIBRARY;
  if (!data || !Array.isArray(data.posts)) {
    $("loading").textContent = "The collection could not be loaded. Please reload the page.";
    return;
  }
  const fmt = value => new Intl.NumberFormat("en").format(value);
  const normalize = value => String(value).normalize("NFC").toLocaleLowerCase();
  const themeById = new Map(data.themes.map(t => [t.id, t]));
  const state = {theme: "", page: 0, size: 20, results: []};
  const posts = data.posts.map(p => ({...p, search: normalize([p.id, p.text, p.caption, ...p.links].join("\n"))}));
  const postById = new Map(posts.map(p => [p.id, p]));

  function node(tag, cls, text) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function option(value, label) {
    const el = node("option", "", label);
    el.value = value;
    return el;
  }
  const shortName = id => (themeById.has(id) ? themeById.get(id).name : id).split(" · ")[0];
  $("total").textContent = fmt(posts.length);
  const years = [...new Set(posts.map(p => p.date.slice(0, 4)).filter(Boolean))].sort().reverse();
  years.forEach(y => $("year").append(option(y, y)));
  [...new Set(posts.map(p => p.language))].sort().forEach(l => $("language").append(option(l, l)));
  $("date-range").textContent = years.length ? `${years[years.length - 1]}–${years[0]}` : "";

  function chooseTheme(id) {
    state.theme = id;
    state.page = 0;
    filter();
  }
  function renderThemes(base) {
    const counts = new Map();
    base.forEach(p => p.themes.forEach(t => counts.set(t, (counts.get(t) || 0) + 1)));
    const fragment = document.createDocumentFragment();
    for (const t of [{id: "", name: "All posts"}, ...data.themes, {id: "unassigned", name: "Other thoughts"}]) {
      const button = node("button", "theme-button" + (state.theme === t.id ? " active" : ""));
      button.type = "button";
      button.setAttribute("aria-pressed", String(state.theme === t.id));
      const [en, bn] = t.name.split(" · ");
      const label = node("span", "", en);
      if (bn) { const text = node("span", "bengali", bn); text.lang = "bn"; label.append(text); }
      const count = t.id === "" ? base.length : t.id === "unassigned" ? base.filter(p => !p.themes.length).length : counts.get(t.id) || 0;
      button.append(label, node("span", "theme-count", fmt(count)));
      button.addEventListener("click", () => chooseTheme(t.id));
      fragment.append(button);
    }
    $("themes").replaceChildren(fragment);
  }
  function filter() {
    const terms = normalize($("search").value.trim()).split(/\s+/u).filter(Boolean);
    const year = $("year").value, language = $("language").value;
    const base = posts.filter(p => (!year || p.date.startsWith(year)) && (!language || p.language === language) &&
      (!$("hide-repeats").checked || !p.duplicateOf) && terms.every(term => p.search.includes(term)));
    renderThemes(base);
    state.results = base.filter(p => !state.theme || (state.theme === "unassigned" ? !p.themes.length : p.themes.includes(state.theme)));
    const order = $("sort").value;
    state.results.sort((a, b) => order === "longest" ? (b.text.length + b.caption.length) - (a.text.length + a.caption.length) :
      order === "oldest" ? a.date.localeCompare(b.date) : b.date.localeCompare(a.date));
    state.page = Math.min(state.page, Math.max(0, Math.ceil(state.results.length / state.size) - 1));
    $("section-title").textContent = state.theme ? state.theme === "unassigned" ? "Other thoughts" : shortName(state.theme) : "All posts";
    $("section-description").textContent = themeById.has(state.theme) ? themeById.get(state.theme).description : "";
    $("result-count").textContent = `${fmt(state.results.length)} ${state.results.length === 1 ? "post" : "posts"}`;
    render();
  }
  function textBlock(value, lang, cls = "") {
    const el = node("p", "post-text " + cls);
    if (lang === "Bengali") el.lang = "bn";
    if (lang === "English") el.lang = "en";
    let expanded = value.length <= 900;
    const update = () => { el.textContent = expanded ? value : value.slice(0, 900) + "…"; };
    update();
    const block = node("div");
    block.append(el);
    if (value.length > 900) {
      const button = node("button", "expand-button", "Read full post");
      button.type = "button";
      button.setAttribute("aria-expanded", "false");
      button.addEventListener("click", () => {
        expanded = !expanded;
        update();
        button.textContent = expanded ? "Show less" : "Read full post";
        button.setAttribute("aria-expanded", String(expanded));
      });
      block.append(button);
    }
    return block;
  }
  function card(p) {
    const article = node("article", "post");
    article.id = p.id;
    const meta = node("div", "post-meta"), time = node("time", "", p.dateLabel || p.date);
    if (p.date) time.dateTime = p.date;
    meta.append(time);
    if (p.language !== "No language detected") meta.append(node("span", "", p.language));
    article.append(meta);
    if (p.text) article.append(textBlock(p.text, p.language));
    if (p.caption) {
      article.append(node("p", "caption-label", "Caption · original media not included"), textBlock(p.caption, p.language, "caption"));
    }
    if (p.themes.length) {
      const tags = node("div", "tags");
      p.themes.forEach(id => {
        const button = node("button", "tag", shortName(id));
        button.type = "button";
        button.addEventListener("click", () => { chooseTheme(id); $("section-title").scrollIntoView({block: "start"}); });
        tags.append(button);
      });
      article.append(tags);
    }
    const links = node("div", "external-links");
    for (const raw of p.links) {
      let url; try { url = new URL(raw); } catch { continue; }
      if (!["http:", "https:"].includes(url.protocol)) continue;
      const link = node("a", "", url.hostname.replace(/^www\./, ""));
      link.href = url.href; link.target = "_blank"; link.rel = "noopener noreferrer"; link.title = url.href;
      links.append(link);
    }
    if (links.childElementCount) article.append(links);
    const bottom = node("div", "post-bottom"), permanent = node("a", "", "Link to this post");
    permanent.href = "#" + encodeURIComponent(p.id);
    bottom.append(permanent);
    if (p.duplicateOf) bottom.append(node("span", "", "Matching repeat"));
    article.append(bottom);
    return article;
  }
  function render() {
    const start = state.page * state.size, current = state.results.slice(start, start + state.size);
    const fragment = document.createDocumentFragment();
    current.forEach(p => fragment.append(card(p)));
    if (!current.length) fragment.append(node("div", "empty", "No posts match these filters. Try another word, theme or year."));
    $("results").replaceChildren(fragment);
    $("page-count").textContent = current.length ? `${fmt(start + 1)}–${fmt(start + current.length)} of ${fmt(state.results.length)}` : "0 results";
    $("previous").disabled = state.page === 0;
    $("next").disabled = start + state.size >= state.results.length;
  }
  function reset() {
    for (const id of ["search", "year", "language"]) $(id).value = "";
    $("sort").value = "newest"; $("hide-repeats").checked = true;
    state.theme = ""; state.page = 0;
  }
  function selectHash() {
    let id; try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    if (!postById.has(id)) return;
    reset(); $("hide-repeats").checked = false; $("search").value = id;
    filter();
    $("section-title").scrollIntoView({block: "start"});
  }
  let timer;
  $("search").addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => { state.page = 0; filter(); }, 180); });
  for (const id of ["year", "language", "sort", "hide-repeats"]) $(id).addEventListener("change", () => { state.page = 0; filter(); });
  $("reset").addEventListener("click", () => { clearTimeout(timer); reset(); history.replaceState(null, "", location.pathname + location.search); filter(); });
  for (const [id, step] of [["previous", -1], ["next", 1]]) $(id).addEventListener("click", () => { state.page += step; render(); $("section-title").scrollIntoView({block: "start"}); });
  window.addEventListener("hashchange", selectHash);
  filter(); $("loading").hidden = true; $("app").hidden = false; selectHash();
})();
