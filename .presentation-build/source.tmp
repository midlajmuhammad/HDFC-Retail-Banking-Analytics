import fs from "node:fs/promises";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const workspaceDir = "C:/Users/midhlaj muhmmd/OneDrive/Desktop/HDFC-Retail-Banking-Analytics-main";
const skillDir = "C:/Users/midhlaj muhmmd/.codex/plugins/cache/openai-primary-runtime/presentations/26.1216.11921/skills/presentations";
const buildDir = path.join(workspaceDir, ".presentation-build");
const outputDir = path.join(workspaceDir, "reports", "presentations");
const finalPath = path.join(outputDir, "HDFC_Credit_Risk_Project_Charts_Explained.pptx");
const logoPath = path.join(workspaceDir, "dashboard", "assets", "hdfc_wordmark_sidebar.png");
const fontFamily = "Arial";
const C = { ink: "#172B4D", navy: "#1C3557", navy2: "#315E91", red: "#C41230", red2: "#E14657", bg: "#F3F6FA", white: "#FFFFFF", pale: "#F7F9FC", line: "#D7DFE9", muted: "#637188", green: "#16845B" };

const { finalizePresentation, applyPresentationChartFont } = await import(pathToFileURL(path.join(skillDir, "container_tools/artifact_tool_utils.mjs")).href);
const artifactToolPath = "C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1216-1161-0_26.1216.1161.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";
const { Presentation, PresentationFile } = await import(pathToFileURL(artifactToolPath).href);

function shape(slide, name, geometry, x, y, w, h, fill = "none", stroke = "none", radius = 0) {
  return slide.shapes.add({ name, geometry: radius ? "roundRect" : geometry, position: { left: x, top: y, width: w, height: h }, fill, line: { style: "solid", fill: stroke, width: stroke === "none" ? 0 : 1 }, ...(radius ? { borderRadius: radius } : {}) });
}
function text(slide, name, value, x, y, w, h, size, color = C.ink, bold = false) {
  const box = slide.shapes.add({ name, geometry: "textbox", position: { left: x, top: y, width: w, height: h }, fill: "none", line: { style: "solid", fill: "none", width: 0 } });
  box.text = value;
  box.text.style = { typeface: fontFamily, fontSize: `${size}pt`, color, bold };
  box.text.insets = 0;
  return box;
}
function header(slide, section, title, page) {
  text(slide, `Section ${page}`, section.toUpperCase(), 64, 29, 1100, 18, 10, C.red, true);
  text(slide, `Title ${page}`, title, 64, 55, 1150, 50, 25, C.ink, true);
  shape(slide, `Header rule ${page}`, "rect", 64, 116, 1152, 2, C.line);
}
function footer(slide, page, source) {
  shape(slide, `Footer line ${page}`, "rect", 64, 674, 1152, 1, C.line);
  text(slide, `Source ${page}`, source, 64, 683, 1060, 18, 8.5, C.muted, false);
  text(slide, `Page ${page}`, String(page), 1180, 682, 36, 18, 9, C.muted, false);
}
function panel(slide, name, x, y, w, h, title, subtitle) {
  shape(slide, `${name} background`, "rect", x, y, w, h, C.white, C.line, 10);
  shape(slide, `${name} header`, "rect", x + 12, y + 12, w - 24, 45, C.navy, "none", 7);
  shape(slide, `${name} accent`, "rect", x + 12, y + 12, 6, 45, C.red);
  text(slide, `${name} title`, title, x + 29, y + 19, w - 56, 19, 13, C.white, true);
  if (subtitle) text(slide, `${name} subtitle`, subtitle, x + 29, y + 38, w - 56, 14, 8.5, "#DFE8F3", false);
}
async function addImage(slide, p, alt, position) {
  const bytes = await fs.readFile(p);
  slide.images.add({ blob: bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), contentType: "image/png", alt, fit: "contain", position });
}
function addNativeChart(slide, name, kind, x, y, w, h, categories, values, opts = {}) {
  const chart = slide.charts.add(kind, {
    position: { left: x, top: y, width: w, height: h },
    categories,
    series: [{ name: opts.seriesName ?? "Default rate (%)", values, fill: C.red, line: { style: "solid", fill: C.red2, width: 3 } }],
    hasLegend: false,
    barOptions: { direction: "bar", grouping: "clustered", gapWidth: 70 },
    lineOptions: { smooth: false },
    dataLabels: { showValue: true, position: kind === "line" ? "top" : "outEnd", numberFormatCode: '0.0"%"', textStyle: { typeface: fontFamily, fontSize: "10pt", bold: true, fill: C.ink } },
    chartFill: C.white,
    chartLine: { style: "solid", fill: "none", width: 0 },
    plotAreaFill: C.white,
    plotAreaLine: { style: "solid", fill: C.white, width: 0 },
    xAxis: { textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.ink }, majorGridlines: { style: "solid", fill: "#E7ECF2", width: 1 }, line: { style: "solid", fill: C.line, width: 1 }, ...(opts.xAxis ?? {}) },
    yAxis: { textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.ink }, majorGridlines: { style: "solid", fill: "#E7ECF2", width: 1 }, line: { style: "solid", fill: C.line, width: 1 }, ...(opts.yAxis ?? {}) },
  });
  chart.name = name;
  applyPresentationChartFont(chart, { fontFamily });
  if (opts.marker && chart.series.items[0]) chart.series.items[0].marker = { symbol: "circle", size: 8 };
  return chart;
}

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
if (await fs.stat(finalPath).then(() => true).catch(() => false)) throw new Error(`Output already exists: ${finalPath}`);
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });

// 1. Cover
{
  const s = deck.slides.add(); s.background.fill = C.bg;
  shape(s, "Cover left stripe", "rect", 0, 0, 16, 720, C.red);
  shape(s, "Cover top rule", "rect", 64, 60, 1152, 2, C.line);
  await addImage(s, logoPath, "HDFC Bank logo supplied with the project", { left: 68, top: 94, width: 245, height: 112 });
  text(s, "Cover section", "HDFC RETAIL BANKING ANALYTICS", 68, 265, 800, 21, 11, C.red, true);
  text(s, "Cover title", "Credit Risk Dashboard", 64, 304, 860, 70, 36, C.ink, true);
  text(s, "Cover subtitle", "Project overview and chart guide", 68, 393, 800, 38, 21, C.muted, false);
  shape(s, "Cover accent card", "rect", 940, 258, 276, 304, C.navy, "none", 12);
  shape(s, "Cover accent line", "rect", 940, 258, 8, 304, C.red);
  text(s, "Cover decision label", "THE PROJECT QUESTION", 972, 302, 215, 22, 10, "#F47C89", true);
  text(s, "Cover decision", "Which loans show higher observed default rates?", 972, 342, 210, 116, 20, C.white, true);
  text(s, "Cover period", "Portfolio records from 28 Jan 2020 to 30 Jun 2025", 68, 612, 900, 24, 12, C.muted, false);
  text(s, "Cover footer", "HDFC Retail Banking Analytics", 68, 650, 900, 20, 9, C.muted, false);
  s.speakerNotes.text = "This deck explains the project and what each chart measures. The dashboard reports historical portfolio patterns. It does not predict an individual applicant's outcome.";
}

// 2. Project overview
{
  const s = deck.slides.add(); s.background.fill = C.bg; header(s, "Project explanation", "A portfolio dashboard for reviewing observed loan defaults", 2);
  text(s, "Overview subhead", "Built for the Credit Risk Head to compare historical default rates across loan groups", 64, 132, 1148, 26, 13, C.muted, false);
  const cards = [
    { x: 64, title: "DECISION QUESTION", value: "Which loans may need tighter checks?", detail: "Use portfolio patterns to guide review priorities." },
    { x: 455, title: "DATA SCOPE", value: "8,442 loan records", detail: "1,233 are marked as defaults (14.61%)." },
    { x: 846, title: "DASHBOARD OUTPUT", value: "Four comparison charts", detail: "Loan type, income, late payments, and segment." },
  ];
  for (const [i, c] of cards.entries()) {
    shape(s, `Overview card ${i} background`, "rect", c.x, 194, 370, 172, C.white, C.line, 10);
    shape(s, `Overview card ${i} accent`, "rect", c.x, 194, 6, 172, C.red);
    text(s, `Overview card ${i} label`, c.title, c.x + 24, 216, 324, 20, 10, C.red, true);
    text(s, `Overview card ${i} value`, c.value, c.x + 24, 253, 324, 52, 20, C.ink, true);
    text(s, `Overview card ${i} detail`, c.detail, c.x + 24, 316, 322, 36, 11, C.muted, false);
  }
  panel(s, "Project flow", 64, 392, 1152, 226, "How the project works", "From supplied tables to a filtered view of historical default rates");
  const steps = [
    { x: 96, n: "01", title: "Load", body: "Read loans and customer records from the local SQLite database." },
    { x: 382, n: "02", title: "Join and filter", body: "Join by customer_id. Apply date, loan, income, segment, and data-quality filters." },
    { x: 668, n: "03", title: "Summarize", body: "Count loans and defaults, then calculate default rate for each group." },
    { x: 954, n: "04", title: "Compare", body: "Use chart-specific filters to explore one chart at a time." },
  ];
  for (const [i, step] of steps.entries()) {
    if (i < steps.length - 1) shape(s, `Flow connector ${i}`, "rect", step.x + 214, 484, 54, 2, "#B9C7D7");
    shape(s, `Flow step ${i} circle`, "ellipse", step.x, 466, 40, 40, C.navy, "none");
    text(s, `Flow step ${i} number`, step.n, step.x + 4, 478, 32, 16, 9, C.white, true);
    text(s, `Flow step ${i} title`, step.title, step.x, 520, 220, 21, 13, C.ink, true);
    text(s, `Flow step ${i} body`, step.body, step.x, 548, 222, 50, 9.5, C.muted, false);
  }
  footer(s, 2, "Source: dashboard/app.py and data/raw/hdfc.db");
  s.speakerNotes.text = "The dashboard is a descriptive classroom analysis. It gives a portfolio view for a Credit Risk Head, with drill-down controls for each chart.\n\nSource: dashboard/app.py, README.md, and data/raw/hdfc.db.";
}

// 3. Data and chart guide
{
  const s = deck.slides.add(); s.background.fill = C.bg; header(s, "Project explanation", "The dashboard combines loan outcomes with customer groups", 3);
  panel(s, "Data scope", 64, 148, 550, 414, "Data and definitions", "The supplied project database is the source for the dashboard");
  text(s, "Data source name", "SQLite database  ·  data/raw/hdfc.db", 92, 224, 490, 30, 15, C.ink, true);
  text(s, "Data source detail", "Loans are joined to customers using customer_id. The joined table provides loan type, principal, delinquency count, default flag, income band, customer segment, and recorded churn date.", 92, 266, 480, 82, 11, C.muted, false);
  shape(s, "Rate formula panel", "rect", 92, 374, 490, 102, C.pale, C.line, 8);
  text(s, "Rate formula label", "DEFAULT RATE", 112, 392, 180, 18, 10, C.red, true);
  text(s, "Rate formula", "Loans marked default ÷ loans in the group", 112, 423, 430, 26, 15, C.ink, true);
  text(s, "Data period note", "Record dates run from 28 Jan 2020 through 30 Jun 2025.", 92, 506, 478, 24, 10, C.muted, false);

  panel(s, "Dashboard filters", 638, 148, 578, 414, "How to read the dashboard", "Portfolio filters set the base. Chart filters narrow one view");
  const filterRows = [
    ["Sidebar filters", "Date range, loan type, income band, segment, and exclude-after-churn toggle."],
    ["Chart filters", "Each chart has its own filter row. “Use sidebar” follows the global selection."],
    ["Tabs", "Portfolio overview contains loan-type and income charts. Risk analysis contains delinquency and segment charts."],
  ];
  for (let i = 0; i < filterRows.length; i++) {
    const y = 238 + i * 87;
    shape(s, `Filter guide marker ${i}`, "rect", 670, y + 2, 5, 58, i === 0 ? C.red : C.navy2);
    text(s, `Filter guide title ${i}`, filterRows[i][0], 691, y, 472, 20, 12, C.ink, true);
    text(s, `Filter guide body ${i}`, filterRows[i][1], 691, y + 26, 472, 46, 10.5, C.muted, false);
  }
  shape(s, "Data quality callout", "rect", 670, 505, 512, 34, "#FFF3F4", "#F0D5D8", 6);
  text(s, "Data quality flag", "463 loan rows are dated after the linked customer's churn date.", 685, 514, 484, 18, 9.5, C.red, true);
  footer(s, 3, "Source: data/raw/hdfc.db, loans and customers tables");
  s.speakerNotes.text = "Default rate is a share within each displayed group. The global sidebar changes the portfolio in scope; each chart can apply separate filters. The data contains 463 loans dated after the linked customer's recorded churn date.\n\nSource: data/raw/hdfc.db; join key customer_id; post-churn rule disbursal_date > churn_date.";
}

// 4. Loan type chart
{
  const s = deck.slides.add(); s.background.fill = C.bg; header(s, "Chart explanation 1 of 4", "Loan type chart compares default rates by product", 4);
  text(s, "Loan type explanation", "Each bar is the share of loans in that type marked as default. Counts provide group size context.", 64, 132, 1148, 25, 12, C.muted, false);
  panel(s, "Loan type exhibit", 64, 178, 820, 430, "Observed default rate by loan type", "Default rate (%)  ·  horizontal bars show each loan type");
  addNativeChart(s, "Default rate by loan type", "bar", 86, 246, 770, 332,
    ["Two-Wheeler Loan", "Personal Loan", "Auto Loan", "Education Loan", "Home Loan"],
    [8.09, 11.06, 15.16, 16.68, 24.82],
    { xAxis: { minimumScale: 0, maximumScale: 30, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } });
  panel(s, "Loan type notes", 906, 178, 310, 430, "How to read it", "Group size and rate together");
  text(s, "Home loan label", "HIGHEST", 930, 251, 260, 18, 9, C.red, true);
  text(s, "Home loan figure", "Home Loan  ·  24.82%", 930, 278, 260, 28, 13, C.ink, true);
  text(s, "Home loan count", "344 defaults / 1,386 loans", 930, 312, 260, 20, 10, C.muted, false);
  shape(s, "Loan notes divider", "rect", 930, 352, 260, 1, C.line);
  text(s, "Two wheeler label", "LOWEST", 930, 374, 260, 18, 9, C.green, true);
  text(s, "Two wheeler figure", "Two-Wheeler  ·  8.09%", 930, 401, 260, 28, 13, C.ink, true);
  text(s, "Two wheeler count", "98 defaults / 1,212 loans", 930, 435, 260, 20, 10, C.muted, false);
  text(s, "Loan type reading", "Rate is not the same as total defaults: Home loans have 344 defaults, while Personal loans have 312 across a larger group.", 930, 480, 250, 82, 10, C.muted, false);
  footer(s, 4, "Source: data/raw/hdfc.db, loans grouped by loan_type");
  s.speakerNotes.text = "This bar chart compares default rate by loan_type. The rate is defaults divided by loans within each type. Home Loan is 344 / 1,386 = 24.82%. Two-Wheeler Loan is 98 / 1,212 = 8.09%. Rates describe the dataset, not causality.\n\nSource: data/raw/hdfc.db, loans table.";
}

// 5. Income chart
{
  const s = deck.slides.add(); s.background.fill = C.bg; header(s, "Chart explanation 2 of 4", "Income chart compares default rates across income bands", 5);
  text(s, "Income explanation", "Read the rate labels against the number of loans in each band; the groups are not equal in size.", 64, 132, 1148, 25, 12, C.muted, false);
  panel(s, "Income exhibit", 64, 178, 820, 430, "Observed default rate by income band", "Default rate (%)  ·  grouped by customer income band");
  addNativeChart(s, "Default rate by income band", "bar", 86, 246, 770, 332,
    ["20L+", "10-20L", "6-10L", "3-6L", "<3L"], [4.58, 7.67, 12.02, 18.17, 28.09],
    { xAxis: { minimumScale: 0, maximumScale: 35, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } });
  panel(s, "Income notes", 906, 178, 310, 430, "How to read it", "Rate with denominator");
  text(s, "Low income label", "HIGHEST", 930, 251, 260, 18, 9, C.red, true);
  text(s, "Low income figure", "<3L  ·  28.09%", 930, 278, 260, 28, 13, C.ink, true);
  text(s, "Low income count", "407 defaults / 1,449 loans", 930, 312, 260, 20, 10, C.muted, false);
  shape(s, "Income notes divider", "rect", 930, 352, 260, 1, C.line);
  text(s, "High income label", "LOWEST", 930, 374, 260, 18, 9, C.green, true);
  text(s, "High income figure", "20L+  ·  4.58%", 930, 401, 260, 28, 13, C.ink, true);
  text(s, "High income count", "41 defaults / 895 loans", 930, 435, 260, 20, 10, C.muted, false);
  text(s, "Income caution", "This chart shows an association in the supplied records. It does not show that income causes a loan to default.", 930, 480, 250, 70, 10, C.muted, false);
  footer(s, 5, "Source: data/raw/hdfc.db, loans joined to customers by customer_id");
  s.speakerNotes.text = "Income bands are ordered from lower to higher income. The observed rate ranges from 28.09% for <3L (407 / 1,449) to 4.58% for 20L+ (41 / 895). The chart does not establish causality.\n\nSource: data/raw/hdfc.db, loans joined to customers on customer_id.";
}

// 6. Late payment chart
{
  const s = deck.slides.add(); s.background.fill = C.bg; header(s, "Chart explanation 3 of 4", "Late-payment chart shows rates by delinquency count", 6);
  text(s, "Late payment explanation", "The line connects default rates at delinquency counts from zero through six.", 64, 132, 1148, 25, 12, C.muted, false);
  panel(s, "Late payment exhibit", 64, 178, 1152, 430, "Observed default rate by late-payment count", "Default rate (%)  ·  each point is a delinquency-count group");
  addNativeChart(s, "Default rate by delinquency count", "line", 100, 244, 1080, 282,
    ["0", "1", "2", "3", "4", "5", "6"], [6.71, 12.51, 18.13, 25.25, 34.00, 30.39, 38.49],
    { marker: true, xAxis: { title: { text: "Delinquency count", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } }, yAxis: { minimumScale: 0, maximumScale: 45, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } });
  text(s, "Late counts", "Loans at each point  ·  3,367   |   2,390   |   1,136   |   499   |   300   |   181   |   569", 102, 543, 1060, 22, 10, C.muted, false);
  shape(s, "Late dip callout", "rect", 101, 574, 1070, 20, "#FFF3F4", "none", 4);
  text(s, "Late dip detail", "One dip appears at five late payments: 30.39%, below 34.00% at four. The overall pattern is upward, but not perfectly monotonic.", 115, 576, 1045, 16, 9.5, C.red, true);
  footer(s, 6, "Source: data/raw/hdfc.db, loans grouped by delinquency_count");
  s.speakerNotes.text = "The line reports a rate for each delinquency_count. Loan counts in chart order 0 through 6 are 3,367; 2,390; 1,136; 499; 300; 181; and 569. The rate rises overall but dips from 34.00% at four to 30.39% at five.\n\nSource: data/raw/hdfc.db, loans table.";
}

// 7. Customer segment chart
{
  const s = deck.slides.add(); s.background.fill = C.bg; header(s, "Chart explanation 4 of 4", "Segment chart compares observed rates by customer group", 7);
  text(s, "Segment explanation", "The bars show each segment’s share of loans marked as default, with counts to show group size.", 64, 132, 1148, 25, 12, C.muted, false);
  panel(s, "Segment exhibit", 64, 178, 820, 430, "Observed default rate by customer segment", "Default rate (%)  ·  grouped by customer segment");
  addNativeChart(s, "Default rate by customer segment", "bar", 86, 246, 770, 332,
    ["NRI", "Salaried", "Self-employed", "Senior Citizen", "Student"], [12.35, 12.40, 14.19, 14.90, 24.59],
    { xAxis: { minimumScale: 0, maximumScale: 30, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } });
  panel(s, "Segment notes", 906, 178, 310, 430, "How to read it", "Compare both rate and size");
  text(s, "Student label", "HIGHEST", 930, 251, 260, 18, 9, C.red, true);
  text(s, "Student figure", "Student  ·  24.59%", 930, 278, 260, 28, 13, C.ink, true);
  text(s, "Student count", "252 defaults / 1,025 loans", 930, 312, 260, 20, 10, C.muted, false);
  shape(s, "Segment notes divider", "rect", 930, 352, 260, 1, C.line);
  text(s, "NRI label", "LOWEST", 930, 374, 260, 18, 9, C.green, true);
  text(s, "NRI figure", "NRI  ·  12.35%", 930, 401, 260, 28, 13, C.ink, true);
  text(s, "NRI count", "62 defaults / 502 loans", 930, 435, 260, 20, 10, C.muted, false);
  text(s, "Segment caution", "Segment rates describe this dataset only. They do not explain why an individual loan defaulted.", 930, 480, 250, 70, 10, C.muted, false);
  footer(s, 7, "Source: data/raw/hdfc.db, loans joined to customers by customer_id");
  s.speakerNotes.text = "The chart groups joined loan records by customer segment. Student is 252 / 1,025 = 24.59%. NRI is 62 / 502 = 12.35%. The chart provides descriptive comparisons, not an individual risk score or causal explanation.\n\nSource: data/raw/hdfc.db, loans joined to customers on customer_id.";
}

const draftPath = path.join(buildDir, "project-charts-draft.pptx");
const exported = await PresentationFile.exportPptx(deck);
await exported.save(draftPath);
const python = "C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1216-1161-0_26.1216.1161.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe";
const fontPatch = spawnSync(python, [path.join(buildDir, "patch_chart_workbook_font.py"), draftPath, fontFamily], { encoding: "utf8", maxBuffer: 1024 * 1024 });
if (fontPatch.error || fontPatch.status !== 0) throw new Error(`Could not set embedded chart workbook fonts: ${fontPatch.stderr || fontPatch.error}`);
fs.link = async (source, destination) => fs.copyFile(source, destination, 1);
const validation = await finalizePresentation({
  explicitTotalSlideCount: 7,
  workspaceDir,
  candidatePath: draftPath,
  finalPath,
  pythonExecutable: python,
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--cover-role", "cover", "--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry"],
  requiredNativeChartOwnerSlides: [4, 5, 6, 7],
  fontPolicy: { basis: "default" },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "validation.json"),
});
console.log(JSON.stringify({ finalPath, slideCount: deck.slides.items.length, validation }, null, 2));
