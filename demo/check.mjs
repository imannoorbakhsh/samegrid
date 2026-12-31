// Tests demo/ in real browsers: the example, an upload, and that the upload stays local.
//
//   npm install playwright@1.66.1 && npx playwright install chromium firefox
//   uv run --extra app python demo/expected.py expected          (what the local app says)
//   node demo/check.mjs http://localhost:8000/demo/ expected [chromium|firefox ...]
//
// All traffic goes through a small proxy in this script. It counts the bytes that leave the
// computer, also those of web workers, which a page cannot hide.
import fs from "node:fs";
import http from "node:http";
import net from "node:net";
import path from "node:path";
import * as playwright from "playwright";

const [url, folder, ...names] = process.argv.slice(2);
const expected = JSON.parse(fs.readFileSync(path.join(folder, "expected.json"), "utf8"));

function startProxy() {
  const sent = {}; // bytes to each host
  const add = (host, n) => { sent[host] = (sent[host] ?? 0) + n; };
  const server = http.createServer((req, res) => {
    const to = new URL(req.url);
    add(to.host, req.url.length);
    const out = http.request(to, { method: req.method, headers: req.headers }, (r) => {
      res.writeHead(r.statusCode, r.headers);
      r.pipe(res);
    });
    out.on("error", () => res.destroy());
    req.on("data", (d) => add(to.host, d.length));
    req.pipe(out);
  });
  server.on("connect", (req, client, head) => {
    const [host, port] = req.url.split(":");
    const up = net.connect(Number(port), host, () => {
      client.write("HTTP/1.1 200 OK\r\n\r\n");
      up.write(head);
      client.on("data", (d) => { add(host, d.length); up.write(d); });
      up.pipe(client);
    });
    up.on("error", () => client.destroy());
    client.on("error", () => up.destroy());
    client.on("close", () => up.destroy());
  });
  return new Promise((ok) => server.listen(0, "127.0.0.1", () => ok({ server, sent })));
}

const total = (sent) => Object.values(sent).reduce((a, b) => a + b, 0);

async function result(page, samples) {
  // The three numbers and the text of the design check, once the page has settled on a result.
  await page.waitForFunction((want) => {
    const m = [...document.querySelectorAll('[data-testid="stMetricValue"]')];
    return m.length === 3 && m[2].innerText.trim() === want &&
      !document.querySelector('[data-testid="stStatusWidget"]') &&
      document.querySelector('[data-testid="stImage"] img, [data-testid="stImageContainer"] img');
  }, samples, { timeout: 300000 });
  // Streamlit replaces the parts of the page one after the other, so wait until it is still.
  for (let last = ""; ;) {
    const now = await read(page);
    if (JSON.stringify(now) === last) return now;
    last = JSON.stringify(now);
    await page.waitForTimeout(2000);
  }
}

function read(page) {
  return page.evaluate(() => {
    const m = [...document.querySelectorAll('[data-testid="stMetricValue"]')];
    const text = (e) => e?.innerText.trim() ?? "";
    return { p: text(m[0]), lowest: text(m[1]), samples: text(m[2]),
             design: text(document.querySelector('[data-testid="stText"]')),
             outlined: document.body.innerText.includes("Outlined areas differ") };
  });
}

let failed = false;
function check(name, ok, detail = "") {
  failed ||= !ok;
  console.log(`  ${ok ? "ok  " : "FAIL"} ${name} ${detail}`);
}
function same(name, got, want) {
  for (const key of Object.keys(want)) {
    check(`${name}: ${key}`, got[key] === want[key], key === "design" ? "" : `${got[key]}`);
  }
}

for (const name of names.length ? names : ["chromium", "firefox"]) {
  const { server, sent } = await startProxy();
  const browser = await playwright[name].launch({
    proxy: { server: `http://127.0.0.1:${server.address().port}`, bypass: "" },
    args: name === "chromium" ? ["--proxy-bypass-list=<-loopback>"] : [],
    firefoxUserPrefs: { "network.proxy.allow_hijacking_localhost": true },
  });
  console.log(`${name} ${browser.version()}`);
  const context = await browser.newContext({ viewport: { width: 1200, height: 1300 } });
  const page = await context.newPage();
  const requests = [];
  context.on("request", (r) => requests.push({ method: r.method(), url: r.url(), body: r.postData() ?? "" }));
  page.on("pageerror", (e) => console.log("  page error:", e.message.slice(0, 200)));

  let start = Date.now();
  await page.goto(url);
  same("example", await result(page, expected.example.samples), expected.example);
  console.log(`  first visit: ${((Date.now() - start) / 1000).toFixed(1)} s until the result`);
  await page.screenshot({ path: path.join(folder, `${name}.png`), fullPage: true });
  const note = await page.locator("#note").boundingBox();
  const top = await page.locator("h1").first().boundingBox();
  check("the note above the app is visible", note.height > 20 && top.y >= note.y + note.height);
  start = Date.now();
  await page.reload();
  await result(page, expected.example.samples);
  console.log(`  second visit: ${((Date.now() - start) / 1000).toFixed(1)} s`);

  // The upload, with the network on. Every request and every byte is counted.
  await page.waitForTimeout(5000);
  const before = requests.length, bytes = total(sent), hosts = { ...sent };
  await page.setInputFiles('input[type="file"]', path.join(folder, "upload.csv"));
  same("upload", await result(page, expected.upload.samples), expected.upload);
  await page.waitForTimeout(5000);
  const size = fs.statSync(path.join(folder, "upload.csv")).size;
  const later = requests.slice(before), left = total(sent) - bytes;
  console.log(`  after the upload of ${size} bytes: ${later.length} requests, ${left} bytes sent`);
  for (const r of later) console.log(`    ${r.method} ${r.url.slice(0, 120)} body ${r.body.length}`);
  for (const [h, n] of Object.entries(sent)) if (n > (hosts[h] ?? 0)) console.log(`    ${h}: ${n - (hosts[h] ?? 0)}`);
  check("no request holds the uploaded data", !requests.some((r) => (r.url + r.body).includes(expected.marker)));
  check("far fewer bytes left than the file has", left < size / 20);
  check("only GET requests", requests.every((r) => r.method === "GET"));

  // Does the counter work? Send the same number of bytes on purpose, from a second page.
  const other = await context.newPage(), mark = total(sent);
  await other.goto(new URL("../", url).href);
  await other.evaluate((n) => fetch("/", { method: "POST", body: "x".repeat(n) }).catch(() => {}), size);
  await other.waitForTimeout(1000);
  check("the counter sees a real upload", total(sent) - mark >= size, `${total(sent) - mark} bytes`);
  await other.close();

  // Two more uploads without any network at all.
  await context.setOffline(true);
  server.close();
  await page.setInputFiles('input[type="file"]', path.join(folder, "example.csv"));
  same("upload without network", await result(page, expected.example.samples), expected.example);
  await page.setInputFiles('input[type="file"]', path.join(folder, "upload.csv"));
  same("again without network", await result(page, expected.upload.samples), expected.upload);
  await browser.close();
}
process.exit(failed ? 1 : 0);
