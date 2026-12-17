"use strict";

const $ = (id) => document.getElementById(id);
const safe = (x) =>
  String(x)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const url = (href, label) =>
  `<a href="${safe(href)}" target="_blank" rel="noopener noreferrer">${safe(label)} ↗</a>`;
const paper = (id, label = "PMID " + id) =>
  url("https://pubmed.ncbi.nlm.nih.gov/" + id + "/", label);
const trial = (id, label = id) =>
  url("https://clinicaltrials.gov/study/" + id, label);
const trec = url("https://trec.nist.gov/data/precmed2019.html", "NIST 2019");
const state = {
  view: 0,
  family: 0,
  selected: 2,
  budget: 5,
  share: 25,
  sample: 0,
  caseId: "2019-24",
  burden: 40,
  study: 5,
  horizon: 5,
  query: 4,
};
const chapters = [
  "Follow a trial",
  "Reading budget",
  "Full text",
  "Study value",
  "Borrowing",
  "Horizon",
  "19 searches",
];
const policies = {
  disease: "Disease terms",
  genes: "Disease + gene",
  value: "Bayesian ranking",
  linked: "Bayesian + links",
};
const button = (field, value, label, cls = "") =>
  `<button type="button" class="${cls}" data-field="${field}" data-value="${value}" aria-pressed="${state[field] === value}">${label}</button>`;
function heading(label, title, text, source) {
  $("headline").innerHTML =
    `<div class="eyebrow">0${state.view + 1} / 0${chapters.length} &nbsp; · &nbsp; ${label}</div><h1>${title}</h1><p>${text}</p>`;
  $("source").innerHTML = source;
}
const panel = (label, title) =>
  `<div class="panelhead"><span class="over">${label}</span><h2>${title}</h2></div>`;
const number = (value, label) =>
  `<div><b>${value}</b><span class="tag">${label}</span></div>`;
const dot = (color, label) =>
  `<span style="--swatch:var(--${color})">${label}</span>`;
const families = [
  {
    name: "MASAI",
    id: "NCT04838756",
    subject: "AI in mammography",
    endpoint: "interval cancers",
    key: "D5",
    question: "Did the trial measure cancers between screens?",
    setting: "AI-supported reading versus standard double reading in Sweden.",
    trail:
      "The first search result described a future analysis. The same trial number leads to its results, published three years later.",
    reports: [
      [
        2023,
        37541274,
        "Reading workload",
        "Interim safety analysis",
        "44.3% lower",
        "Screen reading workload fell in the AI-supported arm.",
        "This paper describes the plan to measure interval cancers. A workload reduction alone cannot tell us whether more cancers surfaced between screens.",
      ],
      [
        2025,
        39904652,
        "Cancers found at screening",
        "Detection and tumour characteristics",
        "6.4 vs 5.0",
        "Cancers detected per 1,000 screened, AI-supported versus standard reading.",
        "More cancers found at a screen can mean earlier detection or additional diagnoses. Look for a separate comparison of cancers arising before the next screen.",
      ],
      [
        2026,
        41620232,
        "Cancers between screens",
        "Primary outcome",
        "1.55 vs 1.76",
        "Interval cancers per 1,000 screened, AI-supported versus standard reading.",
        "The rate ratio was 0.88 (95% CI 0.65–1.18). The trial met its noninferiority criterion. The interval includes equal rates, and mortality remains a separate question.",
      ],
    ],
  },
  {
    name: "DENSE",
    id: "NCT01315015",
    subject: "Supplemental MRI",
    endpoint: "interval cancers",
    key: "D1",
    question: "Does the invitation change interval cancer rates?",
    setting:
      "Women aged 50–75 with extremely dense breasts and a normal mammogram.",
    trail:
      "The invitation comparison answers the first question. The later screening round gives a different denominator for the harms of follow-up.",
    reports: [
      [
        2019,
        31774954,
        "Interval cancer rates",
        "Invitation versus usual screening",
        "2.5 vs 5.0",
        "Interval cancers per 1,000 over two years, MRI invitation versus mammography alone.",
        "Only 59% took up MRI. Keep everyone invited in the comparison. Comparing those who accepted with controls would break randomization.",
      ],
      [
        2021,
        33724062,
        "False positives",
        "Second round versus first round",
        "26.3 vs 79.8",
        "False positives per 1,000 MRI screens, second round versus first.",
        "Repeat attendees are a selected group with prior images available. This comparison across rounds does not estimate the randomized benefit of offering MRI.",
      ],
    ],
  },
  {
    name: "ClarIDHy",
    id: "NCT02989857",
    subject: "IDH1-mutant disease",
    endpoint: "progression-free survival",
    key: "B3",
    question: "Which report answers the progression question?",
    setting:
      "Previously treated advanced cholangiocarcinoma, ivosidenib versus placebo.",
    trail:
      "The survival follow-up ranked first. A shared trial number points back to the primary analysis of progression-free survival.",
    reports: [
      [
        2020,
        32416072,
        "Progression-free survival",
        "Primary outcome",
        "2.7 vs 1.4 months",
        "Median time to progression or death, ivosidenib versus placebo.",
        "The hazard ratio was 0.37 (95% CI 0.25–0.54). This endpoint cannot by itself establish a longer life.",
      ],
      [
        2021,
        34554208,
        "Overall survival",
        "Follow-up with crossover",
        "0.79",
        "Overall survival hazard ratio in the randomized comparison (95% CI 0.56–1.12).",
        "A model adjusting for participants switching treatment estimated 0.49 (95% CI 0.34–0.70). That estimate relies on additional assumptions. Keep both analyses attached to the same trial.",
      ],
    ],
  },
];
function trials() {
  const f = families[state.family];
  const [year, id, label, , measure, description, meaning] =
    f.reports[state.selected];
  const rl = D.evidence[f.id][id];
  const suggestion = D.suggestions[f.key];
  const steps = f.reports
    .map(([y, , name, sub], i) =>
      button(
        "selected",
        i,
        `<span class="year">${y}</span><span><b>${name}</b><i>${sub}</i></span>`,
        "step",
      ),
    )
    .join("");
  heading(
    "Trial families",
    f.question,
    "One trial can generate several papers. Choose a paper to see its result, the comparison it supports and the question still open.",
    "Manually checked reports · " + trial(f.id),
  );
  $("scene").innerHTML = `
 <div class="controls"><div class="pillrow">${families.map((a, i) => button("family", i, a.name)).join("")}</div>
 <span class="subtle">${f.setting}</span></div>
 <div class="columns"><section class="block">
 ${panel("One trial · selected reports", f.subject)}
 <div class="trial"><div class="hub"><span class="tag">Shared trial ID</span><h2>${f.name}</h2>${trial(f.id)}</div><div class="steps">${steps}</div></div>
 <div class="note"><strong>Search result.</strong> ${f.trail}</div>
 ${suggestion ? `<div class="source">Suggested next read &nbsp; ${paper(suggestion.start)} &nbsp; → &nbsp; ${paper(suggestion.suggest)}</div>` : ""}
 </section>
 <aside class="block stack" aria-live="polite"><div>
 <span class="over">Reviewed finding · ${year}</span>
 <div class="reading">${measure}</div><p class="hero">${description}</p>
 <p class="source">${paper(id, label)}</p></div>
 <div class="note"><span class="label">What this leaves open</span>
 <p style="margin-top:.45rem">${meaning}</p>
 <details><summary>How the text search classified this paper</summary><p>For ${f.endpoint}, the rule returned “${safe(rl)}”. It checks outcome words, numbers and future tense in abstracts. The figures above come from reading the reports. A same-trial link alone does not verify a result.</p></details>
 </div></aside></div>`;
}

function reading() {
  const budget = state.budget;
  const picked = D.cases.find((x) => x.key === state.caseId);
  const scores = D.budget[budget];
  const options = D.cases
    .map(
      (c) =>
        `<option value="${c.key}" ${c === picked ? "selected" : ""}>${c.key.slice(5)} · ${safe(c.site)} · ${safe(c.gene.toUpperCase())}</option>`,
    )
    .join("");
  const bars = Object.entries(policies)
    .map(
      ([k, label]) =>
        `<div class="scoreline"><span>${label}</span><div class="bar"><div style="width:${(100 * scores[k].hits) / D.cases.length}%"></div></div><b>${scores[k].hits}/${D.cases.length}</b></div>`,
    )
    .join("");
  const paths = Object.entries(policies)
    .map(([k, label]) => {
      const cells = Array.from({ length: 5 }, (_, index) => {
        const result = index < budget ? picked.paths[k][index] : null;
        if (!result) return '<span class="blank" aria-hidden="true">–</span>';
        const [id, grade] = result;
        return `<a class="g${grade}" aria-label="${label}, read ${index + 1}, grade ${grade}, PMID ${id}" href="https://pubmed.ncbi.nlm.nih.gov/${id}/" target="_blank" rel="noopener noreferrer">${grade}</a>`;
      });
      return `<div class="path"><span>${label}</span>${cells.join("")}</div>`;
    })
    .join("");
  const miss = D.diagnostic.find((c) => c.case === picked.key);
  let note =
    "A reader opens papers from left to right and stops after a grade 2. Each cell links to the paper. The methods can choose the same paper.";
  if (!picked.grade2)
    note =
      "No top-grade paper appears in this judged set. An honest answer may be to seek a different source or ask for more context.";
  if (picked.key === "2019-24")
    note = `<strong>Known miss.</strong> After seeing this case, an anatomy and position check moved ${paper(27020207, "one paper")} from rank ${miss.initial_rank} to ${miss.revised_rank}. H1047 and 1047H still require verification. The scores above exclude this fix.`;
  if (picked.key === "2019-02")
    note = `<strong>Check the question.</strong> A ${paper(24309328, "pathology paper")} earned grade 2. The later ${paper(32818466, "ROAR treatment study")} answers a different question and falls outside this pool.`;
  heading(
    "Held-out replay",
    "How far do five abstracts take you?",
    "Change the reading limit for 40 NIST scenarios. Each method searches only papers that assessors judged for that scenario.",
    trec +
      " · " +
      url(
        "https://pmc.ncbi.nlm.nih.gov/articles/PMC8629155/",
        "Relevance criteria",
      ),
  );
  $("scene").innerHTML =
    `<div class="controls"><div class="pillrow"><span class="subtle">Read up to &nbsp;</span>${[1, 2, 3, 4, 5].map((n) => button("budget", n, n)).join("")}<span class="subtle">&nbsp; ${budget === 1 ? "abstract" : "abstracts"}</span></div><label class="pick">Inspect a case <select id="caseId">${options}</select></label></div>
 <div class="readers" aria-live="polite"><section class="block">${panel("All cases · up to " + budget + " reads", "Cases with a top-grade match")}
 <div class="scores">${bars}</div>
 <div class="note">The gene search opened <strong>${scores.genes.reads}</strong> abstracts in total. The Bayesian ranking opened <strong>${scores.value.reads}</strong> and adding links took <strong>${scores.linked.reads}</strong>.</div>
 <details><summary>What did the methods know?</summary>
 <p>Term search ranks by BM25. The model learned relevance from 2017–18 after removing shared test PMIDs. It estimates the gain from another read. The graph changes that estimate after a linked paper is read. Neither model used demographics. The best grade earns 1, a partial match earns 0.25 and each read costs 0.05 in this simulation.</p></details></section>
 <section class="block casebox"><span class="over">Case ${picked.key.slice(5)} · reading order →</span>
 <h2 style="margin-top:.5rem">${safe(picked.site)} · ${safe(picked.gene.toUpperCase())}</h2>
 <p class="subtle caseline">${picked.eligible} judged records available · ${picked.grade2} top-grade matches</p>
 <div class="paths">${paths}</div>
 <p class="subtle" style="margin-top:.8rem">0 unrelated &nbsp;·&nbsp; 1 partial &nbsp;·&nbsp; 2 top grade &nbsp;·&nbsp; – unread &nbsp;·&nbsp; select a grade to read</p>
 <div class="note">${note}</div></section>
 </div>
 <p class="subtle" style="max-width:none;margin-top:1rem">A high relevance grade can include an animal study. Actual eligibility, clinical benefit and the value of changing treatment remain unknown.</p>
 <details><summary>What if looking up the molecular detail also costs time?</summary><p>In a separate, exploratory replay, each case has five time units. Reading costs one unit. Retrieving an existing field uses up time, then the same BM25 term search uses the added context. Buying it first for 1, 2, 3 or 4 units yielded ${[1, 2, 3, 4].map((i) => D.lookup[i].ask.hit).join(", ")} top-grade matches respectively. Disease alone found ${D.lookup[1].disease.hit}. The benchmark selected cases for molecular detail. We treated the field as always available.</p></details>`;
}
const line = (x1, y1, x2, y2, cl = "axis") =>
  `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="${cl}"/>`;
const txt = (x, y, label, anchor = "middle", cl = "") =>
  `<text x="${x}" y="${y}" text-anchor="${anchor}" dominant-baseline="middle" class="${cl}">${safe(label)}</text>`;
const point = (x, y, r, color = "teal") =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="var(--${color})"/>`;
const path = (coords, color, w) =>
  `<polyline points="${coords.join(" ")}" fill="none" stroke="var(--${color})" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round"/>`;
function figure(label, height, draw) {
  const u = parseFloat(getComputedStyle(document.documentElement).fontSize),
    w = $("plot").clientWidth,
    h = height * u;
  $("plot").innerHTML =
    `<svg xmlns="http://www.w3.org/2000/svg" class="chart" viewBox="0 0 ${w} ${h}" role="img" aria-label="${safe(label)}">${draw(w, h, u)}</svg>`;
}
function studyValue() {
  heading(
    "Study value",
    "When would one more study change the choice?",
    "Set the burden of offering MRI in a fictional decision model. One unit is one fewer interval cancer diagnosis per 1,000 people invited over two years.",
    paper(31774954, "DENSE trial") +
      " · " +
      paper(32197720, "Value of information methods"),
  );
  $("scene").innerHTML = `<div class="columns"><section class="block">
 ${panel("Before the result · assumed prior", "Expected value of sample information")}
 <div id="plot"></div>
 <label class="slider">Burden per 1,000<input type="range" id="burden" min="0" max="100" step="1" value="${state.burden}"><output for="burden" id="amount"></output></label>
 <div class="note">The value peaks when both choices look equally good before the study. At either extreme, most possible results would leave the choice unchanged.</div>
 </section>
 <aside class="block stack"><div><span class="over">After the reported result</span>
 <div id="decision" aria-live="polite"></div></div>
 <div class="note"><strong>Which numbers are real?</strong> DENSE reported 2.5 fewer interval cancers per 1,000 invitations (95% CI 1.0–3.7). The model assumes a prior mean of 1.5, SD 1.5 and a symmetric normal approximation.
 <details><summary>Read the calculation</summary><p>The assumed standard error is (3.7 − 1.0) / 3.92. Before seeing an outcome, study value is the average best net benefit after updating minus the best prior net benefit. Conditional gain compares the revised and original choices under the updated estimate. Both use the same units. These illustrative preferences do not measure deaths prevented or include study cost.</p></details></div>
 </aside></div>`;
  updateBurden();
}
function updateBurden() {
  const r = D.sweep[state.burden],
    b = r.burden;
  $("amount").value = b.toFixed(2);
  $("burden").setAttribute("aria-valuetext", b.toFixed(2) + " per 1,000");
  const action = (m) => (m > b ? "invite" : "usual screening");
  $("decision").innerHTML =
    `<div class="reading">${r.switch ? "Choice changes" : "Choice holds"}</div><p>${action(1.5)} → ${action(r.post_mean)}</p>
 <div class="value-row">${number(r.evsi.toFixed(3), "Expected value") + number(r.conditional_gain.toFixed(3), "Conditional gain")}</div>
 <p class="subtle">The model revises the mean benefit from 1.50 to ${r.post_mean.toFixed(2)} per 1,000. It favors inviting when the mean exceeds the burden.</p>`;
  figure(
    "Expected study value peaks at a burden of 1.5. Selected expected value " +
      r.evsi.toFixed(3),
    14,
    (w, h, u) => {
      const l = 2.6 * u,
        rgt = w - 0.85 * u,
        base = h - 1.8 * u,
        x = (v) => l + (v / 5) * (rgt - l),
        y = (v) => base - ((base - 0.45 * u) * v) / 0.6;
      return (
        [0, 0.15, 0.3, 0.45, 0.6]
          .map(
            (t) =>
              line(l, y(t), rgt, y(t)) +
              txt(l - 0.6 * u, y(t), t.toFixed(2), "end"),
          )
          .join("") +
        [0, 1, 1.5, 2, 3, 4, 5].map((t) => txt(x(t), base + u, t)).join("") +
        path(
          D.sweep.map((v) => [x(v.burden), y(v.evsi)]),
          "teal",
          u * 0.16,
        ) +
        line(x(b), base, x(b), y(r.evsi), "ref") +
        point(x(b), y(r.evsi), u * 0.3, "warm") +
        txt(
          x(b) + (b > 3.7 ? -1 : 1) * u * 0.65,
          y(r.evsi) - u * 0.48,
          r.evsi.toFixed(3),
          b > 3.7 ? "end" : "start",
          "strong",
        )
      );
    },
  );
}

const modelNames = {
  independent: "Prior alone",
  common: "One fixed effect",
  separate: "Within groups",
  partial: "Partial sharing",
  exchangeable: "One varied group",
};
const studyNames = {
  18675689: "2008 · After resection",
  29562147: "2018 · After resection",
  29800546: "2018 · After resection, adjusted",
  31995688: "2020 · First-degree relatives",
  35364066: "2022 · Long-term follow-up",
  39079993: "2024 · Community trial",
};
function borrowing() {
  const s = state.study;
  const target = D.models.common.folds[s];
  const other = D.models.partial.folds[s];
  const choice = D.methods
    .map(
      ([id], index) =>
        `<option value="${index}" ${index === s ? "selected" : ""}>${studyNames[id]} · ${id}</option>`,
    )
    .join("");
  heading(
    "Infection and cancer",
    "When should one population inform another?",
    "Hold out one of six H. pylori reports. Each model predicts its reported gastric cancer hazard ratio from a prior or from other studies.",
    paper(target.pmid, "Held-out report") +
      " · " +
      paper(36765552, "Limits in biliary disease"),
  );
  $("scene").innerHTML =
    `<div class="controls"><label class="pick">Withhold <select id="study">${choice}</select></label><span class="subtle">Eradication versus control · gastric cancer outcomes</span></div>
 <div class="columns"><section class="block">
 ${panel("Prediction for the held-out paper", "Median and 95% predictive interval")}
 <div class="legend">${dot("teal", "Predicted median") + dot("warm", "Observed HR " + target.observed.toFixed(2))}</div>
 <div id="plot"></div>
 <div class="note">The horizontal axis uses a log scale. An HR of 1 means equal hazards. Predictions include sampling uncertainty, approximated from the held-out paper’s interval width.</div></section>
 <aside class="block stack" aria-live="polite"><div><span class="over">One common effect</span>
 <div class="reading">${target.predicted.toFixed(2)} predicted</div>
 <p class="hero">The reported HR of ${target.observed.toFixed(2)} falls ${target.covered ? "inside" : "outside"} the interval from ${target.lo.toFixed(2)} to ${target.hi.toFixed(2)}.</p>
 <p>Partial sharing gives ${other.predicted.toFixed(2)} (${other.lo.toFixed(2)}–${other.hi.toFixed(2)}).</p></div>
 <div class="note"><strong>Which evidence can travel?</strong> After resection, the endpoint is another gastric cancer. In prevention studies, it is a first cancer. Model rankings change when we omit the community trial. This exercise gives no treatment estimate for bile duct cancer.
 <details><summary>What differs between rows?</summary><p>The prior alone ignores all other results. A single fixed effect forces every study to agree. Within groups uses only the same clinical setting. Partial sharing correlates the two group means at 0.5. One varied group allows heterogeneity around a shared mean. Six selected reports cannot settle the best approach.</p></details></div></aside></div>`;
  figure(
    "Predictive intervals for five models, observed hazard ratio " +
      target.observed.toFixed(2),
    16,
    (w, h, u) => {
      const l = 9.25 * u,
        r = w - 9.15 * u,
        base = h - 1.65 * u;
      const x = (v) =>
        l + (Math.log(v / 0.15) / Math.log(5.1 / 0.15)) * (r - l);
      const axis = [0.2, 0.3, 0.5, 1, 2, 3, 5]
        .map((t) => line(x(t), u * 0.5, x(t), base) + txt(x(t), base + u, t))
        .join("");
      return (
        axis +
        line(x(target.observed), 0.5 * u, x(target.observed), base, "ref") +
        Object.entries(modelNames)
          .map(([key, label], index) => {
            const row = D.models[key].folds[s];
            const y = ((index + 0.5) * base) / 5;
            return (
              txt(0, y, label, "start", "strong") +
              path(
                [
                  [x(row.lo), y],
                  [x(row.hi), y],
                ],
                "teal",
                0.11 * u,
              ) +
              point(x(row.predicted), y, u * 0.22) +
              txt(
                w,
                y,
                `${row.predicted.toFixed(2)}  (${row.lo.toFixed(2)}–${row.hi.toFixed(2)})`,
                "end",
              )
            );
          })
          .join("")
      );
    },
  );
}
const groups = {
  biliary: ["Biliary cancer", "teal"],
  breast: ["Breast screening", "blue"],
  gastric: ["Gastric + H. pylori", "warm"],
};
const horizonText = {
  5: "Check whether imaging trials move beyond detection and whether treatment studies report survival. A completion date leaves time for reporting and review.",
  10: "Revisit the time between an intervention and a mortality result. New trials entering after this snapshot could change the outlook substantially.",
  15: "Check whether distinct trials have replicated effects in other populations and whether earlier outcomes predicted what mattered later.",
  20: "Compare benefits, harms and access in later cohorts. Registry entries today cannot tell us which interventions will be in use in 2046.",
};
const percent = (v) => (100 * v).toFixed(1) + "%";
function horizon() {
  const n = state.horizon,
    end = 2026 + n;
  const err = D.errors[n],
    matched = D.matched[n];
  const count = Object.values(D.registry).reduce(
    (total, t) => total + t["within_" + n],
    0,
  );
  const watch = D.watch
    .filter((t) => t.year <= end)
    .map(
      (t) =>
        `<li><span class="year">${t.year}</span>${trial(t.nct, t.name)}</li>`,
    )
    .join("");
  heading(
    "Historical backtest",
    "How far can publication trends take us?",
    "The lines count reports tagged as randomized trials per million PubMed records with titles. The horizon changes the historical forecast test and the registry watchlist.",
    "PubMed through 2025 · ClinicalTrials.gov snapshot " + safe(D.registryDate),
  );
  $("scene").innerHTML =
    `<div class="controls"><div class="pillrow">${[5, 10, 15, 20].map((i) => button("horizon", i, i + " years")).join("")}</div>
 <span class="subtle">Historical cutoffs ${err.first}–${err.last} · ${err.comparisons} overlapping comparisons</span></div>
 <div class="columns"><section class="block">
 ${panel("Observed · five-year windows", "Randomized trial reports per million titles")}
 <div class="legend">${Object.values(groups)
   .map(([name, color]) => dot(color, name))
   .join("")}</div>
 <div id="plot"></div>
 <div class="note"><strong>${n}-year error.</strong> Holding the latest rate constant gave ${percent(err.flat.wape)} aggregate error. Extending the prior trend gave ${percent(err.linear.wape)}.
 <details><summary>Compare the same starting years</summary><p>Using only 1994–2004 gives ${percent(matched.flat.wape)} versus ${percent(matched.linear.wape)}. Error is the sum of absolute misses divided by the sum of observed rates. The simulated publication cutoff is one year before the decision date. These broad title screens miss reports, and publication tags change with indexing.</p></details></div>
 </section>
 <aside class="block stack" aria-live="polite">
 <div><span class="over">2027–${end} · registered today</span><div class="reading">${count} trials</div>
 <p class="subtle">Active registrations with estimated primary completion in this window across the three broad searches. Results can come later or never appear.</p>
 <ul class="watches">${watch}</ul></div>
 <div class="note"><strong>Question for ${end}.</strong> ${horizonText[n]}</div>
 </aside></div>`;
  figure(
    "Five-year rates of randomized reports by last year. Breast screening peaks in 1996 to 2000.",
    15,
    (w, h, u) => {
      const l = 2 * u,
        r = w - 3.25 * u,
        base = h - 1.6 * u;
      const x = (v) => l + ((v - 1985) / 40) * (r - l),
        y = (v) => base - ((base - u) * v) / 45;
      const axis =
        [0, 10, 20, 30, 40]
          .map(
            (t) => line(l, y(t), r, y(t)) + txt(l - 0.58 * u, y(t), t, "end"),
          )
          .join("") +
        D.history.breast
          .map((row) => txt(x(row.last), base + 0.98 * u, row.last))
          .join("");
      return (
        axis +
        Object.entries(groups)
          .map(([key, [, color]]) => {
            const rows = D.history[key],
              last = rows.at(-1).per_million;
            const coords = rows.map((row) => [x(row.last), y(row.per_million)]);
            const shift = { biliary: -0.5, breast: 0.5, gastric: 0 }[key];
            return (
              path(coords, color, u * 0.14) +
              coords.map((p) => point(...p, u * 0.17, color)).join("") +
              `<g style="color:var(--${color})">${txt(r + 0.5 * u, y(last) + shift * u, last.toFixed(1), "start")}</g>`
            );
          })
          .join("")
      );
    },
  );
}
function fullText() {
  const { share, sample } = state;
  const pool = D.full[sample ? "one_per_article" : "test"];
  const r = pool[share],
    coverage = percent(r.low_overlap / pool.beyond);
  const show = [
    ["Random, expected", r.random_expectation],
    ["Fitted model", r.fitted],
    ["Least word overlap", r.low_overlap],
  ];
  const bars = show
    .map(
      ([label, v], i) =>
        `<div class="scoreline"><span>${label}</span><div class="bar"><div style="width:${(100 * v) / r.open}%;background:var(--${["quiet", "blue", "teal"][i]})"></div></div><b>${i ? v : v.toFixed(1)}</b></div>`,
    )
    .join("");
  heading(
    "Evidence Inference 2.0",
    "Which abstracts deserve a full-text check?",
    "A reviewer already has the right trial and a particular outcome in mind. Prioritize the questions whose outcome words are hardest to find in the abstract.",
    url(
      "https://evidence-inference.ebm-nlp.com/download/",
      "Evidence Inference 2.0",
    ) +
      " · " +
      url("https://arxiv.org/abs/2005.04177", "Dataset paper"),
  );
  $("scene").innerHTML =
    `<div class="controls"><div class="pillrow"><span class="subtle">Open full text for &nbsp;</span>${[10, 25, 50].map((n) => button("share", n, n + "%")).join("")}<span class="subtle">&nbsp; of questions</span></div><div class="pillrow">${button("sample", 0, "All test questions") + button("sample", 1, "One per article")}</div></div>
 <div class="columns" aria-live="polite">
 <section class="block">
 ${panel(r.open + " full-text checks · " + pool.prompts.toLocaleString("en-US") + " questions", "Checks where reviewers went beyond the abstract")}
 <p class="subtle">A check counts if all accepted passages for that question came from outside the abstract. Each bar spans ${r.open} possible checks.</p>
 <div class="scores">${bars}</div>
 <div class="note"><strong>How it works.</strong> For each question, count the share of distinct outcome terms found in the abstract. Start with the smallest share. The fitted rule also uses overlap with each treatment description and learns from ${D.full.samples.train.prompts.toLocaleString("en-US")} separate training questions.</div>
 </section>
 <aside class="block stack">
 <div><span class="over">Least overlap first</span>
 <div class="reading">${r.low_overlap} of ${r.open} checks</div>
 <p class="hero">${percent(r.low_overlap / r.open)} led to a question where reviewers cited only the full text.</p>
 <p>That covers ${coverage} of the ${pool.beyond} such questions in this set. Another ${pool.beyond - r.low_overlap} would wait.</p>
 </div>
 <div class="note"><strong>What this measures.</strong> Reviewers chose supporting passages. An answer may also be available elsewhere. The questions were constructed from published reports and can share their wording.
 <details><summary>How robust was the lead?</summary><p>Across all test questions at 25% capacity, resampling ${pool.articles} articles gave a descriptive 95% interval of ${D.full.article_bootstrap_25.low_minus_random.map((n) => (100 * n).toFixed(1)).join("–")} percentage points for the gain over random. The interval for the difference from the fitted model includes zero. The split kept each article in just one set.</p></details></div></aside></div>`;
}

const queries = {
  D1: "MRI invitation · interval cancers",
  D2: "Repeat MRI · false positives",
  D3: "Supplemental imaging · detection",
  D4: "Ultrasound · advanced breast cancer",
  D5: "AI mammography · interval cancers",
  D6: "AI mammography · workload",
  D7: "Short MRI versus tomosynthesis",
  D8: "MRI · familial risk",
  D9: "Ultrasound and MRI · elevated risk",
  D10: "Ultrasound · sensitivity and specificity",
  B1: "Biliary cancer · adjuvant therapy",
  B2: "Biliary cancer · initial therapy",
  B3: "IDH1 · progression-free survival",
  B4: "IDH1 · overall survival",
  B5: "FGFR2 · objective response",
  G1: "H. pylori · first-degree relatives",
  G2: "H. pylori · cancer after resection",
  G3: "H. pylori · long-term follow-up",
  G4: "H. pylori · community prevention",
};
function examine() {
  const q = D.panel[state.query];
  const suggested = D.suggestions[q.key];
  const options = D.panel
    .map(
      (c, i) =>
        `<option value="${i}" ${state.query === i ? "selected" : ""}>${c.key} · ${queries[c.key]}</option>`,
    )
    .join("");
  const rows = q.top
    .map(
      (
        p,
        i,
      ) => `<tr class="${q.targets.includes(p.id) ? "target" : ""}"><td>${i + 1}</td><td>${paper(p.id, p.id)}<br><span class="subtle">${p.year}${q.targets.includes(p.id) ? " · target" : ""}</span></td>
 <td>${safe(p.matched.join(", ") || "—")}</td><td>${safe(p.role)}</td></tr>`,
    )
    .join("");
  const rank = (k) => (q.ranks[k] === null ? "—" : q.ranks[k]);
  let hint =
    "Follow the source to check the population, comparator and follow-up. A numeric signal may refer to another result in the same sentence.";
  if (suggested)
    hint = `Both reports name ${trial(suggested.via[0])}. The first hit lacks a numeric signal for this outcome. The rule points to ${paper(suggested.suggest)} in the same trial.`;
  if (q.key === "G3")
    hint = `The ${paper(14722144, "early report")} and the ${paper(35364066, "longer follow-up")} concern the same randomized cohort. The search put the earlier analysis first. Counting both as independent would double-count participants.`;
  if (q.key === "D10")
    hint =
      "The known report did not make the first 100 in any ranking. An endpoint word or even a number can be present in a paper that studies a different population.";
  if (["D3", "D4"].includes(q.key))
    hint =
      "This reference paper was missing from the initial title screen. Multiple citations brought it into the candidate set. It then ranked first even before context scoring.";
  const endpoint =
    {
      false_positive: "false positives",
      advanced: "advanced cancer",
      survival: "overall survival",
      response: "objective response",
      progression: "progression-free survival",
      interval: "interval cancers",
      metachronous: "metachronous cancer",
    }[q.endpoint] || q.endpoint;
  heading(
    "Known-paper challenge",
    "Which report answers the question?",
    safe(q.query),
    "Exploratory set · 19 hand-selected questions · PubMed",
  );
  $("scene").innerHTML = `<div class="controls">
 <label class="pick">Question <select id="query">${options}</select></label>
 <span class="subtle">A target is a preselected report. Other useful papers may appear.</span></div>
 <div class="columns" aria-live="polite">
 <section class="block">
 ${panel("After context scoring", "First five papers")}
 <table class="matches"><thead><tr><th>#</th><th>PubMed</th><th>Matching context</th><th>Outcome signal</th></tr></thead><tbody>${rows}</tbody></table>
 </section>
 <aside class="block stack">
 <div><span class="over">First target rank · lower is better</span>
 <div class="value-row">${number(rank("titles"), "Title pool") + number(rank("citations"), "+ Citations") + number(rank("context"), "+ Context")}</div>
 <p class="subtle">A dash means outside the top 100 or absent from that search. Target reports &nbsp; ${q.targets.map((id) => paper(id, id)).join(" · ")}</p></div>
 <div class="note"><span class="label">Looking for ${safe(endpoint)}</span>
 <p style="margin-top:.6rem">${hint}</p>
 <details><summary>How the report was scored</summary><p>The first search ranks title-screened records by terms in titles and abstracts. Citations add records referenced by at least two papers in the topic. The last step scores term similarity (60%), matching concepts (22%), outcome mentions (12%) and trial tags (6%). The displayed outcome signal is a separate text check. A dash in the context column means the rule matched no tracked prompt.</p></details></div>
 </aside></div>`;
}
const views = [
  trials,
  reading,
  fullText,
  studyValue,
  borrowing,
  horizon,
  examine,
];
function render() {
  $("views").innerHTML = chapters
    .map((label, i) => button("view", i, label))
    .join("");
  views[state.view]();
}
document.addEventListener("click", (event) => {
  const b = event.target.closest("button[data-field]");
  if (!b) return;
  const { field, value } = b.dataset;
  if (state[field] === Number(value)) return;
  state[field] = Number(value);
  if (field === "family") state.selected = [2, 0, 0][state.family];
  render();
  document
    .querySelector(`button[data-field="${field}"][data-value="${value}"]`)
    .focus({ preventScroll: true });
});
document.addEventListener("input", (event) => {
  if (event.target.id === "burden") {
    state.burden = Number(event.target.value);
    updateBurden();
  }
});
document.addEventListener("change", (event) => {
  const { id, value } = event.target;
  if (!["caseId", "study", "query"].includes(id)) return;
  state[id] = id === "caseId" ? value : Number(value);
  render();
  $(id).focus({ preventScroll: true });
});
window.addEventListener("resize", () => {
  if (state.view < 2) return;
  const active = document.activeElement.id;
  const expanded = document.querySelector("details[open]");
  views[state.view]();
  if (expanded) document.querySelector("details").open = true;
  if (active && $(active)) $(active).focus({ preventScroll: true });
});
render();
