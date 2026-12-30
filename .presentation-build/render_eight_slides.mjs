import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const artifactToolPath = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1216-1161-0_26.1216.1161.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const { FileBlob, PresentationFile } = await import(pathToFileURL(artifactToolPath).href);
const deckPath = 'C:/Users/midhlaj muhmmd/OneDrive/Desktop/HDFC-Retail-Banking-Analytics-main/reports/presentations/HDFC_Credit_Risk_Chart_Explanations_8_Pages.pptx';
const outDir = 'C:/Users/midhlaj muhmmd/OneDrive/Desktop/HDFC-Retail-Banking-Analytics-main/.presentation-build/rendered_eight_slides';
await fs.mkdir(outDir, { recursive: true });
const presentation = await PresentationFile.importPptx(await FileBlob.load(deckPath));
for (const [index, slide] of presentation.slides.items.entries()) {
  const png = await presentation.export({ slide, format: 'png', scale: 1 });
  await fs.writeFile(path.join(outDir, `slide-${String(index + 1).padStart(2,'0')}.png`), new Uint8Array(await png.arrayBuffer()));
}
console.log(`Rendered ${presentation.slides.items.length} slides to ${outDir}`);
