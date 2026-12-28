const fs = require('fs');
const file = process.argv[2] || '/tmp/e2e-results5.json';
const data = JSON.parse(fs.readFileSync(file, 'utf8'));

console.log('Total E2E duration (s):', (data.stats.duration / 1000).toFixed(1));
console.log('expected:', data.stats.expected, 'skipped:', data.stats.skipped,
  'unexpected:', data.stats.unexpected, 'flaky:', data.stats.flaky);
console.log('');

const stages = {};
let totalDur = 0;

function walk(node, stageName) {
  if (!node || typeof node !== 'object') return;
  const name = node.file || stageName || node.title || 'OTHER';
  if (node.specs && Array.isArray(node.specs)) {
    for (const sp of node.specs) {
      for (const t of sp.tests || []) {
        for (const r of t.results || []) {
          const dur = r.duration || 0;
          totalDur += dur;
          if (!stages[name]) stages[name] = { dur: 0, pass: 0, fail: 0, skip: 0, browsers: {} };
          stages[name].dur += dur;
          stages[name].browsers[t.projectName] = (stages[name].browsers[t.projectName] || 0) + dur;
          if (r.status === 'passed') stages[name].pass++;
          else if (r.status === 'skipped') stages[name].skip++;
          else stages[name].fail++;
        }
      }
    }
  }
  if (node.suites) {
    const children = Array.isArray(node.suites) ? node.suites : Object.values(node.suites);
    for (const s of children) walk(s, name);
  }
}

walk(data, '');

console.log('=== PER-STAGE DURATION (ms / s) ===');
for (const [k, v] of Object.entries(stages)) {
  console.log(k.padEnd(28) + ' | pass=' + String(v.pass).padEnd(4) + ' fail=' + v.fail +
    ' skip=' + v.skip + ' | ' + String(Math.round(v.dur)).padEnd(7) + ' ms (' +
    (v.dur / 1000).toFixed(2) + ' s)');
}
console.log('');
console.log('Sum of test durations:', Math.round(totalDur), 'ms (', (totalDur / 1000).toFixed(1), 's )');
