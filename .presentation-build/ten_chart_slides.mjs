import fs from "node:fs/promises";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const workspaceDir = "C:/Users/midhlaj muhmmd/OneDrive/Desktop/HDFC-Retail-Banking-Analytics-main";
const skillDir = "C:/Users/midhlaj muhmmd/.codex/plugins/cache/openai-primary-runtime/presentations/26.1216.11921/skills/presentations";
const buildDir = path.join(workspaceDir, ".presentation-build");
const outputDir = path.join(workspaceDir, "reports", "presentations");
const finalPath = path.join(outputDir, "HDFC_Credit_Risk_Charts_Explained_10_Slides.pptx");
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
function addNativeChart(slide, name, kind, x, y, w, h, categories, values, opts = {}) {
  const chart = slide.charts.add(kind, {
    position: { left: x, top: y, width: w, height: h }, categories,
    series: [{ name: opts.seriesName ?? "Default rate (%)", values, fill: opts.fill ?? C.red, line: { style: "solid", fill: C.red2, width: 3 } }],
    hasLegend: false,
    barOptions: { direction: opts.direction ?? "bar", grouping: "clustered", gapWidth: 70 },
    lineOptions: { smooth: false },
    dataLabels: { showValue: true, position: kind === "line" ? "top" : "outEnd", numberFormatCode: opts.numberFormatCode ?? '0.0"%"', textStyle: { typeface: fontFamily, fontSize: "10pt", bold: true, fill: C.ink } },
    chartFill: C.white, chartLine: { style: "solid", fill: "none", width: 0 },
    plotAreaFill: C.white, plotAreaLine: { style: "solid", fill: C.white, width: 0 },
    xAxis: { textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.ink }, majorGridlines: { style: "solid", fill: "#E7ECF2", width: 1 }, line: { style: "solid", fill: C.line, width: 1 }, ...(opts.xAxis ?? {}) },
    yAxis: { textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.ink }, majorGridlines: { style: "solid", fill: "#E7ECF2", width: 1 }, line: { style: "solid", fill: C.line, width: 1 }, ...(opts.yAxis ?? {}) },
  });
  chart.name = name;
  applyPresentationChartFont(chart, { fontFamily });
  if (opts.marker && chart.series.items[0]) chart.series.items[0].marker = { symbol: "circle", size: 8 };
  return chart;
}
function makeSlide({ page, section, title, intro, chartTitle, chartSubtitle, kind = "bar", categories, values, opts = {}, callouts, source, notes }) {
  const slide = deck.slides.add();
  slide.background.fill = C.bg;
  header(slide, section, title, page);
  text(slide, `Intro ${page}`, intro, 64, 132, 1148, 26, 12, C.muted, false);
  panel(slide, `Chart ${page}`, 64, 178, 820, 430, chartTitle, chartSubtitle);
  addNativeChart(slide, `Editable chart ${page}`, kind, 86, 246, 770, 332, categories, values, opts);
  panel(slide, `Explanation ${page}`, 906, 178, 310, 430, "How to read it", "A short guide to the comparison");
  text(slide, `Explanation body ${page}`, callouts.join("\n\n"), 930, 251, 260, 286, 12, C.ink, false);
  footer(slide, page, source);
  slide.speakerNotes.text = notes;
  return slide;
}

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
if (await fs.stat(finalPath).then(() => true).catch(() => false)) throw new Error(`Output already exists: ${finalPath}`);
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });

const slides = [
  { section: "Portfolio baseline", title: "About one in seven loans is marked as a default", intro: "The chart compares defaulted loans with the rest of the supplied portfolio.", chartTitle: "Loans by recorded outcome", chartSubtitle: "Loan count · 8,442 loans in total", categories: ["Not marked default", "Marked default"], values: [7209, 1233], opts: { seriesName: "Loan count", numberFormatCode: "#,##0", xAxis: { minimumScale: 0, maximumScale: 8500, title: { text: "Number of loans", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["8,442 loans are in scope.", "1,233 are marked as defaults.", "Overall observed default rate: 14.61%.", "Rate = defaults divided by loans."], source: "Source: data/raw/hdfc.db, loans table", notes: "This baseline chart shows the portfolio denominator and the count marked as default. 1,233 / 8,442 = 14.61%. This is a descriptive rate for the supplied classroom data." },
  { section: "Loan type · rate", title: "Home loans have the highest observed default rate", intro: "Each bar is the default share within that loan type.", chartTitle: "Observed default rate by loan type", chartSubtitle: "Default rate (%) · compare the rate with the group size", categories: ["Two-Wheeler Loan", "Personal Loan", "Auto Loan", "Education Loan", "Home Loan"], values: [8.09, 11.06, 15.16, 16.68, 24.82], opts: { xAxis: { minimumScale: 0, maximumScale: 30, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Highest: Home Loan · 24.82%", "344 defaults from 1,386 loans", "Lowest: Two-Wheeler · 8.09%", "98 defaults from 1,212 loans"], source: "Source: data/raw/hdfc.db, loans grouped by loan_type", notes: "Home Loan has a 24.82% rate (344 / 1,386); Two-Wheeler Loan has 8.09% (98 / 1,212). These are observed group differences, not evidence of cause." },
  { section: "Loan type · group size", title: "Personal loans make up the largest loan-type group", intro: "A rate can look different from the number of defaults when group sizes differ.", chartTitle: "Loan count by loan type", chartSubtitle: "Counts · total defaults across all loan types: 1,233", categories: ["Two-Wheeler Loan", "Education Loan", "Home Loan", "Auto Loan", "Personal Loan"], values: [1212, 1373, 1386, 1649, 2822], opts: { seriesName: "Loans", numberFormatCode: "#,##0", xAxis: { minimumScale: 0, maximumScale: 3200, title: { text: "Number of loans", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Personal Loan is the largest group: 2,822 loans.", "Home Loan has the highest rate, but not the most loans.", "Compare both the rate chart and this count chart before interpreting volume."], source: "Source: data/raw/hdfc.db, loans grouped by loan_type", notes: "This count chart gives denominators for the loan type rate comparison. Personal Loans contain 2,822 records. Home Loans contain 1,386 and have the highest observed default rate." },
  { section: "Income band · rate", title: "Observed default rates decrease across the income bands", intro: "The chart compares the share marked as default in each customer income band.", chartTitle: "Observed default rate by income band", chartSubtitle: "Default rate (%) · income-band groups have different sizes", categories: ["20L+", "10-20L", "6-10L", "3-6L", "<3L"], values: [4.58, 7.67, 12.02, 18.17, 28.09], opts: { xAxis: { minimumScale: 0, maximumScale: 35, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Highest: <3L · 28.09%", "407 defaults from 1,449 loans", "Lowest: 20L+ · 4.58%", "41 defaults from 895 loans", "This pattern is descriptive; it does not show that income causes default."], source: "Source: data/raw/hdfc.db, loans joined to customers by customer_id", notes: "The observed rate is 28.09% for the <3L band and 4.58% for 20L+. Denominators are shown because group sizes differ. Do not infer causation from this comparison." },
  { section: "Income band · group size", title: "The 6–10L band contains the most loans", intro: "Counts help show how much data supports each income-band rate.", chartTitle: "Loan count by income band", chartSubtitle: "Counts · ordered from lower to higher income", categories: ["<3L", "3-6L", "6-10L", "10-20L", "20L+"], values: [1449, 2075, 2288, 1735, 895], opts: { seriesName: "Loans", numberFormatCode: "#,##0", direction: "column", yAxis: { minimumScale: 0, maximumScale: 2600, title: { text: "Number of loans", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Largest group: 6–10L · 2,288 loans", "Smallest group: 20L+ · 895 loans", "The lowest rate is in the 20L+ group, which also has the smallest denominator."], source: "Source: data/raw/hdfc.db, loans joined to customers by customer_id", notes: "This chart shows denominators for the income-rate comparison. 6–10L has 2,288 loans; 20L+ has 895. Rates should be read with their group sizes." },
  { section: "Late payments · rate", title: "Default rate rises overall as delinquency count increases", intro: "Each point shows the observed rate for loans with that delinquency count.", chartTitle: "Observed default rate by delinquency count", chartSubtitle: "Default rate (%) · there is one dip in the sequence", kind: "line", categories: ["0", "1", "2", "3", "4", "5", "6"], values: [6.71, 12.51, 18.13, 25.25, 34.00, 30.39, 38.49], opts: { marker: true, numberFormatCode: '0.0"%"', xAxis: { title: { text: "Delinquency count", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } }, yAxis: { minimumScale: 0, maximumScale: 45, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["0 late payments: 6.71%", "4 late payments: 34.00%", "5 late payments: 30.39%", "6 late payments: 38.49%", "The overall direction is upward, but not perfectly steady."], source: "Source: data/raw/hdfc.db, loans grouped by delinquency_count", notes: "Default rate generally rises with delinquency count, from 6.71% at zero to 38.49% at six. There is a dip at five: 30.39% versus 34.00% at four. This is not a perfectly monotonic pattern." },
  { section: "Late payments · group size", title: "There are fewer loans at higher delinquency counts", intro: "The number of loans behind each rate changes sharply across the line chart.", chartTitle: "Loan count by delinquency count", chartSubtitle: "Counts · count 5 has the smallest group", categories: ["0", "1", "2", "3", "4", "5", "6"], values: [3367, 2390, 1136, 499, 300, 181, 569], opts: { seriesName: "Loans", numberFormatCode: "#,##0", direction: "column", yAxis: { minimumScale: 0, maximumScale: 3800, title: { text: "Number of loans", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["0 late payments: 3,367 loans", "5 late payments: 181 loans", "6 late payments: 569 loans", "The small count at five is useful context for its dip in observed rate."], source: "Source: data/raw/hdfc.db, loans grouped by delinquency_count", notes: "Group sizes are 3,367; 2,390; 1,136; 499; 300; 181; and 569 for delinquency counts zero through six. Count five is the smallest group." },
  { section: "Customer segment · rate", title: "Student loans show the highest segment rate", intro: "Each bar is the default share among loans linked to that customer segment.", chartTitle: "Observed default rate by customer segment", chartSubtitle: "Default rate (%) · segment rates describe this dataset", categories: ["NRI", "Salaried", "Self-employed", "Senior Citizen", "Student"], values: [12.35, 12.40, 14.19, 14.90, 24.59], opts: { xAxis: { minimumScale: 0, maximumScale: 30, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Highest: Student · 24.59%", "252 defaults from 1,025 loans", "Lowest: NRI · 12.35%", "62 defaults from 502 loans", "This does not explain why an individual loan defaulted."], source: "Source: data/raw/hdfc.db, loans joined to customers by customer_id", notes: "Student segment is 252 / 1,025 = 24.59%. NRI is 62 / 502 = 12.35%. These are historical group comparisons, not individual risk predictions." },
  { section: "Customer segment · group size", title: "Salaried customers form the largest segment", intro: "This count chart adds the group-size context for the segment-rate comparison.", chartTitle: "Loan count by customer segment", chartSubtitle: "Counts · the largest group does not have the highest rate", categories: ["NRI", "Senior Citizen", "Student", "Self-employed", "Salaried"], values: [502, 1027, 1025, 2016, 3872], opts: { seriesName: "Loans", numberFormatCode: "#,##0", xAxis: { minimumScale: 0, maximumScale: 4300, title: { text: "Number of loans", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Largest: Salaried · 3,872 loans", "Student: 1,025 loans", "Student has the highest observed rate, while Salaried has the largest loan count."], source: "Source: data/raw/hdfc.db, loans joined to customers by customer_id", notes: "Salaried is the largest group at 3,872 loans. Student loans total 1,025 and have the highest observed default rate. Rate and count answer different questions." },
  { section: "Across the four comparisons", title: "Income and delinquency show the widest rate ranges", intro: "This final chart compares the highest-to-lowest rate gap within each dashboard dimension.", chartTitle: "Highest-to-lowest observed rate gap", chartSubtitle: "Percentage points · each gap is within one grouping", categories: ["Customer segment", "Loan type", "Income band", "Delinquency count"], values: [12.24, 16.73, 23.51, 31.78], opts: { xAxis: { minimumScale: 0, maximumScale: 36, title: { text: "Rate gap (percentage points)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Income: 28.09% − 4.58% = 23.51 points", "Loan type: 24.82% − 8.09% = 16.73 points", "Delinquency: 38.49% − 6.71% = 31.78 points", "These gaps describe historical groups; they are not causal effects."], source: "Source: data/raw/hdfc.db, grouped default rates", notes: "Gaps are the observed maximum minus minimum within each dimension. Segment gap: 24.59 - 12.35 = 12.24 points. Loan-type: 16.73. Income: 23.51. Delinquency: 31.78. Do not compare these as causal effects." },
];

slides.forEach((spec, index) => makeSlide({ ...spec, page: index + 1 }));
const draftPath = path.join(buildDir, "ten-chart-slides-draft.pptx");
const exported = await PresentationFile.exportPptx(deck);
await exported.save(draftPath);
const python = "C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1216-1161-0_26.1216.1161.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe";
const fontPatch = spawnSync(python, [path.join(buildDir, "patch_chart_workbook_font.py"), draftPath, fontFamily], { encoding: "utf8", maxBuffer: 1024 * 1024 });
if (fontPatch.error || fontPatch.status !== 0) throw new Error(`Could not set embedded chart workbook fonts: ${fontPatch.stderr || fontPatch.error}`);
fs.link = async (source, destination) => fs.copyFile(source, destination, 1);
const validation = await finalizePresentation({
  explicitTotalSlideCount: 10,
  coverOmissionRequestQuote: "only chars explanation",
  workspaceDir,
  candidatePath: draftPath,
  finalPath,
  pythonExecutable: python,
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--cover-role", "none", "--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry"],
  requiredNativeChartOwnerSlides: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
  fontPolicy: { basis: "default" },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "ten-chart-slides-validation.json"),
});
console.log(JSON.stringify({ finalPath, slideCount: deck.slides.items.length, validation }, null, 2));
