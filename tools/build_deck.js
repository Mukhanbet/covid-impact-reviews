// Builds presentation/research_presentation.pptx from the real results.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const SKILL = "/root/.claude/skills/synced/7c18c73a-d3fd-49b0-9604-3c6122e714a2_fb4a77a1-627a-480c-96d4-7f3a86986122/pptx";
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));

const ROOT = "/home/claude/research_project";
const FIG = path.join(ROOT, "results/figures");
const TAB = path.join(ROOT, "results/tables");
const R = JSON.parse(fs.readFileSync(path.join(TAB, "key_results.json"), "utf8"));
const Q = JSON.parse(fs.readFileSync(path.join(TAB, "data_quality_report.json"), "utf8"));
const TA = R.traj_cluster_profiles, RB = R.rhythm_cluster_profiles;
const ML = Object.fromEntries(R.ml_results.map((r) => [r.model, r]));
const f0 = (x) => Number(x).toFixed(0), f2 = (x) => Number(x).toFixed(2);
const monthly = fs.readFileSync(path.join(TAB, "monthly_totals.csv"), "utf8").trim().split("\n").slice(1).map((l) => l.split(","));

const THEME = {
  name: "Review Activity", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1A1A1A", lt1: "FFFFFF", dk2: "14213D", lt2: "EEF3FA", accent1: "257DE0", accent2: "F47230",
    accent3: "00B894", accent4: "6A4CE2", accent5: "8A94A6", accent6: "C9D6EA", hlink: "257DE0", folHlink: "6A4CE2" },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";            // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "COVID-19 Impact on Online Review Activity";
const C = pres.SchemeColor;
const W = 13.333;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 1.2, fontSize: 20, color: C.accent6, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({ title: "CLOSING_DARK", background: { color: HEX.dk2 }, objects: [] });
pres.defineSlideMaster({
  title: "CONTENT", background: { color: HEX.lt1 },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 32, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "COVID-19 Impact on Online Review Activity", options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.5, h: 0.3, fontSize: 10, color: HEX.accent5, align: "right" },
});

// ---------- helpers ----------
async function icon(Comp, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
function pngSize(file) { const b = fs.readFileSync(file); return [b.readUInt32BE(16), b.readUInt32BE(20)]; }
function addFig(slide, file, x, y, maxW, maxH, name) {
  const fp = path.join(FIG, file); const [w, h] = pngSize(fp);
  let ww = maxW, hh = maxW * h / w;
  if (hh > maxH) { hh = maxH; ww = maxH * w / h; }
  slide.addImage({ path: fp, x: x + (maxW - ww) / 2, y, w: ww, h: hh, objectName: name, altText: name });
  return { x: x + (maxW - ww) / 2, y, w: ww, h: hh };
}
const T = (slide, text, o) => slide.addText(text, { isTextBox: true, fontFace: undefined, ...o });
function card(slide, x, y, w, h, fill = C.background2, name = "card") {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.08, objectName: name });
}
async function iconCircle(slide, Comp, x, y, d, fill, name) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: name + " circle" });
  const pad = d * 0.25;
  slide.addImage({ data: await icon(Comp, "FFFFFF"), x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad, objectName: name + " icon", altText: name });
}
function stat(slide, x, y, w, big, label, color = C.accent1) {
  T(slide, big, { x, y, w, h: 0.85, fontSize: 40, bold: true, color, margin: 0, fontFace: "Cambria" });
  T(slide, label, { x, y: y + 0.85, w, h: 0.75, fontSize: 13, color: C.text2, margin: 0, valign: "top" });
}
const S = (title, section) => { const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section }); s.addText(title, { placeholder: "title" }); return s; };

(async () => {
  // ===== 1. Title =====
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("COVID-19 Impact on Online Review Activity", { placeholder: "title" });
  s.addText([{ text: "Time-Series Analysis and Clustering", options: { breakLine: true, bold: true, color: C.background1 } },
             { text: "Basics of Science of Research  ·  December 2026", options: { fontSize: 16 } }], { placeholder: "body" });
  T(s, "Data: Amazon Product and Google Locations Reviews, UCI ML Repository (DOI 10.24432/C5SP7K)", { x: 0.8, y: 6.6, w: 11, h: 0.4, fontSize: 12, color: C.accent6, margin: 0 });
  s.addNotes("Title slide. This project studies how online review activity reacted to COVID-19, using 235 hourly time series of review counts from Amazon and Google Local. Everything shown comes from the real data; no results are simulated.");

  // ===== 2. Introduction =====
  s = S("Why study review activity during COVID-19?", "Introduction");
  T(s, "Every review is a time-stamped trace of a real consumer experience. Counting reviews per hour gives a continuous signal of how consumer life changed when the pandemic hit.",
    { x: 0.6, y: 1.45, w: 6.0, h: 1.5, fontSize: 18, color: C.text1, margin: 0, valign: "top" });
  const intro = [[fa.FaStore, "Local businesses", "Google Local reviews follow in-person visits"], [fa.FaShoppingCart, "Online products", "Amazon reviews follow online purchases"], [fa.FaClock, "Hourly detail", "Shows both the shock and daily rhythms"]];
  for (let i = 0; i < 3; i++) {
    const y = 3.2 + i * 1.15;
    await iconCircle(s, intro[i][0], 0.6, y, 0.8, i === 2 ? C.accent2 : C.accent1, intro[i][1]);
    T(s, intro[i][1], { x: 1.6, y: y - 0.02, w: 4.8, h: 0.4, fontSize: 17, bold: true, color: C.text2, margin: 0 });
    T(s, intro[i][2], { x: 1.6, y: y + 0.38, w: 4.8, h: 0.4, fontSize: 14, color: C.text1, margin: 0 });
  }
  card(s, 7.1, 1.45, 5.6, 5.2, C.background2, "dataset stats card");
  stat(s, 7.5, 1.75, 2.4, "235", "review-activity series (categories)");
  stat(s, 10.1, 1.75, 2.4, "3.06 M", "hourly observations");
  stat(s, 7.5, 3.65, 2.4, "15 mo.", "analysed: Jan 2020 – Apr 2021", C.accent2);
  stat(s, 10.1, 3.65, 2.4, "0", "missing values or duplicates", C.accent2);
  T(s, "Question: did categories react differently, and can their normal rhythm before the pandemic tell us which were hit hardest?", { x: 7.5, y: 5.45, w: 4.9, h: 1.0, fontSize: 14, italic: true, color: C.text2, margin: 0 });
  s.addNotes("Reviews are a by-product of consumer activity: people review restaurants after visiting and products after buying. The dataset has 235 anonymous categories and over three million hourly counts. Our main question is whether categories reacted differently to COVID-19, and whether we can predict that from their normal pre-pandemic rhythm.");

  // ===== 3. Background =====
  s = S("What previous research tells us", "Introduction");
  const bg = [
    [fa.FaWalking, "Fear moved first", "Store visits fell before lockdown orders; legal rules explained only a small part of the drop [5]"],
    [fa.FaCommentDots, "Reviews: mostly content", "Pandemic review studies analysed topics, ratings and tone in single sectors [7, 8, 9]"],
    [fa.FaChartLine, "Counts as a signal", "Review counts can track local economic activity in near real time [6]"],
    [fa.FaSun, "Daily rhythms", "Online activity follows stable work, sleep and leisure cycles [11]"],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + (i % 2) * 6.15, y = 1.5 + Math.floor(i / 2) * 2.65;
    card(s, x, y, 5.95, 2.35, C.background2, bg[i][1]);
    await iconCircle(s, bg[i][0], x + 0.35, y + 0.4, 0.85, i % 2 ? C.accent2 : C.accent1, bg[i][1]);
    T(s, bg[i][1], { x: x + 1.45, y: y + 0.35, w: 4.2, h: 0.5, fontSize: 19, bold: true, color: C.text2, margin: 0 });
    T(s, bg[i][2], { x: x + 1.45, y: y + 0.9, w: 4.25, h: 1.2, fontSize: 15, color: C.text1, margin: 0, valign: "top" });
  }
  s.addNotes("Goolsbee and Syverson showed with phone-location data that consumer traffic fell before the lockdown orders. Studies of reviews during COVID focused on what people wrote. Glaeser, Kim and Luca showed review counts can measure the economy. Golder and Macy showed that online activity has strong daily and weekly rhythms.");

  // ===== 4. Research problem =====
  s = S("Research problem", "Introduction");
  card(s, 0.6, 1.5, 7.2, 4.9, C.background2, "problem statement card");
  T(s, "Problem statement", { x: 0.95, y: 1.75, w: 6.5, h: 0.5, fontSize: 20, bold: true, color: C.text2, margin: 0 });
  T(s, [
    { text: "We do not know how review activity in many different categories reacted to COVID-19.", options: { bullet: true, breakLine: true } },
    { text: "We do not know whether categories fall into distinct response types.", options: { bullet: true, breakLine: true } },
    { text: "We do not know whether a category's normal rhythm before the pandemic is linked to how hard it was hit.", options: { bullet: true } },
  ], { x: 0.95, y: 2.35, w: 6.5, h: 3.6, fontSize: 17, color: C.text1, margin: 0, paraSpaceAfter: 12, valign: "top" });
  await iconCircle(s, fa.FaExclamationTriangle, 8.4, 1.6, 0.9, C.accent2, "warning");
  T(s, "A measurement trap", { x: 9.5, y: 1.7, w: 3.3, h: 0.6, fontSize: 20, bold: true, color: C.accent2, margin: 0 });
  T(s, "Google paused publishing new local reviews from about 20 March 2020 and restored them gradually until early June [G1–G3].", { x: 8.4, y: 2.75, w: 4.3, h: 1.6, fontSize: 16, color: C.text1, margin: 0, valign: "top" });
  T(s, "A drop in review counts may therefore be partly a platform policy, not only a change in behaviour.", { x: 8.4, y: 4.45, w: 4.3, h: 1.4, fontSize: 16, italic: true, color: C.text2, margin: 0, valign: "top" });
  s.addNotes("Three things are unknown: how different categories reacted, whether they form types, and whether normal rhythm predicts the reaction. There is also a measurement problem: Google stopped publishing local reviews for some weeks, so part of the drop may be artificial. We address this directly.");

  // ===== 5. Research gap =====
  pres.addSection({ title: "Research design" });
  s = S("Research gap: grounded in published studies", "Research design");
  const gapRows = [
    ["Previous research", "What was studied", "What is missing"],
    ["Goolsbee & Syverson 2021 [5]", "Foot traffic at 2.25 M businesses", "Online activity; recovery types"],
    ["Cao et al. 2021 [7]; Wang et al. 2022 [9]", "Restaurant review text and monthly volume", "Many categories; hourly data; recovery"],
    ["Kutlubay et al. 2023 [8]", "Ratings of 321 products", "Activity levels, not only ratings"],
    ["Golder & Macy 2011 [11]", "Daily/weekly online rhythms", "Rhythm as a predictor under a shock"],
    ["Nielsen et al. 2021 [13]", "Clustering COVID mobility curves", "Clustering review-activity curves"],
  ];
  s.addTable(gapRows.map((r, i) => r.map((c) => ({ text: c, options: { bold: i === 0, color: i === 0 ? C.background1 : C.text1, fill: { color: i === 0 ? C.text2 : (i % 2 ? C.background1 : C.background2) } } }))),
    { x: 0.6, y: 1.45, w: 7.6, colW: [2.55, 2.55, 2.5], fontSize: 13, border: { type: "solid", pt: 0.5, color: HEX.accent6 }, margin: 0.06, objectName: "gap table" });
  card(s, 8.6, 1.45, 4.1, 4.95, C.text2, "gap statement card");
  T(s, "THE GAP", { x: 8.95, y: 1.7, w: 3.5, h: 0.4, fontSize: 14, bold: true, color: C.accent2, margin: 0, charSpacing: 2 });
  T(s, "No study we found clusters review-activity trajectories across many categories during COVID-19, or links each category's pre-pandemic time-of-day and weekday rhythm to its shock and recovery.",
    { x: 8.95, y: 2.2, w: 3.45, h: 3.0, fontSize: 16, color: C.background1, margin: 0, valign: "top" });
  T(s, "Out of scope: sentiment (no text in the data)", { x: 8.95, y: 5.5, w: 3.45, h: 0.6, fontSize: 12, italic: true, color: C.accent6, margin: 0 });
  s.addNotes("The gap comes from comparing real papers. Earlier work studied foot traffic, review text or ratings in single sectors. Nobody, in the studies we found, clustered review-activity trajectories or used pre-pandemic rhythm to predict vulnerability. The dataset has no text, so sentiment gaps are excluded honestly.");

  // ===== 6. Aim & objectives =====
  s = S("Research aim and objectives", "Research design");
  card(s, 0.6, 1.45, 12.1, 1.15, C.background2, "aim card");
  T(s, [{ text: "Aim  ", options: { bold: true, color: C.accent1 } }, { text: "Describe, group and explain how COVID-19 shock and recovery differed across 235 review-activity series." }],
    { x: 0.9, y: 1.55, w: 11.6, h: 0.95, fontSize: 18, color: C.text2, margin: 0, valign: "middle" });
  const objs = ["Clean and validate the data; define a reliable window", "Measure the aggregate and series-level shock", "Group series by COVID-19 trajectory", "Group series by pre-pandemic rhythm only", "Test the link between rhythm and response", "Test whether the decline began before the Google pause"];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + (i % 3) * 4.1, y = 3.0 + Math.floor(i / 3) * 1.85;
    s.addShape(pres.shapes.OVAL, { x, y, w: 0.65, h: 0.65, fill: { color: i < 3 ? C.accent1 : C.accent2 }, line: { color: i < 3 ? C.accent1 : C.accent2 }, objectName: `objective ${i + 1} badge` });
    T(s, String(i + 1), { x, y, w: 0.65, h: 0.65, fontSize: 20, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0 });
    T(s, objs[i], { x: x + 0.85, y: y - 0.05, w: 3.0, h: 1.2, fontSize: 16, color: C.text1, margin: 0, valign: "top" });
  }
  s.addNotes("One aim and six objectives, from cleaning the data to testing the Google-pause confounder.");

  // ===== 7. RQs & hypotheses =====
  s = S("Research questions and hypotheses", "Research design");
  const hq = [
    ["", "Research question", "Hypothesis", "Test"],
    ["RQ1", "How large was the drop?", "H1: level falls at 13 Mar 2020", "Interrupted time series"],
    ["RQ2", "Are there trajectory types?", "H2: shock depth is multimodal", "Dip test; clustering"],
    ["RQ3", "Does pre-pandemic rhythm matter?", "H3: rhythm groups differ in depth", "Kruskal–Wallis; Spearman"],
    ["RQ4", "Was activity back by late 2020?", "H4: Sep–Dec 2020 below baseline", "Wilcoxon signed-rank"],
    ["RQ5", "Did the fall start before Google's pause?", "H5: 16–19 Mar below baseline", "Wilcoxon signed-rank"],
    ["—", "Do the two clusterings agree?", "C1: clusters are associated", "χ² permutation; Cramér's V"],
  ];
  s.addTable(hq.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, color: i === 0 ? C.background1 : (j === 0 ? C.accent1 : C.text1), fill: { color: i === 0 ? C.text2 : (i % 2 ? C.background1 : C.background2) } } }))),
    { x: 0.6, y: 1.5, w: 12.1, colW: [0.9, 3.9, 3.9, 3.4], fontSize: 17, rowH: 0.62, border: { type: "solid", pt: 0.5, color: HEX.accent6 }, margin: 0.1, objectName: "hypotheses table" });
  s.addNotes("Five research questions, each with a hypothesis and a statistical test, plus a sixth hypothesis about whether the two clusterings agree. Significance level is 0.05, with false-discovery-rate correction where many tests are run.");

  // ===== 8. Dataset =====
  pres.addSection({ title: "Data" });
  s = S("Dataset description", "Data");
  stat(s, 0.6, 1.5, 2.8, "235", "series (anonymous category IDs)");
  stat(s, 3.6, 1.5, 2.8, "13,000", "consecutive hours per series");
  stat(s, 6.6, 1.5, 2.8, "1 h", "perfectly regular step");
  stat(s, 9.6, 1.5, 3.1, "475×", "size difference: smallest vs largest", C.accent2);
  card(s, 0.6, 3.5, 6.0, 3.1, C.background2, "variables card");
  T(s, "Variables", { x: 0.9, y: 3.7, w: 5.4, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0 });
  T(s, [
    { text: "ds", options: { bold: true } }, { text: " – start of the hour", options: { breakLine: true } },
    { text: "y", options: { bold: true } }, { text: " – number of reviews in that hour", options: { breakLine: true } },
    { text: "unique_id", options: { bold: true } }, { text: " – category (Amazon or Google, not disclosed)" },
  ], { x: 0.9, y: 4.25, w: 5.5, h: 2.1, fontSize: 16, color: C.text1, margin: 0, paraSpaceAfter: 10, valign: "top" });
  card(s, 6.9, 3.5, 5.8, 3.1, C.background2, "source card");
  T(s, "Source", { x: 7.2, y: 3.7, w: 5.2, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0 });
  T(s, "UCI ML Repository #1276 (Adler et al., 2026) [1, 2], built from Amazon Reviews 2023 [3] and Google Local review data [4]. Licence CC BY 4.0.",
    { x: 7.2, y: 4.25, w: 5.2, h: 1.3, fontSize: 15, color: C.text1, margin: 0, valign: "top" });
  T(s, "Not published: category names, platform per ID, time zone", { x: 7.2, y: 5.65, w: 5.2, h: 0.7, fontSize: 14, italic: true, color: C.accent2, margin: 0, valign: "top" });
  s.addNotes("Each row is one hour of one category. The data are complete, but the publisher did not say which IDs are Amazon or Google, so we never claim platform identities.");

  // ===== 9. Cleaning =====
  s = S("Data cleaning and preprocessing", "Data");
  const steps = [["Verify", "0 missing, 0 duplicates, all steps = 1 h"], ["Fix types", "Text → datetime; float → integer; drop index"],
    ["Truncation", `Cut after 11 Apr 2021 (${f0(100 * Q.share_excluded_truncation)}% of rows, flagged and kept)`], ["Outliers", `${Q.outliers_flagged} spikes flagged (robust z), not deleted`], ["Normalise", "Each series as % of its own Jan–Feb 2020 level"]];
  for (let i = 0; i < 5; i++) {
    const x = 0.6 + i * 2.48;
    card(s, x, 1.6, 2.25, 2.9, i === 2 ? "FDE7DC" : C.background2, `step ${i + 1}`);
    T(s, String(i + 1), { x: x + 0.25, y: 1.8, w: 1, h: 0.7, fontSize: 32, bold: true, color: i === 2 ? C.accent2 : C.accent1, margin: 0, fontFace: "Cambria" });
    T(s, steps[i][0], { x: x + 0.25, y: 2.5, w: 1.9, h: 0.45, fontSize: 17, bold: true, color: C.text2, margin: 0 });
    T(s, steps[i][1], { x: x + 0.25, y: 3.0, w: 1.85, h: 1.4, fontSize: 14, color: C.text1, margin: 0, valign: "top" });
  }
  addFig(s, "fig01_weekly_total_reviews.png", 0.6, 4.75, 7.4, 2.1, "Fig 1 weekly totals with excluded tail");
  T(s, "Why: weekly totals fall without a break for the last 11 weeks, which is typical of incomplete data collection. Replacing flagged spikes changed shock depth by at most 0.6 points.",
    { x: 8.3, y: 4.85, w: 4.4, h: 1.9, fontSize: 14, color: C.text1, margin: 0, valign: "top" });
  s.addNotes("The original file was never changed. We verified there were no gaps. The main decision was to exclude the last 11 weeks, where totals fall steadily to the end of the file, which looks like incomplete data collection. Outliers were only flagged; a sensitivity test showed they do not matter.");

  // ===== 10. EDA =====
  pres.addSection({ title: "Analysis" });
  s = S("Exploratory analysis: a collapse, then a lower plateau", "Analysis");
  s.addChart(pres.charts.LINE, [{ name: "Monthly total, % of baseline", labels: monthly.map((m) => m[0].slice(2)), values: monthly.map((m) => Number(m[2])) }], {
    x: 0.6, y: 1.45, w: 7.6, h: 5.2, chartColors: [HEX.accent1], lineSize: 3, lineDataSymbol: "circle", lineDataSymbolSize: 7,
    showTitle: true, title: "Total review activity by month (% of Jan–Feb 2020)", titleFontSize: 14, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "t", dataLabelFontSize: 10, dataLabelColor: HEX.dk2, dataLabelFormatCode: "0", dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: "555555", valAxisLabelColor: "555555", catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    valAxisMinVal: 0, valAxisMaxVal: 120, valGridLine: { color: "E6E6E6", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false, objectName: "monthly index chart",
  });
  const eda = [["18", "April 2020: lowest month (% of normal)", C.accent2], ["64–70", "Jul 2020 – Feb 2021: a lower plateau", C.accent1], ["+10%", "more activity at weekends than on weekdays (baseline)", C.text2]];
  for (let i = 0; i < 3; i++) { stat(s, 8.7, 1.55 + i * 1.75, 4.0, eda[i][0], eda[i][1], eda[i][2]); }
  s.addNotes("Monthly totals relative to January–February 2020. Activity fell to 18% of normal in April 2020, recovered to a plateau around two thirds of normal, and only climbed back toward 90% in spring 2021. Reviews peak in the evening and at weekends.");

  // ===== 11. Important visualization =====
  s = S("Key visual: the fall began before Google's pause", "Analysis");
  addFig(s, "fig06_march2020_two_stage_decline.png", 0.6, 1.4, 8.3, 5.3, "Fig 6 two-stage decline March 2020");
  const ms = [[f0(R.aggregate_index_2020_03_02_to_05), "2–5 March: normal", C.text2], [f0(R.aggregate_index_2020_03_16_to_19), "16–19 March: before the pause", C.accent1], [f0(R.aggregate_index_2020_03_23_to_04_19), "23 Mar – 19 Apr: after the pause", C.accent2]];
  for (let i = 0; i < 3; i++) stat(s, 9.4, 1.5 + i * 1.6, 3.3, ms[i][0], ms[i][1], ms[i][2]);
  T(s, `Every series was below its normal weekday level on 16–19 March (median ${f0(100 * R.H5_prepause_median_ratio)}%). H5 supported.`, { x: 9.4, y: 6.0, w: 3.3, h: 0.9, fontSize: 13, italic: true, color: C.text2, margin: 0, valign: "top" });
  s.addNotes("Daily totals as a percentage of normal. Activity was normal in early March, had already dropped to about a third by 16–19 March, before Google's reported pause, and then fell further. So most of the early decline is behavioural, not only a platform effect, which matches the finding of Goolsbee and Syverson.");

  // ===== 12. Methodology =====
  s = S("Research methodology", "Analysis");
  const flow = [[fa.FaBroom, "Clean", "Validate, flag, normalise"], [fa.FaChartLine, "Shock", "Interrupted time series, HAC errors"], [fa.FaRulerVertical, "Metrics", "Depth, trough, recovery"],
    [fa.FaLayerGroup, "Cluster ×2", "Trajectory + baseline rhythm"], [fa.FaBalanceScale, "Test", "Non-parametric, FDR, permutation"], [fa.FaRobot, "Predict", "CV logistic regression and random forest"]];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + i * 2.07;
    await iconCircle(s, flow[i][0], x + 0.5, 1.6, 0.95, i === 3 ? C.accent2 : C.accent1, flow[i][1]);
    if (i < 5) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 1.6, y: 1.9, w: 0.42, h: 0.35, fill: { color: C.accent6 }, line: { color: C.accent6 }, objectName: `arrow ${i + 1}` });
    T(s, flow[i][1], { x, y: 2.75, w: 1.95, h: 0.45, fontSize: 17, bold: true, color: C.text2, align: "center", margin: 0 });
    T(s, flow[i][2], { x, y: 3.2, w: 1.95, h: 0.9, fontSize: 13, color: C.text1, align: "center", margin: 0, valign: "top" });
  }
  card(s, 0.6, 4.5, 12.1, 2.1, C.background2, "design note card");
  T(s, "Key design choice: no circular reasoning", { x: 0.95, y: 4.7, w: 11.4, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0 });
  T(s, "Rhythm clusters use only Jan–Feb 2020 data. COVID-19 outcomes use only March 2020 onwards. So when rhythm predicts the shock, the result is not built into the method. With 235 series, repeated 5-fold cross-validation replaces a single train/test split.",
    { x: 0.95, y: 5.2, w: 11.4, h: 1.25, fontSize: 15, color: C.text1, margin: 0, valign: "top" });
  s.addNotes("The pipeline has six steps. The most important design choice is that rhythm comes only from before the pandemic, so linking it to the COVID response is a fair test. Machine learning is used only as a check, with cross-validation because the sample is small.");

  // ===== 13. Statistical analysis / clustering =====
  s = S("Analysis: two trajectory types", "Analysis");
  addFig(s, "fig10_trajectory_cluster_curves.png", 0.6, 1.4, 8.0, 4.3, "Fig 10 trajectory cluster curves");
  T(s, `ITS: −${f0(-R.H1_its_level_change_pct)}% level change (95% CI ${f0(R.H1_its_ci95_pct[0])}% to ${f0(R.H1_its_ci95_pct[1])}%); all 235 series fall significantly. k = 2 by silhouette; stable (bootstrap ARI ${f2(R.kA_bootstrap_ARI_mean)}).`,
    { x: 0.6, y: 5.85, w: 8.0, h: 0.9, fontSize: 14, color: C.text1, margin: 0, valign: "top" });
  card(s, 8.95, 1.45, 3.75, 2.55, C.background2, "T1 card");
  T(s, `T1 · Rebound (n = ${TA["1"].n_series})`, { x: 9.2, y: 1.6, w: 3.4, h: 0.45, fontSize: 17, bold: true, color: C.accent1, margin: 0 });
  T(s, [{ text: `Trough −${f0(TA["1"].median_shock_depth_pct)}%`, options: { bullet: true, breakLine: true } }, { text: `${f0(100 * TA["1"].share_recovered_90)}% got back to 90%`, options: { bullet: true, breakLine: true } }, { text: `Early 2021: ${f0(TA["1"].median_level_JanApr2021)}% of normal`, options: { bullet: true } }],
    { x: 9.2, y: 2.1, w: 3.4, h: 1.75, fontSize: 15, color: C.text1, margin: 0, paraSpaceAfter: 6, valign: "top" });
  card(s, 8.95, 4.2, 3.75, 2.55, "FDE7DC", "T2 card");
  T(s, `T2 · Lasting decline (n = ${TA["2"].n_series})`, { x: 9.2, y: 4.35, w: 3.4, h: 0.45, fontSize: 17, bold: true, color: C.accent2, margin: 0 });
  T(s, [{ text: `Trough −${f0(TA["2"].median_shock_depth_pct)}%`, options: { bullet: true, breakLine: true } }, { text: `Only ${f0(100 * TA["2"].share_recovered_90)}% got back to 90%`, options: { bullet: true, breakLine: true } }, { text: `Early 2021: ${f0(TA["2"].median_level_JanApr2021)}% of normal`, options: { bullet: true } }],
    { x: 9.2, y: 4.85, w: 3.4, h: 1.75, fontSize: 15, color: C.text1, margin: 0, paraSpaceAfter: 6, valign: "top" });
  s.addNotes("Clustering the weekly trajectories gives two stable types. Both fell sharply in early April; the difference is the recovery. T1 came back to normal by early 2021; T2 stayed at about 60%. The dip test did not find two clean modes in depth, so H2 is not supported: the groups differ more in recovery than in depth.");

  // ===== 14. Results =====
  pres.addSection({ title: "Results and discussion" });
  s = S("Result: pre-pandemic rhythm predicts vulnerability", "Results and discussion");
  addFig(s, "fig14_weekend_ratio_vs_shock_depth.png", 0.6, 1.4, 5.6, 5.4, "Fig 14 weekend ratio vs shock depth");
  stat(s, 6.6, 1.5, 2.9, `ρ = ${f2(R.H3_weekend_ratio_vs_depth_rho)}`, "weekend ratio vs shock depth (Spearman, p < 0.001)");
  stat(s, 9.8, 1.5, 2.9, "95 / 96", "lasting-decline series were weekend-heavy (R1)", C.accent2);
  s.addChart(pres.charts.BAR, [{ name: "ROC AUC", labels: ["Majority baseline", "Logistic regression", "Random forest"],
    values: [ML["Majority-class baseline"].roc_auc_mean, ML["Logistic regression (L2)"].roc_auc_mean, ML["Random forest"].roc_auc_mean] }], {
    x: 6.6, y: 3.45, w: 6.1, h: 3.3, barDir: "bar", chartColors: [HEX.accent5, HEX.accent1, HEX.accent1], invertedColors: [HEX.accent5, HEX.accent1, HEX.accent1],
    showTitle: true, title: "Predicting a severe (≥80%) shock from baseline rhythm: cross-validated AUC", titleFontSize: 12, titleColor: HEX.dk2, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 11, dataLabelColor: HEX.dk2, dataLabelFontFace: "+mn-lt",
    catAxisLabelColor: "555555", valAxisLabelColor: "555555", catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
    valAxisMinVal: 0, valAxisMaxVal: 1, valGridLine: { color: "E6E6E6", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false, catAxisOrientation: "maxMin", objectName: "AUC chart",
  });
  s.addNotes(`Series with more activity at weekends before the pandemic fell further (Spearman 0.72) and recovered less. 95 of the 96 lasting-decline series belong to the weekend-heavy rhythm cluster, and 42 of 43 weekday-heavy series rebounded. Using only January–February 2020 rhythm, a classifier predicts a severe shock with AUC ${f2(ML["Logistic regression (L2)"].roc_auc_mean)} to ${f2(ML["Random forest"].roc_auc_mean)}, against 0.5 for guessing; a permutation test gives p = 0.002.`);

  // ===== 15. Discussion =====
  s = S("Discussion: hypotheses and previous studies", "Results and discussion");
  const hs = [["H1", "Level drop at 13 Mar 2020", "−74%, p < 0.001", true], ["H2", "Depth is multimodal", "Dip p = 0.88", false], ["H3", "Rhythm groups differ in depth", "H = 25.9, p < 0.001", true],
    ["H4", "Still below baseline late 2020", "Median 72%, p < 0.001", true], ["H5", "Fall began before Google pause", "Median 39%, p < 0.001", true], ["C1", "Clusterings associated", "V = 0.36, p < 0.001", true]];
  for (let i = 0; i < 6; i++) {
    const y = 1.5 + i * 0.85;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y: y + 0.05, w: 0.55, h: 0.55, fill: { color: hs[i][3] ? C.accent3 : C.accent5 }, line: { color: hs[i][3] ? C.accent3 : C.accent5 }, objectName: `${hs[i][0]} status` });
    T(s, hs[i][3] ? "✓" : "✗", { x: 0.6, y: y + 0.05, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0 });
    T(s, [{ text: hs[i][0] + "  ", options: { bold: true, color: C.text2 } }, { text: hs[i][1] }], { x: 1.35, y, w: 3.9, h: 0.65, fontSize: 15, color: C.text1, margin: 0, valign: "middle" });
    T(s, hs[i][2], { x: 5.2, y, w: 1.95, h: 0.65, fontSize: 13, color: C.accent5, margin: 0, valign: "middle" });
  }
  card(s, 7.5, 1.45, 5.2, 5.2, C.background2, "comparison card");
  T(s, "Compared with earlier studies", { x: 7.8, y: 1.65, w: 4.7, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0 });
  T(s, [
    { text: "Like foot traffic [5], online review activity fell before the formal rules.", options: { bullet: true, breakLine: true } },
    { text: "Extends [8]: types differ not only in ratings but in how much people review.", options: { bullet: true, breakLine: true } },
    { text: "Rhythms [11] work as a warning sign of vulnerability.", options: { bullet: true, breakLine: true } },
    { text: "Warning for [6]: platform policy can distort review counts.", options: { bullet: true } },
  ], { x: 7.8, y: 2.2, w: 4.7, h: 3.4, fontSize: 15, color: C.text1, margin: 0, paraSpaceAfter: 10, valign: "top" });
  T(s, "Correlation, not causation: rhythm may mark platform or sector.", { x: 7.8, y: 5.75, w: 4.7, h: 0.75, fontSize: 14, italic: true, color: C.accent2, margin: 0, valign: "top" });
  s.addNotes("Five of six hypotheses are supported. H2 is not: shock depth is skewed but not clearly bimodal. Our results agree with Goolsbee and Syverson and extend the review literature. A plausible interpretation is that weekend and evening categories are leisure and in-person visits, but we cannot verify that without labels, so we present it as a hypothesis.");

  // ===== 16. Limitations =====
  s = S("Limitations", "Results and discussion");
  const lim = [[fa.FaTags, "No category labels", "Cannot name platforms or sectors"], [fa.FaCalendarTimes, "No 2019 data", "Seasonality not separated"], [fa.FaBan, "Google pause", "Overlaps the shock; backfill unclear"],
    [fa.FaCut, "Truncated tail", "Last 11 weeks excluded"], [fa.FaGlobe, "Unknown time zone", "Hours are relative, not local"], [fa.FaProjectDiagram, "Observational", "Associations, not causal effects"]];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + (i % 3) * 4.1, y = 1.55 + Math.floor(i / 3) * 2.6;
    card(s, x, y, 3.85, 2.3, C.background2, lim[i][1]);
    await iconCircle(s, lim[i][0], x + 0.3, y + 0.3, 0.75, i === 2 || i === 5 ? C.accent2 : C.accent1, lim[i][1]);
    T(s, lim[i][1], { x: x + 0.3, y: y + 1.2, w: 3.3, h: 0.45, fontSize: 17, bold: true, color: C.text2, margin: 0 });
    T(s, lim[i][2], { x: x + 0.3, y: y + 1.65, w: 3.3, h: 0.5, fontSize: 14, color: C.text1, margin: 0 });
  }
  s.addNotes("The biggest limitation is the missing category labels. We also lack a 2019 comparison year, the Google pause overlaps the shock, and this is observational data, so we report associations only.");

  // ===== 17. Conclusion =====
  s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Results and discussion" });
  T(s, "Conclusion", { x: 0.8, y: 0.6, w: 11.7, h: 0.9, fontSize: 40, bold: true, color: C.background1, margin: 0, fontFace: "Cambria" });
  const concl = [[`−${f0(-R.H1_its_level_change_pct)}%`, "Review activity collapsed, and the fall began before Google's pause."],
    [`${f0(R.H4_recovery_median_index)}%`, "Median level in late 2020: recovery was incomplete and split into two types."],
    [`AUC ${f2(ML["Random forest"].roc_auc_mean)}`, "Pre-pandemic weekend and evening rhythm predicted who was hit hardest."]];
  for (let i = 0; i < 3; i++) {
    const x = 0.8 + i * 4.0;
    T(s, concl[i][0], { x, y: 2.0, w: 3.7, h: 1.0, fontSize: 44, bold: true, color: i === 1 ? C.accent2 : "7FB6F0", margin: 0, fontFace: "Cambria" });
    T(s, concl[i][1], { x, y: 3.1, w: 3.6, h: 1.6, fontSize: 17, color: C.background1, margin: 0, valign: "top" });
  }
  T(s, "Next: rebuild the series with platform and category labels and a 2019 comparison year to test the leisure-vs-online explanation.", { x: 0.8, y: 5.4, w: 11.7, h: 0.9, fontSize: 16, italic: true, color: C.accent6, margin: 0 });
  s.addNotes("Three takeaways: a large shock that started before the platform pause; incomplete, two-type recovery; and a simple pre-pandemic rhythm that predicts vulnerability. Future work should add labels and a comparison year.");

  // ===== 18. References =====
  s = S("References", "Results and discussion");
  const refs = fs.readFileSync(path.join(ROOT, "research/references.md"), "utf8").split("\n").filter((l) => /^\*\*\[(\d+|G\d)\]\*\*/.test(l))
    .map((l) => l.replace(/\*\*/g, "").replace(/\*/g, "").replace(/ \((one of|introduces|working paper)[^)]*\)/g, "").replace(/; dataset page:[^)]*\)/, ""));
  const short = refs.filter((r) => !/^\[(G4|1[5-8])\]/.test(r));
  const half = Math.ceil(short.length / 2);
  [short.slice(0, half), short.slice(half)].forEach((col, j) => {
    T(s, col.map((r, i) => ({ text: r, options: { breakLine: i < col.length - 1 } })), { x: 0.6 + j * 6.15, y: 1.35, w: 5.95, h: 5.5, fontSize: 10, color: C.text1, margin: 0, paraSpaceAfter: 4, valign: "top" });
  });
  s.addNotes("All sources were checked against DOIs or publisher pages. Methods references [15]–[18] and an industry report [G4] are listed in full in the paper and in references.md. Trade-press items [G1–G3] are used only to date the Google review pause.");

  const out = path.join(ROOT, "presentation/research_presentation.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("ok");
})();
