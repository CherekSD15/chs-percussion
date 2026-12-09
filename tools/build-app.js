// Rebuilds the app (index.html, cal/*.ics, sw.js version) from the claude.ai season page.  node build-app.js <page.html> <app-folder>
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const [PAGE, APP] = process.argv.slice(2);
const HEAD = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="Columbus High School percussion: Solo & Ensemble 2026–27 season.">
<meta name="theme-color" content="#1c1c1c">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="apple-mobile-web-app-title" content="CHS Percussion">
`;
const TAIL = `
<script>
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
}
</script>
</body>
</html>
`;
let body = fs.readFileSync(PAGE, 'utf8').replace('<meta name="claude:viewport-fit-sides" content="cover">\n', '');
body = body.replace(/<script type="application\/json" id="cp-src">[\s\S]*?<\/script>\n?/, '');
// Lesson notes about named students stay on the season page only: the app is public.
if (!/const NOTES=\{[\s\S]*?\};\n/.test(body)) throw new Error('build-app: lesson notes (const NOTES=...) not found; stopping so none reach the public app');
body = body.replace(/const NOTES=\{[\s\S]*?\};\n/, 'const NOTES={};\n');
const i = body.indexOf('<style>'), j = body.indexOf('</style>', i) + '</style>'.length;
fs.writeFileSync(path.join(APP, 'index.html'), HEAD + body.slice(0, j) + '\n</head>\n<body>\n' + body.slice(j) + TAIL);
const VTZ = `BEGIN:VTIMEZONE
TZID:America/Chicago
BEGIN:DAYLIGHT
TZOFFSETFROM:-0600
TZOFFSETTO:-0500
TZNAME:CDT
DTSTART:19700308T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:-0500
TZOFFSETTO:-0600
TZNAME:CST
DTSTART:19701101T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
END:VTIMEZONE`;
const esc = t => String(t).replace(/\\/g, '\\\\').replace(/;/g, '\;').replace(/,/g, '\\,').replace(/\n/g, '\\n');
const fold = l => { const out = []; let s = l; while (Buffer.byteLength(s) > 73) { let k = 73; while (Buffer.byteLength(s.slice(0, k)) > 73) k--; out.push(s.slice(0, k)); s = ' ' + s.slice(k); } out.push(s); return out.join('\r\n'); };
const pad = n => String(n).padStart(2, '0');
const ymd = d => `${d.y}${pad(d.m + 1)}${pad(d.d)}`;
const hm = t => { let [h, m] = t.split(':').map(Number); if (h < 12) h += 12; return `${pad(h)}${pad(m)}00`; };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + path.resolve(PAGE)); await p.waitForTimeout(300);
  const data = await p.evaluate(() => {
    const { nights, ENS, LEVELS, ALL, mineIn } = window.CP;
    const flat = n => ({ y: n.d.getFullYear(), m: n.d.getMonth(), d: n.d.getDate(), k: n.k, name: n.name, sat: !!n.sat });
    const ei = n => ENS.findIndex(d => d.getTime() === n.d.getTime());
    const per = who => nights.filter(n => n.k !== 'B').map(n => ({ ...flat(n), goal: ei(n) >= 0 ? LEVELS[ei(n)][0] : '', slots: who ? mineIn(n, who) : n.slots })).filter(n => n.slots.length);
    const out = { everyone: per('') };
    ALL.forEach(w => out[w.toLowerCase()] = per(w));
    return out;
  });
  await b.close();
  fs.mkdirSync(path.join(APP, 'cal'), { recursive: true });
  const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '');
  for (const [slug, list] of Object.entries(data)) {
    const who = slug === 'everyone' ? 'Columbus Percussion' : `Columbus Percussion (${slug[0].toUpperCase() + slug.slice(1)})`;
    const L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Columbus Percussion//Solo and Ensemble 2026-27//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', `X-WR-CALNAME:${esc(who)}`, 'X-WR-TIMEZONE:America/Chicago', 'REFRESH-INTERVAL;VALUE=DURATION:PT12H', 'X-PUBLISHED-TTL:PT12H', VTZ];
    for (const n of list) {
      const timed = n.slots.filter(s => /\d:\d\d/.test(s.t));
      const title = { E: n.name === 'S&E kickoff' ? 'S&E kickoff: Percussion Ensemble' : 'Percussion Ensemble', L: 'S&E lesson', D: 'S&E dress rehearsal (required)', F: n.name, S: n.name.includes('dress') ? 'State dress rehearsal (required if you advance)' : 'State prep (if you advance)' }[n.k] || n.name;
      const desc = n.slots.map(s => `${s.t === 'Saturday' ? 'All day' : s.t}: ${s.all ? s.what : (s.what === 'Lesson' ? (slug === 'everyone' ? s.who + ' lesson' : 'Your lesson') : s.what)}`).join('\n') + (n.goal ? `\nStarry Night goal: ${n.goal.replace('To ', 'to ')}` : '');
      L.push('BEGIN:VEVENT', `UID:${ymd(n)}-${n.k}-${slug}@columbus-percussion`, `DTSTAMP:${stamp}`);
      if (timed.length && !n.sat) {
        const starts = timed.map(s => hm(s.t.split('–')[0])).sort(), ends = timed.map(s => hm(s.t.split('–')[1])).sort();
        L.push(`DTSTART;TZID=America/Chicago:${ymd(n)}T${starts[0]}`, `DTEND;TZID=America/Chicago:${ymd(n)}T${ends[ends.length - 1]}`);
      } else {
        const nx = new Date(n.y, n.m, n.d + 1);
        L.push(`DTSTART;VALUE=DATE:${ymd(n)}`, `DTEND;VALUE=DATE:${ymd({ y: nx.getFullYear(), m: nx.getMonth(), d: nx.getDate() })}`);
      }
      L.push(`SUMMARY:${esc('🥁 ' + title)}`, `DESCRIPTION:${esc(desc)}`, 'LOCATION:Columbus High School');
      const alarms = timed.length && !n.sat ? [['-P1D', 'Tomorrow'], ['-PT2H', 'In 2 hours']] : [['-PT6H', 'Tomorrow']];
      for (const [trig, when] of alarms) L.push('BEGIN:VALARM', 'ACTION:DISPLAY', `TRIGGER:${trig}`, `DESCRIPTION:${esc(when + ': ' + title)}`, 'END:VALARM');
      L.push('END:VEVENT');
    }
    L.push('END:VCALENDAR');
    fs.writeFileSync(path.join(APP, 'cal', slug + '.ics'), L.map(fold).join('\r\n') + '\r\n');
  }
  console.log('calendars:', Object.entries(data).map(([k, v]) => `${k} ${v.length}`).join(', '));
  const swp = path.join(APP, 'sw.js'); let sw = fs.readFileSync(swp, 'utf8');
  sw = sw.replace(/const VERSION = '[^']*';/, `const VERSION = 'cp-${stamp}';`);
  fs.writeFileSync(swp, sw);
  console.log('built', APP);
})();
