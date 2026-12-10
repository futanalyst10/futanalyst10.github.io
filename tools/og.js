// Renders 1200x630 share images into og/. Called by tools/build.py.
// usage: node tools/og.js <repo root> '<json list of {slug,title,league,date}>'
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");

const root = process.argv[2];
const cards = JSON.parse(process.argv[3]);
const hero = "data:image/jpeg;base64," + fs.readFileSync(path.join(root, "hero.jpg")).toString("base64");
const esc = (s) => String(s || "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const CSS = `
*{box-sizing:border-box}body{margin:0}
.c{width:1200px;height:630px;position:relative;overflow:hidden;background:#0c0b0b;color:#ece7e3;
  font-family:'Hanken Grotesk','Inter Display','Inter',sans-serif}
.bg{position:absolute;inset:0;background:url(${hero}) 70% 35%/cover;filter:grayscale(.6) brightness(.42) contrast(1.08)}
.sh{position:absolute;inset:0;background:linear-gradient(90deg,#0c0b0b 0%,rgba(12,11,11,.92) 45%,rgba(12,11,11,.35) 100%),
  linear-gradient(180deg,rgba(12,11,11,.2) 0%,rgba(12,11,11,0) 50%,rgba(12,11,11,.7) 100%)}
.top{position:absolute;left:64px;right:64px;top:52px;display:flex;justify-content:space-between;align-items:flex-start}
.brand{font-weight:800;font-size:40px;line-height:.9;letter-spacing:-.05em;text-transform:uppercase;color:#c9bab1}
.cap{font-weight:600;font-size:20px;letter-spacing:.08em;text-transform:uppercase}
.mid{position:absolute;left:64px;right:180px;bottom:120px}
h1{margin:14px 0 0;font-weight:800;line-height:.9;letter-spacing:-.05em;text-transform:uppercase}
.foot{position:absolute;left:64px;right:64px;bottom:48px;display:flex;justify-content:space-between;padding-top:18px;border-top:2px solid #2a2725}
`;

function cardHTML(c) {
  if (c.slug === "home") {
    return `<div class="c"><div class="bg" style="filter:grayscale(.45) brightness(.55) contrast(1.08)"></div><div class="sh" style="background:linear-gradient(90deg,rgba(12,11,11,.9) 0%,rgba(12,11,11,.2) 60%)"></div>
      <div class="mid" style="bottom:130px"><div class="cap" style="color:#c9bab1">Decrypting Fútbol</div>
      <h1 style="font-size:132px">Futanalyst10</h1>
      <div class="cap" style="margin-top:24px;font-size:24px;letter-spacing:.06em">Scores · Tables · Transfers · Analysis</div></div>
      <div class="foot"><span class="cap">futanalyst.com</span><span class="cap" style="color:#c9bab1">Europe's top five leagues</span></div></div>`;
  }
  const n = c.title.length;
  const size = n < 22 ? 104 : n < 40 ? 88 : n < 60 ? 72 : 60;
  return `<div class="c"><div class="bg"></div><div class="sh"></div>
    <div class="top"><div class="brand">Futanalyst10</div><div class="cap" style="text-align:right;line-height:1.35">Decrypting Fútbol<br><span style="color:#c9bab1">${esc(c.league)}</span></div></div>
    <div class="mid"><div class="cap" style="color:#c9bab1">New breakdown</div><h1 style="font-size:${size}px">${esc(c.title)}</h1></div>
    <div class="foot"><span class="cap">futanalyst.com</span><span class="cap" style="color:#c9bab1">By Juan Pablo Baquero · ${esc(c.date)}</span></div></div>`;
}

(async () => {
  const b = await chromium.launch();
  const page = await b.newPage({ viewport: { width: 1200, height: 630 } });
  for (const c of cards) {
    await page.setContent(`<!doctype html><meta charset="utf-8"><style>${CSS}</style>${cardHTML(c)}`);
    await page.waitForTimeout(150);
    await page.screenshot({ path: path.join(root, "og", c.slug + ".jpg"), type: "jpeg", quality: 88 });
  }
  await b.close();
})();
