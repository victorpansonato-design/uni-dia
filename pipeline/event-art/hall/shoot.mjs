// Photographs HTML art with Playwright.
//   node pipeline/event-art/hall/shoot.mjs headers
//   node pipeline/event-art/hall/shoot.mjs hall
//   node pipeline/event-art/hall/shoot.mjs <page.html> <out.png> <width> <height>
import { mkdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";

const root = resolve(import.meta.dirname, "../../..");
const jobs = [];
const plan = JSON.parse(readFileSync(resolve(root, "data/event.plan.json"), "utf8"));
if (process.argv[2] === "headers") {
  const courses = JSON.parse(readFileSync(resolve(import.meta.dirname, "cursos.json"), "utf8"));       // from docs/evento.md
  for (const s of plan.stands) {
    const query = new URLSearchParams({ n: s.number, name: s.name, accent: s.accent.slice(1), courses: courses[s.id].join("|") });
    jobs.push([pathToFileURL(resolve(root, "assets/event/_modelo/header.html")) + "?" + query, `assets/event/${s.id}/header.png`, 2010, 320]);
  }
} else if (process.argv[2] === "hall") {
  const here = name => pathToFileURL(resolve(import.meta.dirname, name + ".html")).href;
  const stands = new URLSearchParams({ plan: JSON.stringify(plan.stands.map(s => [s.number, s.name, s.accent])) });
  jobs.push([here("telao"), "assets/event/hall/telao.png", 2048, 880], [here("portico"), "assets/event/hall/portico.png", 2048, 256],
            [here("guia") + "?" + stands, "assets/event/hall/guia.png", 1100, 2048]);
} else {
  const [page, out, width, height] = process.argv.slice(2);
  jobs.push([pathToFileURL(resolve(root, page)).href, out, +width, +height]);
}
const browser = await chromium.launch({ channel: "msedge", args: ["--allow-file-access-from-files"] });
const page = await browser.newPage();
page.on("console", m => console.log(m.text()));
page.on("pageerror", e => console.log("ERROR", e.message));
for (const [url, out, width, height] of jobs) {
  await page.setViewportSize({ width, height });
  await page.goto(url);
  await page.waitForSelector("body[data-ready]", { timeout: 60000 });
  mkdirSync(dirname(resolve(root, out)), { recursive: true });
  await page.screenshot({ path: resolve(root, out) });
  console.log(out);
}
await browser.close();
