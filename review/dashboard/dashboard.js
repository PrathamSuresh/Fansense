"use strict";

const $ = (id) => document.getElementById(id);
const views = ["overview", "recordings", "evaluation"];
// Display order follows the story: familiar people, then a new person without and with fan-off data.
const ORDER = ["seen", "dev", "holdout", "nb31cross", "nb31"];
const titles = {
  seen: "Familiar people, new recordings",
  dev: "New person, three-person rotation",
  holdout: "New person: Pratham",
  nb31cross: "New person, fan-off scaling",
  nb31: "New person, fan-off calibration",
};
const cardTitles = {
  seen: "New recordings of people it trained on",
  dev: "Kowshik, Prady and Vaseem in turn",
  holdout: "Pratham, trained on the other three",
  nb31cross: "Fan-off scaling, no labels",
  nb31: "With fan-off calibration",
};
const groups = { seen: "Familiar people", dev: "New person", holdout: "New person", nb31cross: "New person", nb31: "New person" };
const sources = {
  seen: "Kowshik · review/seen_split.py",
  dev: "Kowshik · notebook 28f",
  holdout: "Kowshik · notebook 28g",
  nb31cross: "Pratham · notebook 31",
  nb31: "Pratham · notebook 31",
};
const descriptions = {
  dev: "Kowshik, Prady and Vaseem take turns as the new person. Each fold trained on two people and used the third for validation and checkpoint selection. The threshold was chosen across these same development-fold scores.",
  holdout: "The model was refit on all three development participants and evaluated on Pratham at the frozen threshold of the three-person rotation. Pratham had been evaluated in earlier work. The model missed every fall at this operating point.",
  seen: "All three test participants also contributed training data. Five-trial capture blocks stay together. Broader participant sessions overlap across partitions. Pratham stayed out of the experiment.",
  nb31: "Each person in turn is the unseen test person (all four, Pratham included). Training uses the other three people plus the test person's 25 labelled fan-off trials; their fan-on trials are scored. CSI is scaled by each person's own fan-off recording, and a CNN-LSTM and a feature model are averaged 50/50.",
  nb31cross: "No calibration labels. Training uses only the other three people; the test person's unlabelled fan-off recording is used only to scale their CSI. Same fan-on test trials and the same 50/50 fusion as the calibrated split.",
};
const data = window.FanSenseDemo;
const fmt = (value) => `${(100 * value).toFixed(1)}%`;
const ratio = (count, total) => `${count} / ${total}`;
const titleCase = (word) => word.charAt(0).toUpperCase() + word.slice(1);

function node(tag, content, className) {
  const element = document.createElement(tag);
  if (content) element.textContent = content;
  if (className) element.className = className;
  return element;
}

function setOptions(select, choices, selected) {
  select.replaceChildren(...choices.map(([value, label]) => new Option(label, value)));
  if (choices.some(([value]) => value === selected)) select.value = selected;
}

function counts(rows, cutoff) {
  const result = { tp: 0, fp: 0, fn: 0, tn: 0 };
  for (const [actual, score] of rows) {
    const fall = score >= cutoff;
    result[actual ? (fall ? "tp" : "fn") : (fall ? "fp" : "tn")] += 1;
  }
  const { tp, fp, fn, tn } = result;
  const positives = tp + fn;
  const negatives = tn + fp;
  const recall = tp / positives;
  return { ...result, positives, negatives, recall, accuracy: (tp + tn) / rows.length,
           balanced: (recall + tn / negatives) / 2 };
}

function plot(canvas, cut, values, row, options = {}) {
  const { dark = false, cursor = null } = options;
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  if (width < 1 || height < 1) return;
  const scale = window.devicePixelRatio || 1;
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  const g = canvas.getContext("2d");
  g.scale(scale, scale);
  const left = dark ? 1 : 42;
  const right = width - (dark ? 1 : 12);
  const top = 9;
  const bottom = height - (dark ? 13 : 23);
  const numeric = values.filter((value) => value !== null);
  const lo = Math.min(...numeric);
  const hi = Math.max(...numeric);
  const margin = Math.max((hi - lo) * .09, .001);
  const x = (packet) => left + (packet / (values.length - 1)) * (right - left);
  const y = (value) => bottom - ((value - lo + margin) / (hi - lo + 2 * margin)) * (bottom - top);
  g.fillStyle = dark ? "#254559" : "#f7faf9";
  g.fillRect(left, top, right - left, bottom - top);
  g.fillStyle = dark ? "#214f50" : "#d9efe7";
  g.fillRect(x(cut[0]), top, x(cut[1]) - x(cut[0]), bottom - top);

  function line(x1, y1, x2, y2, color, width = 1, dash = []) {
    g.beginPath();
    g.strokeStyle = color;
    g.lineWidth = width;
    g.setLineDash(dash);
    g.moveTo(x1, y1);
    g.lineTo(x2, y2);
    g.stroke();
    g.setLineDash([]);
  }

  g.font = "12px Consolas, monospace";
  g.fillStyle = "#495f69";
  for (let index = 0; index <= 3; index += 1) {
    const level = top + (bottom - top) * index / 3;
    const label = hi + margin - (hi - lo + 2 * margin) * index / 3;
    line(left, level, right, level, dark ? "#446171" : "#d3dfdf");
    if (!dark) g.fillText(label.toFixed(2), 3, level + 4, 34);
  }
  for (let index = 0; index <= 4; index += 1) {
    const packet = Math.round((values.length - 1) * index / 4);
    line(x(packet), top, x(packet), bottom, dark ? "#446171" : "#d3dfdf");
    if (!dark) {
      g.textAlign = index === 0 ? "left" : (index === 4 ? "right" : "center");
      g.fillText(String(packet), x(packet), bottom + 15);
    }
  }
  for (const edge of cut) line(x(edge), top, x(edge), bottom, dark ? "#73b9aa" : "#72a69b");
  line(x(row.peak), top, x(row.peak), bottom, dark ? "#f0ca92" : "#965215", 1.5, [4, 3]);
  g.beginPath();
  g.strokeStyle = dark ? "#a0f0d7" : "#0e6571";
  g.lineWidth = dark ? 1.9 : 1.6;
  let started = false;
  values.forEach((value, packet) => {
    if (value === null) return;
    if (started) g.lineTo(x(packet), y(value));
    else g.moveTo(x(packet), y(value));
    started = true;
  });
  g.stroke();
  if (cursor !== null) line(x(cursor), top, x(cursor), bottom, "#233d79", 1.8);
}

function start(demo) {
  const ordered = [...demo.recordings].sort((a, b) => a.id.localeCompare(b.id));
  const recordings = new Map(ordered.map((row) => [row.id, row]));
  const splitKeys = [...ORDER.filter((key) => key in demo.thresholds),
                     ...Object.keys(demo.thresholds).filter((key) => !ORDER.includes(key))];
  const first = demo.examples[0];
  const firstRow = recordings.get(first.id);
  const choices = [["", "All activities"], ...Object.keys(demo.inventory.activities).map((key) => [key, titleCase(key)])];
  setOptions($("activity"), choices);
  setOptions($("fan"), [["", "All settings"], ...["off", "low", "medium", "high"].map((key) => [key, titleCase(key)])]);
  setOptions($("split"), splitKeys.map((key) => [key, titles[key]]));
  setOptions($("fold"), [["", "All three folds"], ...Object.keys(demo.devFolds).map((name) => [name, name])]);
  $("inventory").textContent = `${ordered.length} trials · ${demo.inventory.participants} participants · five recorded activities (${Object.keys(demo.inventory.activities).join(", ")}) · fan off, low, medium and high`;
  $("preview-recording").textContent = `${firstRow.person.toUpperCase()} · ${firstRow.activity.toUpperCase()} · FAN ${firstRow.fan.toUpperCase()}`;

  // Results at a glance: one card per evaluation, in story order, plus falls caught by fan speed.
  for (const key of splitKeys.filter((candidate) => candidate in titles)) {
    const m = demo.recordedMetrics[key];
    const card = node("a", null, `headline ${key}`);
    card.href = "#evaluation";
    card.dataset.splitLink = key;
    card.append(node("span", groups[key], "tag"), node("p", cardTitles[key]),
                node("strong", `${m.tp} of ${m.tp + m.fn}`), node("span", "falls caught", "unit"),
                node("small", `${fmt(m.balanced_accuracy)} balanced accuracy · ${m.fp} of ${m.fp + m.tn} false alarms`),
                node("span", sources[key], "src"));
    $("headline-grid").append(card);
  }
  if (demo.nb31) {
    const fans = ["low", "medium", "high"];
    const fanCard = node("a", null, "headline fan-card");
    fanCard.href = "#evaluation";
    fanCard.dataset.scroll = "nb31";
    const bars = node("div", null, "fan-bars");
    for (const fan of fans) {
      const share = demo.nb31.fanRecall[fan];
      const track = node("span", null, "track");
      const fill = node("i");
      fill.style.width = `${100 * share}%`;
      track.append(fill);
      const row = node("div", null, "fan-bar");
      row.append(node("span", titleCase(fan), "fan-name"), track, node("b", `${Math.round(100 * share)}%`));
      bars.append(row);
    }
    fanCard.append(node("span", "Ceiling fan", "tag"), node("p", "Falls caught by fan speed"), bars,
                   node("small", `False alarms ${fans.map((fan) => `${Math.round(100 * demo.nb31.fanFalseAlarms[fan])}%`).join(" / ")} · with calibration`),
                   node("span", "Pratham · notebook 31", "src"));
    $("headline-grid").append(fanCard);
  }

  for (const key of splitKeys) {
    const m = demo.recordedMetrics[key];
    const tr = node("tr");
    const splitHeader = node("th", titles[key] || key);
    splitHeader.scope = "row";
    if (sources[key]) splitHeader.append(node("span", sources[key], "src"));
    tr.append(splitHeader, ...[fmt(m.accuracy), fmt(m.balanced_accuracy),
              `${m.average_precision.toFixed(3)}${key === "dev" ? " mean" : ""}`,
              ratio(m.tp, m.tp + m.fn), ratio(m.fp, m.fp + m.tn)].map((value) => node("td", value)));
    $("comparison").append(tr);
  }
  const { priorAP, wholeAP, fallIntervals, verifiedFallIntervals } = demo.diagnostics;
  $("research-note").textContent = `On the development folds, mean AP was ${priorAP.toFixed(3)} with the 28c amplitude crops, ${demo.recordedMetrics.dev.average_precision.toFixed(3)} with 28f mean centering, and ${wholeAP.toFixed(3)} with 28i whole-recording windows. The 28h audit verified physical event timing for ${verifiedFallIntervals} of ${fallIntervals} falls.`;

  let current = firstRow;
  let scoreSource = first.set;
  let frame = null;
  let cursor = null;
  let threshold = demo.thresholds.dev;

  function drawExplorer() {
    const crop = [current.start, current.start + 99];
    plot($("amplitude-chart"), crop, current.radio, current, { cursor });
    plot($("motion-chart"), crop, current.motion, current, { cursor });
  }

  function drawPreview() {
    plot($("preview-chart"), [firstRow.start, firstRow.start + 99], firstRow.radio, firstRow, { dark: true });
  }

  function updatePacket(packet) {
    $("packet").value = packet;
    $("packet-value").textContent = `${packet} / ${current.radio.length - 1}`;
    $("packet").setAttribute("aria-valuetext", `Packet ${packet} of ${current.radio.length - 1}, zero-based`);
  }

  function stopPlayback() {
    if (frame !== null) cancelAnimationFrame(frame);
    frame = null;
    $("play").textContent = "▶ Play recording";
  }

  function selectionChanged() {
    const key = $("score-source").value;
    const score = current.scores[key];
    const cutoff = demo.thresholds[key];
    const predicted = score >= cutoff;
    const correct = predicted === Boolean(current.label);
    $("score").textContent = score.toFixed(5);
    $("original-label").textContent = titleCase(current.activity);
    $("truth").textContent = current.label ? "Fall" : "Non-fall";
    $("decision").textContent = predicted ? "Fall" : "Non-fall";
    $("recorded-threshold").textContent = cutoff.toFixed(9);
    $("decision-result").dataset.error = String(!correct);
    $("outcome").textContent = current.label ? (correct ? "Fall caught" : "Missed fall") :
      (correct ? "Correct non-fall" : "False alarm");
    $("recording-context").textContent = `${current.person} · Fan ${current.fan} · ${current.session} · Trial ${current.trial}`;
    $("score-source-note").textContent = sources[key] ? `Scores from ${sources[key]}` : "";
    for (const button of $("examples").children) {
      button.setAttribute("aria-pressed", String(button.dataset.recording === current.id && button.dataset.set === key));
    }
  }

  function showRecording(row, requestedSource) {
    stopPlayback();
    current = row;
    cursor = null;
    $("packet").max = current.radio.length - 1;
    updatePacket(0);
    const available = Object.keys(current.scores);
    scoreSource = available.includes(requestedSource) ? requestedSource : available[0];
    setOptions($("score-source"), available.map((key) => [key, titles[key]]), scoreSource);
    $("recording-id").textContent = current.id;
    $("crop-text").textContent = `Packets ${row.start}–${row.start + 99} · Peak at ${row.peak} · Zero-based`;
    $("amplitude-chart").setAttribute("aria-label", `Mean CSI amplitude for ${row.id}. Crop packets ${row.start} through ${row.start + 99}.`);
    $("motion-chart").setAttribute("aria-label", `Smoothed motion score for ${row.id}. Peak at packet ${row.peak}.`);
    selectionChanged();
    drawExplorer();
  }

  function applyFilters(example) {
    if (example) {
      $("activity").value = "";
      $("fan").value = "";
    }
    const activity = $("activity").value;
    const fan = $("fan").value;
    const filtered = ordered.filter((row) => (!activity || row.activity === activity) && (!fan || row.fan === fan));
    setOptions($("recording"), filtered.map((row) => [row.id,
      `${row.person} · ${row.activity} · fan ${row.fan} · trial ${row.trial}`]), example?.id || current.id);
    showRecording(recordings.get($("recording").value), example?.set || scoreSource);
  }

  function showExample(example) {
    applyFilters(example);
    goTo("recordings");
  }

  for (const example of demo.examples) {
    const button = node("button", example.title, "button secondary");
    button.type = "button";
    button.dataset.recording = example.id;
    button.dataset.set = example.set;
    button.addEventListener("click", () => showExample(example));
    $("examples").append(button);
  }
  for (const filter of ["activity", "fan"]) $(filter).addEventListener("change", () => applyFilters());
  $("recording").addEventListener("change", () => showRecording(recordings.get($("recording").value), scoreSource));
  $("score-source").addEventListener("change", () => {
    scoreSource = $("score-source").value;
    selectionChanged();
  });
  $("packet").addEventListener("input", (event) => {
    stopPlayback();
    cursor = Number(event.target.value);
    updatePacket(cursor);
    drawExplorer();
  });
  $("play").addEventListener("click", () => {
    if (frame !== null) {
      stopPlayback();
      return;
    }
    const lastPacket = current.radio.length - 1;
    const initial = cursor === null || cursor >= lastPacket ? 0 : cursor;
    const started = performance.now();
    $("play").textContent = "Ⅱ Pause recording";
    function tick(now) {
      cursor = Math.min(lastPacket, initial + Math.max(0, Math.floor((now - started) / 10)));
      updatePacket(cursor);
      drawExplorer();
      if (cursor < lastPacket) frame = requestAnimationFrame(tick);
      else stopPlayback();
    }
    frame = requestAnimationFrame(tick);
  });

  function renderEvaluation() {
    const key = $("split").value;
    const fold = key === "dev" ? $("fold").value : "";
    const recorded = demo.thresholds[key];
    const metrics = fold ? demo.devFolds[fold] : demo.recordedMetrics[key];
    const rows = ordered.filter((row) => key in row.scores && (!fold || row.person === fold));
    const result = counts(rows.map((row) => [row.label, row.scores[key]]), threshold);
    $("fold-control").hidden = key !== "dev";
    $("split-description").textContent = descriptions[key];
    $("split-source").textContent = sources[key] || "";
    if (key === "dev") {
      $("split-counts").textContent = `Per fold: 200 train / 100 development validation and scoring. ${rows.length} saved scores shown.`;
    } else if (key === "holdout") {
      $("split-counts").textContent = "300 refit train / 0 refit validation / 100 Pratham holdout (20 falls, 80 non-falls).";
    } else if (key.startsWith("nb31")) {
      $("split-counts").textContent = `Leave-one-person-out over all four people: ${rows.length} fan-on test trials (${rows.filter((row) => row.label).length} falls), 75 per person. Scores averaged over 3 seeds.`;
    } else {
      const c = demo.seenCounts;
      $("split-counts").textContent = `${c.train.recordings} train / ${c.validation.recordings} validation / ${c.test.recordings} test. Test: ${c.test.falls} falls, ${c.test.nonfalls} non-falls across ${c.test.blocks} capture blocks.`;
    }
    const cards = [[fmt(result.accuracy), "Raw accuracy"], [fmt(result.balanced), "Balanced accuracy"],
      [metrics.average_precision.toFixed(3), key === "dev" && !fold ? "Avg. precision · fold mean" : "Average precision"],
      [fmt(result.recall), "Fall recall"], [ratio(result.tp, result.positives), "Falls caught"],
      [ratio(result.fp, result.negatives), "False alarms"]];
    $("metric-grid").replaceChildren(...cards.map(([value, label]) => {
      const card = node("div", null, "metric");
      card.append(node("strong", value), node("span", label));
      return card;
    }));
    for (const cell of ["tp", "fp", "tn", "fn"]) $(cell).textContent = result[cell];

    const baseline = counts(rows.map((row) => [row.label, 0]), .5);
    $("baseline").textContent = `${fmt(baseline.accuracy)} accuracy · ${fmt(baseline.balanced)} balanced accuracy · ${ratio(0, result.positives)} falls caught · ${ratio(0, result.negatives)} false alarms`;
    $("baseline-ap").textContent = `Constant-score AP ${fmt(result.positives / rows.length)} (fall prevalence in this evaluation).`;
    $("threshold-value").textContent = threshold.toFixed(9);
    const exploratory = threshold !== recorded;
    $("operating-state").textContent = exploratory ?
      `Exploratory · recorded threshold ${recorded.toFixed(9)} · AP stays fixed` : "Recorded operating point · move slider to explore";
    $("reset-threshold").hidden = !exploratory;
  }

  function resetThreshold() {
    threshold = demo.thresholds[$("split").value];
    $("threshold").value = threshold;
    renderEvaluation();
  }

  $("split").addEventListener("change", resetThreshold);
  $("fold").addEventListener("change", resetThreshold);
  $("threshold").addEventListener("input", () => {
    threshold = Number($("threshold").value);
    renderEvaluation();
  });
  $("reset-threshold").addEventListener("click", () => {
    resetThreshold();
    $("threshold").focus();
  });
  function goTo(view) {
    if (location.hash !== `#${view}`) history.pushState(null, "", `#${view}`);
    showView();
  }

  function showView() {
    const requested = location.hash.slice(1);
    const view = views.includes(requested) ? requested : "overview";
    for (const key of views) $(key).hidden = key !== view;
    for (const link of document.querySelectorAll("nav a")) {
      if (link.hash === `#${view}`) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }
    if (view !== "recordings") stopPlayback();
    if (view === "recordings") drawExplorer();
    if (view === "overview") drawPreview();
    window.scrollTo(0, 0);
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const view = link.hash.slice(1);
    if (!views.includes(view)) return;
    event.preventDefault();
    if (link.id === "open-example") {
      showExample(first);
      return;
    }
    if (link.dataset.splitLink) {
      $("split").value = link.dataset.splitLink;
      $("fold").value = "";
      resetThreshold();
    }
    goTo(view);
    if (link.dataset.scroll) $(link.dataset.scroll).scrollIntoView({ block: "start" });
  });
  window.addEventListener("hashchange", showView);
  const chartObserver = new ResizeObserver(() => {
    if (!$("overview").hidden) drawPreview();
    if (!$("recordings").hidden) drawExplorer();
  });
  for (const id of ["preview-chart", "amplitude-chart", "motion-chart"]) chartObserver.observe($(id));
  applyFilters(first);
  resetThreshold();
  showView();
}

if (data) start(data);
else {
  for (const view of views) $(view).hidden = true;
  $("load-error").hidden = false;
}
