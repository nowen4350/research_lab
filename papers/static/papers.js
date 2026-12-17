"use strict";
const $ = (id) => document.getElementById(id);
const number = (n) => n.toLocaleString("en-US");
const sourceName = (s) => (s === "pubmed" ? "PubMed" : "arXiv");
const pageSize = 20;
const examples = [
  ["Rare disease graphs", '"rare disease*" "knowledge graph*"'],
  ["Bile duct cancer", "cholangiocarcinoma"],
  ["Recurrence & ctDNA", '"biliary tract" ctDNA'],
  ["Value of information", '"value of information"'],
];
let coverage, state, displayed, result, selected;
let version = 0,
  readerVersion = 0,
  dialogVersion = 0,
  toastTimer;
const chosen = new Map();
const key = "research-lab.compare.v1";
function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}
function icon(symbol) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.classList.add("icon");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(svg.namespaceURI, "use");
  use.setAttribute("href", "#i-" + symbol);
  svg.append(use);
  return svg;
}
function button(text, cls, handler, symbol) {
  const item = el("button", cls, text);
  if (symbol) item.append(icon(symbol));
  item.type = "button";
  item.onclick = handler;
  return item;
}
function link(label, url) {
  const a = el("a", "pill-link", label);
  a.href = url;
  a.target = "_blank";
  a.rel = "noreferrer noopener";
  a.append(icon("out"));
  return a;
}
function notify(text) {
  $("toast").textContent = text;
  $("toast").hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    $("toast").hidden = true;
  }, 3300);
}
function status(target, title, description = "", busy = false) {
  const message = el("div", "empty" + (busy ? " busy" : ""));
  message.setAttribute("role", "status");
  message.append(el("h3", null, title));
  if (description) message.append(el("p", null, description));
  target.replaceChildren(message);
}
function highlight(text, words = []) {
  const frag = document.createDocumentFragment();
  const escaped = words
    .map((s) => s.replace(/\*$/, "").replace(/[.*+?^{}()|[\]\\$]/g, "\\$&"))
    .filter(Boolean);
  if (!escaped.length) {
    frag.append(text);
    return frag;
  }
  const pattern = new RegExp(escaped.sort((a, b) => b.length - a.length).join("|"), "gi");
  let start = 0;
  for (const match of text.matchAll(pattern)) {
    frag.append(text.slice(start, match.index), el("mark", null, match[0]));
    start = match.index + match[0].length;
  }
  frag.append(text.slice(start));
  return frag;
}

async function call(message) {
  let delay = 110;
  while (true) {
    const reply = await fetch("./api", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(message),
    });
    const data = await reply.json();
    if (data.error) throw new Error(data.error);
    if (!data.pending) return data.result;
    message = { op: "poll", id: data.id };
    await new Promise((resolve) => setTimeout(resolve, delay));
    delay = Math.min(1400, delay * 1.35);
  }
}
function defaults() {
  const collections = Object.keys(coverage.collections);
  return {
    q: examples[0][1],
    scope: "title",
    source: collections.length === 2 ? "both" : collections[0],
    order: "newest",
    after: null,
    before: null,
    available: false,
    limit: pageSize,
    offset: 0,
  };
}
function navigate(update) {
  const hash = new URLSearchParams();
  const base = defaults();
  for (const [k, value] of Object.entries({ ...base, ...update })) {
    if (value != null && value !== "" && (value !== base[k] || k === "q")) hash.set(k, String(value));
  }
  const next = "#" + hash.toString();
  if (next === location.hash) route();
  else location.hash = next;
}
function follow(ref) {
  if ($("modal").open) $("modal").close();
  navigate({ ...state, ref });
}
function inputQuery() {
  const query = {
    q: $("q").value.trim(),
    scope: $("scope").value,
    source: document.querySelector('input[name="source"]:checked').value,
    order: $("order").value,
    after: $("after").value || null,
    before: $("before").value || null,
    available: $("available").checked,
  };
  if (query.scope === "body" || query.available) query.source = "arxiv";
  if (query.source !== "arxiv" && query.order === "cited") query.order = "newest";
  return query;
}
function setFields(q) {
  $("q").value = q.q;
  $("scope").value = q.scope;
  $("after").value = q.after ?? "";
  $("before").value = q.before ?? "";
  $("order").value = q.order;
  $("available").checked = q.available;
  for (const item of document.querySelectorAll('input[name="source"]'))
    item.checked = item.value === q.source;
  adjustFields();
}
function adjustFields() {
  const body = $("scope").value === "body";
  if (body || $("available").checked) document.querySelector('input[value="arxiv"]').checked = true;
  for (const item of document.querySelectorAll('input[name="source"]')) {
    const exists =
      item.value === "both"
        ? Object.keys(coverage.collections).length === 2
        : !!coverage.collections[item.value];
    item.disabled = !exists || (body && item.value !== "arxiv");
  }
  $("available").disabled = body || !coverage.bodies;
  $("available-line").hidden = !coverage.bodies;
  const arxiv = document.querySelector('input[value="arxiv"]').checked;
  $("order").querySelector('[value="cited"]').disabled = !arxiv;
  if (!arxiv && $("order").value === "cited") $("order").value = "newest";
}
function search(event) {
  event?.preventDefault();
  const query = inputQuery();
  if (!query.q) {
    $("q").focus();
    return;
  }
  navigate(query);
}
function activity(years) {
  const graph = $("chart"),
    caption = $("chart-caption");
  graph.replaceChildren();
  caption.replaceChildren();
  const known = Object.keys(years)
    .map(Number)
    .filter(Number.isFinite)
    .sort((a, b) => a - b);
  if (!known.length) return;
  const first = known[0],
    last = known.at(-1),
    stride = Math.max(1, Math.ceil((last - first + 1) / 22));
  const bins = [];
  for (let start = first; start <= last; start += stride) {
    const end = Math.min(last, start + stride - 1);
    let total = 0;
    for (let i = start; i <= end; i++) total += years[i] || 0;
    bins.push({ start, end, total });
  }
  const max = Math.max(...bins.map((b) => b.total));
  for (const bin of bins) {
    const range = bin.start === bin.end ? String(bin.start) : bin.start + "–" + bin.end;
    const item = button("", null, () =>
      navigate({ ...state, after: bin.start, before: bin.end, offset: 0 }),
    );
    item.disabled = !bin.total;
    item.title = range + " · " + number(bin.total) + " records";
    item.setAttribute("aria-label", item.title);
    item.style.height = (bin.total / max) * 96 + "%";
    graph.append(item);
  }
  caption.append(
    el("span", null, first),
    el("span", null, bins.length === 1 ? "matching year" : "Matching records"),
  );
  if (first !== last) caption.append(el("span", null, last));
}
function metadata(hit, full = false) {
  const group = el("span", "meta");
  group.append(
    el("span", "source " + hit.source, sourceName(hit.source)),
    el("span", "", hit.year || "Undated"),
  );
  if (!full) group.append(el("span", "id", hit.ref));
  if (hit.has_text) group.append(el("span", "", "Local text"));
  if (!full && hit.cites != null) group.append(el("span", "", number(hit.cites) + " citations"));
  return group;
}
function renderCompare() {
  $("n-compare").textContent = chosen.size;
  for (const toggle of document.querySelectorAll(".add")) {
    const active = chosen.has(toggle.dataset.ref);
    toggle.classList.toggle("chosen", active);
    toggle.setAttribute("aria-pressed", active);
    toggle.title =
      (active ? "Remove from comparison" : "Compare references") + " · " + toggle.dataset.ref;
    toggle.setAttribute("aria-label", toggle.title);
    toggle.replaceChildren(icon(active ? "check" : "plus"));
  }
}
function toggle(hit) {
  if (chosen.has(hit.ref)) chosen.delete(hit.ref);
  else {
    if (chosen.size >= pageSize) return notify("Compare up to 20 records at once");
    chosen.set(hit.ref, { ref: hit.ref, title: hit.title });
  }
  try {
    localStorage.setItem(key, JSON.stringify([...chosen.values()]));
  } catch {}
  renderCompare();
}

function showRows(data) {
  const { hits, query, total } = data;
  $("total").textContent = number(total) + (total === 1 ? " record" : " records");
  $("summary").replaceChildren();
  for (const [source, values] of Object.entries(data.sources)) {
    const item = el("span");
    item.append(el("i", "dot " + source), sourceName(source) + " " + number(values.total));
    $("summary").append(item);
  }
  if (query.order === "cited") $("summary").append(el("small", "", "Reported preprint counts only"));
  else if (query.scope === "body") $("summary").append(el("small", "", "Markdown body search"));
  activity(data.years);
  const records = $("records");
  records.replaceChildren();
  records.scrollTop = 0;
  for (const hit of hits) {
    const box = el("div", "record");
    box.dataset.id = hit.ref;
    const row = button("", "row", () => follow(hit.ref));
    const title = el("span", "title", hit.title || "Untitled record");
    const venue = el(
      "span",
      "venue",
      [hit.venue, !hit.has_abstract ? "No abstract" : ""].filter(Boolean).join(" · "),
    );
    row.append(metadata(hit), title, venue);
    box.append(row);
    if (hit.source === "pubmed") {
      const add = button("", "add", () => toggle(hit));
      add.dataset.ref = hit.ref;
      box.append(add);
    }
    records.append(box);
  }
  renderCompare();
  if (!hits.length)
    status(
      records,
      total ? "No records on this page" : "No matches in these fields",
      total
        ? "Choose a previous page or a tighter date range."
        : "Try a shorter phrase, a word ending in * or titles + abstracts.",
    );
  $("range").textContent = hits.length
    ? number(query.offset + 1) + "–" + number(query.offset + hits.length) + " of " + number(total)
    : "";
  $("prev").disabled = query.offset === 0;
  $("next").disabled = query.offset + hits.length >= total || query.offset >= 1000;
  $("next").title = query.offset >= 1000 ? "Refine the search to see more records" : "Next page";
}
function parseRoute() {
  const args = new URLSearchParams(location.hash.slice(1)),
    query = defaults();
  for (const k of ["q", "scope", "source", "order"]) if (args.has(k)) query[k] = args.get(k);
  for (const k of ["after", "before", "offset"]) if (args.has(k)) query[k] = Number(args.get(k));
  query.available = args.get("available") === "true";
  if (query.available || query.scope === "body") query.source = "arxiv";
  return { query, ref: args.get("ref") };
}
async function route() {
  const current = ++version;
  readerVersion++;
  const { query, ref } = parseRoute();
  state = query;
  setFields(query);
  const serial = JSON.stringify(query);
  try {
    if (serial !== displayed) {
      selected = null;
      displayed = null;
      result = null;
      const body = query.scope === "body";
      $("total").textContent = "Searching…";
      $("summary").replaceChildren();
      activity({});
      $("prev").disabled = true;
      $("next").disabled = true;
      $("range").textContent = "";
      status(
        $("records"),
        body ? "Searching local paper bodies…" : "Searching local records…",
        body ? "A new phrase can take several minutes. The matched IDs are cached for reuse." : "",
        true,
      );
      status($("reader"), "Choose a result to read it");
      const exact = /^(pmid|arxiv):/i.test(query.q);
      let data;
      if (exact) {
        const paper = await call({ op: "show", ref: query.q.trim() });
        data = {
          query,
          terms: [],
          total: 1,
          sources: { [paper.source]: { total: 1 } },
          hits: [paper],
          years: { [paper.year]: 1 },
        };
      } else data = await call({ op: "search", query });
      if (current !== version) return;
      result = data;
      displayed = serial;
      showRows(data);
    }
    if (current !== version) return;
    const first = result.hits[0]?.ref;
    const review =
      query.q === examples[0][1] &&
      query.offset === 0 &&
      query.order === "newest" &&
      result.hits.find((h) => h.ref === "pmid:41684391");
    const active = ref || review?.ref || first;
    if (active) openPaper(active);
    else status($("reader"), "No paper selected", "Try changing the search terms or filters.");
    if (new URLSearchParams(location.hash.slice(1)).get("compare") === "page") compare("page");
  } catch (error) {
    if (current !== version) return;
    displayed = null;
    result = null;
    $("total").textContent = "Search unavailable";
    status($("records"), "Could not complete this search", error.message);
  }
}
function group(label) {
  const block = el("section", "meta-group");
  block.append(el("h3", null, label));
  return block;
}
function abstract(panel, paper) {
  if (paper.abstract) {
    const prose = el("div", "prose");
    for (const para of paper.abstract.split(/\n+/)) {
      const p = el("p");
      p.append(highlight(para, result.terms));
      prose.append(p);
    }
    panel.append(prose);
  } else panel.append(el("p", "notice", "The source supplied no abstract for this record."));
  const terms = [...paper.subjects, ...(paper.keywords || [])].filter(Boolean);
  const words = terms
    .filter((word, i) => terms.findIndex((w) => w.toLowerCase() === word.toLowerCase()) === i)
    .slice(0, 16);
  if (words.length) {
    const block = group(paper.source === "pubmed" ? "MeSH terms & keywords" : "arXiv categories"),
      tags = el("div", "topics");
    for (const word of words) {
      if (paper.source === "pubmed") {
        const item = button(word, null, () =>
          navigate({ q: '"' + word.replaceAll('"', " ") + '"', scope: "abstract", source: "pubmed" }),
        );
        item.title = "Search titles and abstracts for this phrase";
        tags.append(item);
      } else tags.append(el("span", "tag", word));
    }
    block.append(tags);
    panel.append(block);
  }
  if (paper.same_doi.length) {
    const block = group("Records with the same DOI");
    block.append(
      el("p", "small", "Check whether these reports describe the same study before combining them."),
    );
    for (const candidate of paper.same_doi) {
      block.append(button(candidate.ref, "border more", () => follow(candidate.ref), "arrow"));
    }
    panel.append(block);
  }
  panel.append(el("p", "credit", paper.credit));
}
function sourceButton(hit) {
  const item = button(hit.title || hit.ref, "reference", () => follow(hit.ref));
  const detail = hit.missing
    ? "Missing from this snapshot"
    : [hit.ref, hit.year, hit.flagged ? "Check publication status" : hit.venue]
        .filter(Boolean)
        .join(" · ");
  item.append(el("small", null, detail));
  item.disabled = !!hit.missing;
  return item;
}
async function references(panel, paper, offset = 0) {
  const ids = paper.references;
  if (!offset) {
    panel.append(
      el(
        "p",
        "notice",
        "Only outgoing PubMed IDs supplied with this record are shown. Missing references are common.",
      ),
    );
  }
  if (!ids.length)
    return status(panel, "No PubMed references recorded", "The source list may be incomplete.");
  const box = el("div", "refs");
  panel.append(box);
  status(box, "Resolving local references…", "", true);
  try {
    const refs = await call({ op: "cards", refs: ids.slice(offset, offset + 25) });
    box.replaceChildren(...refs.map(sourceButton));
    if (offset + 25 < ids.length) {
      const more = button("Show more", "border more", () => {
        more.remove();
        references(panel, paper, offset + 25);
      });
      panel.append(more);
    }
  } catch (error) {
    status(box, "Could not load references", error.message);
  }
}
function body(panel, paper) {
  const input = el("input");
  input.placeholder = "Find a literal phrase in this paper";
  input.setAttribute("aria-label", input.placeholder);
  input.maxLength = 300;
  if (state.scope === "body") input.value = result.terms[0] || "";
  const find = new URLSearchParams(location.hash.slice(1)).get("find");
  if (find) input.value = find.slice(0, 300);
  const form = el("form", "find"),
    block = el("div");
  const submit = el("button", "border", "Find");
  submit.type = "submit";
  form.append(input, submit);
  panel.append(form);
  if (state.scope === "body" && result.terms.length > 1) {
    const chips = el("div", "topics");
    for (const term of result.terms)
      chips.append(
        button(term, null, () => {
          input.value = term;
          load(0, term);
        }),
      );
    panel.append(chips);
  }
  panel.append(block);
  let sequence = 0;
  async function load(start, phrase) {
    const n = ++sequence;
    status(block, "Opening local Markdown…", "", true);
    try {
      const page = await call({ op: "passage", ref: paper.ref, start, phrase });
      if (n !== sequence) return;
      if (!page.found) {
        status(
          block,
          start ? "No further matches" : "Phrase not found",
          "This extraction may be incomplete.",
        );
        block.append(
          button("Read from the start", "border", () => {
            input.value = "";
            load(0, "");
          }),
        );
        return;
      }
      const controls = el("div", "section-head more"),
        actions = el("div", "meta");
      const where = el(
        "span",
        "small",
        number(page.start + 1) + "–" + number(page.end) + " of " + number(page.length) + " characters",
      );
      if (page.start)
        actions.append(
          button("Previous", "border", () => {
            input.value = "";
            load(Math.max(0, page.start - 6000), "");
          }),
        );
      if (phrase && page.next < page.length)
        actions.append(button("Next match", "border", () => load(page.next, phrase)));
      if (page.end < page.length)
        actions.append(
          button(
            "Continue",
            "border",
            () => {
              input.value = "";
              load(page.end, "");
            },
            "arrow",
          ),
        );
      controls.append(where, actions);
      const passage = el("div", "extract");
      passage.append(highlight(page.text, phrase ? [phrase] : []));
      block.replaceChildren(controls, passage);
      const copy = controls.cloneNode(true);
      copy.querySelectorAll("button").forEach((b, i) => {
        b.onclick = () => actions.children[i].click();
      });
      block.append(copy);
      if (start || phrase) form.scrollIntoView({ block: "nearest" });
    } catch (error) {
      status(block, "Text unavailable", error.message);
    }
  }
  form.onsubmit = (e) => {
    e.preventDefault();
    const args = new URLSearchParams(location.hash.slice(1));
    args.set("ref", paper.ref);
    if (input.value) args.set("find", input.value);
    else args.delete("find");
    history.replaceState(null, "", "#" + args);
    load(0, input.value);
  };
  load(0, input.value);
}

async function openPaper(ref) {
  const token = ++readerVersion,
    reader = $("reader");
  selected = ref;
  for (const box of document.querySelectorAll(".record")) {
    const active = box.dataset.id === ref;
    box.classList.toggle("active", active);
    box.querySelector(".row").setAttribute("aria-current", active);
    if (active) box.scrollIntoView({ block: "nearest" });
  }
  reader.scrollTop = 0;
  status(reader, "Opening record…", "", true);
  try {
    const paper = await call({ op: "show", ref });
    if (token !== readerVersion) return;
    const heading = el("div", "reader-head"),
      pub = paper.source === "pubmed";
    if (!result.hits.some((r) => r.ref === ref)) {
      heading.append(button("Results", "text-link", () => navigate(state), "back"));
    }
    heading.append(metadata(paper, true));
    const copy = button(
      paper.ref,
      "copy",
      async () => {
        try {
          await navigator.clipboard.writeText(paper.ref);
          notify("Paper ID copied");
        } catch {
          notify("Paper ID  " + paper.ref);
        }
      },
      "copy",
    );
    copy.title = "Copy paper ID";
    heading.append(copy);
    const dest =
      (pub ? "https://pubmed.ncbi.nlm.nih.gov/" : "https://arxiv.org/abs/") + paper.ref.split(":")[1];
    heading.append(link(sourceName(paper.source), dest));
    reader.replaceChildren(heading);
    if (paper.flagged)
      reader.append(
        el(
          "p",
          "notice caution",
          "Publication status warning. Check the source before using this record.",
        ),
      );
    reader.append(el("h1", null, paper.title || "Untitled record"));
    if (paper.authors) reader.append(el("p", "authors", paper.authors));
    const publine = el(
      "p",
      "publication",
      [paper.journal || paper.venue, paper.submitted || paper.year].filter(Boolean).join(" · "),
    );
    if (paper.doi) {
      const doi = link(
        "DOI",
        "https://doi.org/" + paper.doi.split("/").map(encodeURIComponent).join("/"),
      );
      doi.className = "text-link";
      doi.title = paper.doi;
      publine.append(doi);
    }
    reader.append(publine);
    const tags = el("div", "types");
    for (const type of paper.types) tags.append(el("span", "tag", type));
    if (paper.cites != null) tags.append(el("span", "tag", number(paper.cites) + " preprint citations"));
    if (paper.has_text && paper.word_count)
      tags.append(el("span", "tag", number(paper.word_count) + " words"));
    if (tags.children.length) reader.append(tags);
    const tabs = el("div", "tabs");
    reader.append(tabs);
    function tab(label, content, count) {
      const item = button(label, null, () => {
        for (const b of tabs.children) b.setAttribute("aria-pressed", b === item);
        const panel = el("section");
        panel.id = "panel";
        $("panel")?.remove();
        reader.append(panel);
        content(panel, paper);
      });
      if (count != null) item.append(el("small", null, number(count)));
      tabs.append(item);
      return item;
    }
    const lead = tab("Abstract", abstract);
    if (pub) tab("References", references, paper.references.length);
    const full = paper.has_text && coverage.bodies ? tab("Local text", body) : null;
    if (full && (state.scope === "body" || new URLSearchParams(location.hash.slice(1)).has("find")))
      full.click();
    else lead.click();
  } catch (error) {
    if (token === readerVersion) status(reader, "Could not open this record", error.message);
  }
}
function dialog(title) {
  ++dialogVersion;
  $("modal-title").textContent = title;
  const content = $("dialog-content");
  content.replaceChildren();
  if (!$("modal").open) $("modal").showModal();
  $("modal").scrollTop = 0;
  return content;
}
function tips() {
  const content = dialog("Search the local library");
  content.append(
    el(
      "p",
      null,
      'Use spaces to require every word. Double quotes keep a phrase together. A trailing * matches word endings, as in "rare disease*". Titles + abstracts can match terms in different fields.',
    ),
    el(
      "p",
      null,
      "Open one record with pmid:38572754 or arxiv:1207.1394. Use / to focus search, then j and k to move between records. The browser back button retraces your reading.",
    ),
    el(
      "p",
      null,
      "Select + on two or more PubMed results to compare their recorded references. Selections stay in this browser. A shared reference is a lead for review.",
    ),
    el("h3", null, "Local snapshots"),
  );
  for (const [name, value] of Object.entries(coverage.collections)) {
    const c = value.counts;
    content.append(
      el(
        "p",
        null,
        sourceName(name) +
          " · " +
          number(c.records) +
          " records · " +
          number(c.abstracts) +
          " abstracts · " +
          number(c.bodies) +
          " local texts",
      ),
    );
    if (name === "pubmed")
      content.append(
        el(
          "p",
          "small",
          number(c.flagged) +
            " publication warnings are excluded from searches. Direct IDs include flagged records. " +
            value.credit,
        ),
      );
    else
      content.append(
        el(
          "p",
          "small",
          "arXiv dates use the first submission. Most cited includes only the " +
            number(c.with_counts) +
            " preprints with recorded Crossref counts in the July 2026 snapshot. Journal citations may differ.",
        ),
      );
  }
  if (coverage.bodies)
    content.append(
      el(
        "p",
        null,
        "Full text covers a subset of arXiv. It searches literal phrases in extracted Markdown, including references. New searches may take minutes. Use quotes for phrases and omit *. Some extractions are incomplete.",
      ),
    );
  content.append(
    el(
      "p",
      "notice",
      "Records can describe the same study. Source years can include future issue dates. These snapshots may lag publisher changes. Links to PubMed, arXiv and DOI pages open external sites.",
    ),
  );
}
const letter = (i) => String.fromCharCode(65 + i);
async function compare(mode) {
  const content = dialog("Compare references"),
    token = dialogVersion;
  const pagePapers = result?.hits.filter((p) => p.source === "pubmed") || [];
  const wholePage = mode === "page" && pagePapers.length >= 2;
  const papers = wholePage ? pagePapers : [...chosen.values()];
  if (!wholePage && pagePapers.length >= 2) {
    const browse = button(
      "Compare all " + pagePapers.length + " PubMed records on this page",
      "border more",
      () => {
        const args = new URLSearchParams(location.hash.slice(1));
        args.set("compare", "page");
        history.replaceState(null, "", "#" + args);
        compare("page");
      },
      "compare",
    );
    content.append(browse);
  }
  if (papers.length < 2)
    content.append(
      el(
        "p",
        null,
        "Use + beside any two PubMed results. You can combine up to 20 papers from different searches. Selections are saved in this browser.",
      ),
    );
  const list = el("div", "chooser");
  if (papers.length > 4) {
    const details = el("details", "paper-list");
    details.open = !wholePage;
    details.append(
      el("summary", null, "Review " + papers.length + " papers and their references"),
      list,
    );
    content.append(details);
  } else content.append(list);
  const labels = [];
  papers.forEach((p, i) => {
    const row = el("div", "chosen-row"),
      body = el("div", null, p.title || p.ref);
    const remove = button(
      "",
      "square border",
      () => {
        toggle(p);
        compare();
      },
      "close",
    );
    remove.setAttribute("aria-label", "Remove " + p.ref);
    const detail = el("small", null, p.ref);
    labels.push(detail);
    body.append(detail);
    row.append(el("span", null, letter(i)), body);
    if (!wholePage) row.append(remove);
    list.append(row);
  });
  if (papers.length < 2) return;
  const box = el("section");
  content.append(box);
  status(box, "Comparing local records…", "", true);
  try {
    const data = await call({ op: "overlap", refs: papers.map((p) => p.ref) });
    if (token !== dialogVersion) return;
    data.papers.forEach((p, i) => {
      const within = p.cites_selected.map((ref) => letter(papers.findIndex((row) => row.ref === ref)));
      labels[i].append(
        " · " +
          number(p.recorded) +
          " recorded references" +
          (within.length ? " · cites " + within.join(", ") : ""),
      );
    });
    box.replaceChildren(
      el(
        "h3",
        null,
        number(data.shared_total) + " shared of " + number(data.distinct) + " distinct references",
      ),
    );
    const complete = data.papers.filter((p) => p.recorded > 0).length;
    box.append(
      el("p", "small", complete + " of " + papers.length + " records supply outgoing PubMed IDs."),
    );
    box.append(
      el(
        "p",
        "small",
        "Letters mark the papers citing each source. Only recorded PubMed IDs are available. Missing links and shared citations cannot settle whether the underlying samples overlap.",
      ),
    );
    if (data.shared_total > data.shared.length)
      box.append(el("p", "small", "Showing the 100 most frequently shared sources."));
    const shared = el("div", "shared");
    box.append(shared);
    for (const p of data.shared) {
      const item = button("", "reference", () => follow(p.ref));
      item.disabled = !!p.missing;
      const label = el("span", null, p.title || p.ref);
      label.append(
        el(
          "small",
          null,
          [p.ref, p.year, p.missing ? "Unavailable" : p.flagged ? "Publication warning" : ""]
            .filter(Boolean)
            .join(" · "),
        ),
      );
      const links = el("span");
      papers.forEach((row, i) => {
        const present = p.cited_by.includes(row.ref);
        if (!present && papers.length > 6) return;
        const mark = el("span", present ? "letter" : "letter off", present ? letter(i) : "–");
        mark.title = present
          ? "Cited by " + row.ref + " · " + row.title
          : "No citation recorded from " + row.ref;
        links.append(mark);
      });
      item.append(label, links);
      shared.append(item);
    }
  } catch (error) {
    status(box, "Unable to compare references", error.message);
  }
}
async function boot() {
  try {
    coverage = await call({ op: "info" });
    const p = coverage.collections.pubmed?.counts.records || 0;
    const a = coverage.collections.arxiv?.counts.records || 0;
    const compact = (n) => (n ? (n / 1000000).toFixed(2) + "M" : "–");
    $("all-count").textContent = compact(a + p);
    $("pub-count").textContent = compact(p);
    $("arc-count").textContent = compact(a);
    $("library-label").textContent = number(p + a) + " local records";
    $("scope").querySelector('[value="body"]').disabled = !coverage.bodies;
    $("compare").hidden = !p;
    try {
      for (const hit of JSON.parse(localStorage.getItem(key) || "[]")) {
        if (/^pmid:\d+$/.test(hit.ref) && chosen.size < pageSize) chosen.set(hit.ref, hit);
      }
    } catch {}
    renderCompare();
    for (const [label, q] of examples)
      $("examples").append(button(label, null, () => navigate({ q }), "arrow"));
    for (const id of ["search", "years"]) $(id).onsubmit = search;
    $("reset").onclick = () => navigate({ q: $("q").value.trim() || examples[0][1] });
    $("scope").onchange = () => {
      if ($("scope").value === "body") {
        const original = $("q").value;
        $("q").value = original.replace(/\*(?=\s|"|$)/g, "");
        if (original !== $("q").value)
          notify("Body search uses literal phrases. Prefix markers removed.");
      }
      adjustFields();
    };
    $("available").onchange = () => {
      adjustFields();
      search();
    };
    $("order").onchange = search;
    $("collections").onchange = () => {
      if (!document.querySelector('input[value="arxiv"]').checked) $("available").checked = false;
      adjustFields();
      search();
    };
    $("prev").onclick = () => navigate({ ...state, offset: Math.max(0, state.offset - pageSize) });
    $("next").onclick = () => navigate({ ...state, offset: state.offset + pageSize });
    $("library").onclick = tips;
    $("tips").onclick = tips;
    $("compare").onclick = compare;
    $("close").onclick = () => $("modal").close();
    $("modal").onclose = () => {
      const args = new URLSearchParams(location.hash.slice(1));
      if (args.has("compare")) {
        args.delete("compare");
        history.replaceState(null, "", "#" + args);
      }
    };
    window.addEventListener("hashchange", route);
    document.addEventListener("keydown", (event) => {
      if (
        $("modal").open ||
        event.ctrlKey ||
        event.metaKey ||
        event.altKey ||
        ["INPUT", "SELECT"].includes(event.target.tagName)
      )
        return;
      if (event.key === "/") {
        event.preventDefault();
        $("q").select();
      }
      if (!result || !["j", "k"].includes(event.key)) return;
      const i = result.hits.findIndex((hit) => hit.ref === selected) + (event.key === "j" ? 1 : -1);
      if (result.hits[i]) follow(result.hits[i].ref);
    });
    route();
  } catch (error) {
    $("total").textContent = "Index unavailable";
    status($("records"), "Could not open this library", error.message);
  }
}
boot();
