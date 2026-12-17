// Run from the repository with Node 22+ and locally installed Windows Edge.
// This drives an isolated headless browser against the same file the launcher opens.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtemp, readFile, realpath, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, basename } from 'node:path';
import { once } from 'node:events';
import { setTimeout as pause } from 'node:timers/promises';

const temporaryDirectory = await realpath(tmpdir());
const profile = await mkdtemp(join(temporaryDirectory, 'fansense-review-'));
const executable = process.env.FANSENSE_REVIEW_BROWSER ||
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const browser = spawn(executable, ['--headless=new', '--no-first-run', '--disable-background-networking',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const exited = new Promise((resolve) => {
  browser.on('exit', resolve);
  browser.on('error', resolve);
});
let socket;

try {
  let port;
  for (let attempt = 0; attempt < 75 && !port; attempt += 1) {
    if (!browser.pid || browser.exitCode !== null) throw new Error('Headless browser failed to start');
    try {
      port = (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0];
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      await pause(200);
    }
  }
  assert.ok(port, 'Debug port was not opened');
  const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket = new WebSocket(pages.find((page) => page.type === 'page').webSocketDebuggerUrl);
  await once(socket, 'open');
  let id = 0;
  const pending = new Map();
  const external = [];
  const runtimeErrors = [];
  socket.addEventListener('message', ({ data }) => {
    const message = JSON.parse(data);
    if (message.method === 'Network.requestWillBeSent' && /^https?:/.test(message.params.request.url)) {
      external.push(message.params.request.url);
    }
    if (message.method === 'Runtime.exceptionThrown') runtimeErrors.push(message.params.exceptionDetails.text);
    if (!pending.has(message.id)) return;
    const { resolve, reject } = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) reject(new Error(message.error.message));
    else resolve(message.result);
  });
  function command(method, params = {}) {
    return new Promise((resolve, reject) => {
      id += 1;
      pending.set(id, { resolve, reject });
      socket.send(JSON.stringify({ id, method, params }));
    });
  }
  async function page(expression) {
    const result = await command('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
    return result.result.value;
  }
  async function ready(expression) {
    for (let attempt = 0; attempt < 40; attempt += 1) {
      if (await page(expression)) return;
      await pause(75);
    }
    throw new Error(`Browser view did not become ready: ${expression}`);
  }
  async function screenshot(name) {
    const destination = process.env.FANSENSE_REVIEW_SCREENSHOTS;
    if (!destination) return;
    const { data } = await command('Page.captureScreenshot', { format: 'png' });
    await writeFile(join(destination, `${name}.png`), Buffer.from(data, 'base64'));
  }
  const get = (expression) => page(`(() => { const by = id => document.getElementById(id); ${expression} })()`);
  const click = (selector) => page(`document.querySelector(${JSON.stringify(selector)}).click()`);
  const change = (id, value, event = 'change') => get(`const element = by(${JSON.stringify(id)});
    element.value = ${JSON.stringify(value)}; element.dispatchEvent(new Event(${JSON.stringify(event)}));`);
  const matrix = () => get('return ["tp", "fp", "fn", "tn"].map(id => Number(by(id).textContent));');

  await command('Page.enable');
  await command('Network.enable');
  await command('Runtime.enable');
  await command('Emulation.setDeviceMetricsOverride', {
    width: 1366, height: 768, deviceScaleFactor: 1, mobile: false,
  });
  await command('Network.emulateNetworkConditions', { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
  await command('Page.navigate', { url: new URL('./dashboard/index.html', import.meta.url).href });
  await ready('document.getElementById("headline-grid")?.children.length === 3');
  assert.equal(await get('return by("inventory").textContent.startsWith("400 trials")'), true);
  await screenshot('overview');
  const projectorLayout = await get('return { inventoryBottom: by("inventory").getBoundingClientRect().bottom, viewportHeight: innerHeight }');
  assert.ok(projectorLayout.inventoryBottom < projectorLayout.viewportHeight, JSON.stringify(projectorLayout));

  await click('#open-example');
  await ready('!document.getElementById("recordings").hidden');
  assert.equal(await get('return by("outcome").textContent'), 'Fall caught');
  assert.equal(await get('return by("recording").options.length'), 400);
  assert.equal(await get('return ["amplitude-chart", "motion-chart"].every(id => by(id).width > 400 && by(id).height > 100)'), true);
  assert.match(await get('return by("crop-text").textContent'), /Packets \d+–\d+ · Peak at/);
  await screenshot('recordings');

  for (const [index, outcome] of ['Fall caught', 'Missed fall', 'Correct non-fall', 'False alarm'].entries()) {
    await click(`#examples button:nth-child(${index + 1})`);
    assert.equal(await get('return by("outcome").textContent'), outcome);
  }
  await change('activity', 'jump');
  await change('fan', 'high');
  assert.equal(await get('return by("recording").options.length'), 20);
  assert.equal(await get('return by("original-label").textContent'), 'Jump');
  assert.match(await get('return by("recording-id").textContent'), /jump.*fan_high/);
  const nextRecording = await get('return by("recording").options[1].value');
  await change('recording', nextRecording);
  assert.equal(await get('return by("recording-id").textContent'), nextRecording);
  await change('packet', '100', 'input');
  assert.match(await get('return by("packet-value").textContent'), /^100 \/ /);
  await click('#play');
  await ready('Number(document.getElementById("packet").value) > 100');
  await click('#play');
  assert.match(await get('return by("play").textContent'), /Play recording/);

  // Open one seen-test recording and confirm that both saved model scores are selectable.
  await change('activity', '');
  await change('fan', '');
  const seenRecording = await page('window.FanSenseDemo.recordings.find(row => "seen" in row.scores).id');
  await change('recording', seenRecording);
  assert.equal(await get('return by("score-source").options.length'), 2);
  await change('score-source', 'seen');
  assert.equal(await get('return by("recorded-threshold").textContent'), '0.169264592');

  await click('nav a[href="#evaluation"]');
  await ready('!document.getElementById("evaluation").hidden');
  assert.equal(await page('scrollY'), 0, 'Dashboard navigation keeps the view header on screen');
  assert.deepEqual(await matrix(), [47, 50, 13, 190]);
  await change('fold', 'Kowshik');
  assert.deepEqual(await matrix(), [13, 17, 7, 63]);
  await change('split', 'holdout');
  assert.deepEqual(await matrix(), [0, 1, 20, 79]);
  assert.match(await get('return by("metric-grid").textContent'), /49\.4%Balanced accuracy/);
  await screenshot('holdout');

  await change('split', 'seen');
  assert.deepEqual(await matrix(), [12, 7, 3, 53]);
  assert.match(await get('return by("metric-grid").textContent'), /86\.7%Raw accuracy84\.2%Balanced accuracy0\.818Average precision/);
  assert.match(await get('return by("baseline").textContent'), /80\.0% accuracy · 50\.0% balanced accuracy/);
  await screenshot('seen');
  await change('threshold', '0', 'input');
  assert.deepEqual(await matrix(), [15, 60, 0, 0]);
  assert.match(await get('return by("operating-state").textContent'), /^Exploratory/);
  await change('threshold', '1', 'input');
  assert.deepEqual(await matrix(), [0, 0, 15, 60]);
  await click('#reset-threshold');
  assert.deepEqual(await matrix(), [12, 7, 3, 53]);
  assert.match(await get('return by("operating-state").textContent'), /^Recorded operating point/);

  await click('nav a[href="#overview"]');
  await click('[data-split-link="holdout"]');
  assert.deepEqual(await matrix(), [0, 1, 20, 79]);
  await page('history.back()');
  await ready('!document.getElementById("overview").hidden');

  await click('nav a[href="#evaluation"]');
  await command('Emulation.setDeviceMetricsOverride', { width: 700, height: 800, deviceScaleFactor: 1, mobile: false });
  assert.equal(await page('document.documentElement.scrollWidth <= innerWidth'), true);
  assert.deepEqual(runtimeErrors, []);
  assert.deepEqual(external, []);
  console.log('PASS: offline file launch, overview layout, 400 records, all example outcomes, filters, plots, playback, score source, three splits, one fold, baseline, threshold extremes and reset, narrow layout, no HTTP(S) requests.');
} finally {
  if (socket) socket.close();
  browser.kill();
  await exited;
  const resolvedProfile = await realpath(profile);
  if (dirname(resolvedProfile) === temporaryDirectory && basename(resolvedProfile).startsWith('fansense-review-')) {
    await rm(resolvedProfile, { recursive: true, force: true, maxRetries: 4, retryDelay: 150 });
  }
}
