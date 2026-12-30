import fs from "node:fs/promises";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { pathToFileURL } from "node:url";

const workspaceDir = "C:/Users/midhlaj muhmmd/OneDrive/Desktop/HDFC-Retail-Banking-Analytics-main";
const skillDir = "C:/Users/midhlaj muhmmd/.codex/plugins/cache/openai-primary-runtime/presentations/26.1216.11921/skills/presentations";
const buildDir = path.join(workspaceDir, ".presentation-build");
const outputDir = path.join(workspaceDir, "reports", "presentations");
const finalPath = path.join(outputDir, "HDFC_Credit_Risk_Chart_Explanations_8_Pages.pptx");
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


// 1. Introduction
{
  const slide = deck.slides.add();
  slide.background.fill = C.bg;
  shape(slide, "Intro accent", "rect", 0, 0, 16, 720, C.red);
  header(slide, "Project introduction", "HDFC Credit Risk Dashboard", 1);
  text(slide, "Intro explanation", "This project compares observed loan-default rates across loan types, income bands, delinquency counts, and customer segments.", 72, 190, 1080, 85, 23, C.ink, false);
  footer(slide, 1, "HDFC Retail Banking Analytics");
  slide.speakerNotes.text = "Introduction: the project uses the supplied historical loan data to compare observed default rates across four dashboard charts.";
}

// 2. Loan type chart
makeSlide({ page: 2, section: "Chart 1 of 4", title: "Chart 1: Default rate by loan type", intro: "Observed share of loans marked as default within each loan type.", chartTitle: "Default rate by loan type", chartSubtitle: "Observed default rate (%)", categories: ["Two-Wheeler Loan", "Personal Loan", "Auto Loan", "Education Loan", "Home Loan"], values: [8.09, 11.06, 15.16, 16.68, 24.82], opts: { xAxis: { minimumScale: 0, maximumScale: 30, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Home loans have the highest rate (24.82%); two-wheeler loans have the lowest (8.09%)."], source: "Source: data/raw/hdfc.db, loans grouped by loan_type", notes: "Chart 1: default rate by loan type. Home Loan is 24.82%; Two-Wheeler Loan is 8.09%. These are observed rates in the supplied dataset." });

// 3. Loan type group size chart
makeSlide({ page: 3, section: "Chart 1 · Group size", title: "Chart 1 additional view: loan count by type", intro: "This count chart shows the group sizes behind the loan-type rates.", chartTitle: "Loan count by loan type", chartSubtitle: "Number of loans", categories: ["Two-Wheeler Loan", "Education Loan", "Home Loan", "Auto Loan", "Personal Loan"], values: [1212, 1373, 1386, 1649, 2822], opts: { seriesName: "Loans", numberFormatCode: "#,##0", xAxis: { minimumScale: 0, maximumScale: 3200, title: { text: "Number of loans", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Personal Loan has the most loans (2,822); Two-Wheeler Loan has the fewest (1,212)."], source: "Source: data/raw/hdfc.db, loans grouped by loan_type", notes: "Chart 1 additional view: loan count by loan type. Personal Loan has 2,822 records; Two-Wheeler Loan has 1,212." });

// 4. Income chart
makeSlide({ page: 4, section: "Chart 2 of 4", title: "Chart 2: Default rate by income band", intro: "Observed share of loans marked as default in each income band.", chartTitle: "Default rate by income band", chartSubtitle: "Observed default rate (%)", categories: ["20L+", "10-20L", "6-10L", "3-6L", "<3L"], values: [4.58, 7.67, 12.02, 18.17, 28.09], opts: { xAxis: { minimumScale: 0, maximumScale: 35, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["The rate ranges from 28.09% in the <3L band to 4.58% in the 20L+ band."], source: "Source: data/raw/hdfc.db, loans joined to customers by customer_id", notes: "Chart 2: default rate by income band. The highest rate is in the <3L group (28.09%); the lowest is in 20L+ (4.58%). This describes an association in the data." });

// 5. Income group size chart
makeSlide({ page: 5, section: "Chart 2 · Group size", title: "Chart 2 additional view: loan count by income", intro: "This count chart shows the group sizes behind the income-band rates.", chartTitle: "Loan count by income band", chartSubtitle: "Number of loans", categories: ["<3L", "3-6L", "6-10L", "10-20L", "20L+"], values: [1449, 2075, 2288, 1735, 895], opts: { seriesName: "Loans", numberFormatCode: "#,##0", xAxis: { minimumScale: 0, maximumScale: 2600, title: { text: "Number of loans", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["6-10L is the largest group (2,288 loans); 20L+ is the smallest (895)."], source: "Source: data/raw/hdfc.db, loans joined to customers by customer_id", notes: "Chart 2 additional view: loan count by income band. 6-10L contains 2,288 loans; 20L+ contains 895." });

// 6. Delinquency chart
makeSlide({ page: 6, section: "Chart 3 of 4", title: "Chart 3: Default rate by delinquency count", intro: "Observed rate across loans with zero to six late-payment counts.", chartTitle: "Default rate by delinquency count", chartSubtitle: "Observed default rate (%)", kind: "line", categories: ["0", "1", "2", "3", "4", "5", "6"], values: [6.71, 12.51, 18.13, 25.25, 34.00, 30.39, 38.49], opts: { marker: true, xAxis: { title: { text: "Delinquency count", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } }, yAxis: { minimumScale: 0, maximumScale: 45, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["The rate rises overall from 6.71% at zero to 38.49% at six, with a dip at five."], source: "Source: data/raw/hdfc.db, loans grouped by delinquency_count", notes: "Chart 3: default rate by delinquency count. The pattern rises overall, but is not perfectly steady: the rate is 34.00% at four and 30.39% at five." });

// 7. Delinquency group size chart
makeSlide({ page: 7, section: "Chart 3 · Group size", title: "Chart 3 additional view: loan count by late payments", intro: "This count chart shows how many loans sit behind each delinquency rate.", chartTitle: "Loan count by delinquency count", chartSubtitle: "Number of loans at each late-payment count", categories: ["0", "1", "2", "3", "4", "5", "6"], values: [3367, 2390, 1136, 499, 300, 181, 569], opts: { seriesName: "Loans", numberFormatCode: "#,##0", xAxis: { minimumScale: 0, maximumScale: 3800, title: { text: "Number of loans", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Count 5 has the fewest loans (181), which is context for its rate dip."], source: "Source: data/raw/hdfc.db, loans grouped by delinquency_count", notes: "Chart 3 additional view: loan count by delinquency count. The count is 181 at five late payments, the smallest group in this chart." });

// 8. Customer segment chart
makeSlide({ page: 8, section: "Chart 4 of 4", title: "Chart 4: Default rate by customer segment", intro: "Observed share of loans marked as default in each customer segment.", chartTitle: "Default rate by customer segment", chartSubtitle: "Observed default rate (%)", categories: ["NRI", "Salaried", "Self-employed", "Senior Citizen", "Student"], values: [12.35, 12.40, 14.19, 14.90, 24.59], opts: { xAxis: { minimumScale: 0, maximumScale: 30, title: { text: "Default rate (%)", textStyle: { typeface: fontFamily, fontSize: "11pt", fill: C.muted } } } }, callouts: ["Students have the highest rate (24.59%); NRI customers have the lowest (12.35%)."], source: "Source: data/raw/hdfc.db, loans joined to customers by customer_id", notes: "Chart 4: default rate by customer segment. Student is 24.59%; NRI is 12.35%. These rates describe the project dataset." });

const draftPath = path.join(buildDir, "eight-chart-explanations-draft.pptx");
const exported = await PresentationFile.exportPptx(deck);
await exported.save(draftPath);
const python = "C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1216-1161-0_26.1216.1161.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe";
const fontPatch = spawnSync(python, [path.join(buildDir, "patch_chart_workbook_font.py"), draftPath, fontFamily], { encoding: "utf8", maxBuffer: 1024 * 1024 });
if (fontPatch.error || fontPatch.status !== 0) throw new Error(`Could not set embedded chart workbook fonts: ${fontPatch.stderr || fontPatch.error}`);
fs.link = async (source, destination) => fs.copyFile(source, destination, 1);
const validation = await finalizePresentation({
  explicitTotalSlideCount: 8,
  
  workspaceDir,
  candidatePath: draftPath,
  finalPath,
  pythonExecutable: python,
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--cover-role", "cover", "--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry"],
  requiredNativeChartOwnerSlides: [2, 3, 4, 5, 6, 7, 8],
  fontPolicy: { basis: "default" },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, "eight-chart-explanations-validation.json"),
});
console.log(JSON.stringify({ finalPath, slideCount: deck.slides.items.length, validation }, null, 2));
