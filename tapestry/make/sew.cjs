// Step 1: sews the pictures with the portfolio's own embroidery kit and saves them as transparent layers.
// Usage: serve a checkout of Aya04LA.github.io on a port, then: node sew.cjs http://localhost:PORT layers.json
const { chromium } = require('playwright'), fs = require('fs');
const [, , SITE, OUT] = process.argv;

(async () => {
  const browser = await chromium.launch(), page = await browser.newPage();
  page.on('pageerror', (e) => { throw e; });
  // The dog and the bird are private to the portfolio's file, so export them on the way in.
  await page.route('**/js/scenes.js', async (r) => { const a = await r.fetch(); await r.fulfill({ response: a, body: `${await a.text()}\nexport { dog, bird };` }); });
  await page.goto(`${SITE}/README.md`);
  await page.setContent(`<link rel="stylesheet" href="${SITE}/site.css"><p style="font:700 40px Texturina">Aya Laajoul</p>`);
  await page.evaluate(() => document.fonts.load('700 40px Texturina', 'Aya Laajoul'));
  const layers = await page.evaluate(async (site) => {
    const { Cloth, WOOL: W, oval } = await import(`${site}/js/stitch.js`), { STORY, dog, bird } = await import(`${site}/js/scenes.js`), { RIDES } = await import(`${site}/js/rides.js`);
    const out = {}, scene = (id) => { const c = new Cloth(); STORY.find((s) => s.id === id).draw(c); return c.jobs; };
    // Draws jobs into the window [x, y, w, h] (in threads) at `k` pixels per thread, trimmed to what was sewn.
    const save = (name, jobs, [x, y, w, h], k, q = 0.8) => {
      const c = document.createElement('canvas'); c.width = Math.ceil(w * k); c.height = Math.ceil(h * k);
      const g = c.getContext('2d', { willReadFrequently: true }); g.setTransform(k, 0, 0, k, -x * k, -y * k); for (const j of jobs) { g.save(); j.draw(g); g.restore(); }
      const d = g.getImageData(0, 0, c.width, c.height).data; let a = c.width, b = c.height, e = 0, f = 0;
      for (let i = 3; i < d.length; i += 4) if (d[i]) { const p = (i - 3) / 4, X = p % c.width, Y = (p / c.width) | 0; if (X < a) a = X; if (X > e) e = X; if (Y < b) b = Y; if (Y > f) f = Y; }
      const t = document.createElement('canvas'); t.width = e - a + 1; t.height = f - b + 1; t.getContext('2d').drawImage(c, -a, -b);
      out[name] = { x: x + a / k, y: y + b / k, w: t.width / k, h: t.height / k, src: t.toDataURL('image/webp', q) };
    };
    const inside = ([x, y, X, Y, tall = 0]) => ({ box: b }) => b[3] - b[1] >= tall && b[0] >= x && b[1] >= y && b[2] <= X && b[3] <= Y;

    // Project cards: `moves` are parts that get their own layer, picked by where they are sewn (and a least height), or by several such boxes.
    // 'sky' takes what is sewn before the first piece that reaches the ground.
    const FULL = [-4, 14, 140, 80], CARDS = {
      'job-market': { visitor: [98.5, 40, 135, 92] },
      stego: { seeker: [[16, 30, 53, 92], [44, 36, 67, 58, 12]] },
      raft: { leader: [62, 14, 90, 44], left: [36, 28, 56, 50], right: [72, 28, 96, 50], far1: [10, 34, 34, 56], far2: [96, 34, 122, 56] },
      dispatch: { rider: [54, 20, 135, 92], stars: [4, 36, 34, 54] },
      sunflower: { sun: 'sky' },
      wolf: { moon: [4, 18, 30, 44], wolf: [4, 40, 73, 92] },
      votes: { ballot: [58, 44, 74, 63.5], flag1: [34, 24, 58, 50], flag2: [68, 24, 94, 50] },
      shinobi: { scales: [60, 40, 92, 60] },
      fog: { breath: [28, 44, 51, 60], heart: [61, 40, 89, 67] },
      vibeaudit: { lens: [68, 34, 101, 74, 35], key: [76, 34, 92, 69] },
      bankruptcy: { tower: [95, 30, 126, 90] },
      meteo: { bird: [46, 28, 72, 54], cloud: [66, 28, 118, 53] },
    };
    for (const [id, moves] of Object.entries(CARDS)) {
      const jobs = scene(id), left = new Set(jobs);
      for (const [n, b] of Object.entries(moves)) { const ground = jobs.findIndex((j) => j.box[3] > 80), m = b === 'sky' ? jobs.slice(0, ground) : jobs.filter((j) => left.has(j) && [b].flat(b[0].length ? 1 : 0).some((r) => inside(r)(j))); m.forEach((j) => left.delete(j)); if (!m.length) throw new Error(`${id}: nothing in ${n}`); save(`${id}/${n}`, m, FULL, 6); }
      save(`${id}/base`, [...left], FULL, 6);
    }

    // The road behind the rider, joined end to start.
    const ROAD = ['dcm', 'job-market', 'stego', 'raft', 'sunflower', 'dispatch', 'canvas'], road = new Cloth();
    ROAD.forEach((id, i) => road.place(i * 150 + 9, 0, 1, false, () => STORY.find((s) => s.id === id).draw(road)));
    save('road', road.jobs, [0, 20, ROAD.length * 150, 70], 4, 0.72); out.roadLength = ROAD.length * 150;

    // The rider, in pieces, and one full stride.
    const ride = RIDES.horse; for (const p of ride.parts()) { const c = new Cloth(); p.draw(c); const [x, y, s] = p.box; save(`ride/${p.name}`, c.jobs, [x, y, s, s], 6); }
    out.stride = Array.from({ length: 17 }, (_, i) => ride.pose({ step: i / 16 * 2 * Math.PI, pace: 0.8 }).map(([n, t]) => [n, [...t.m, ...t.b].map((v) => +v.toFixed(3))]));
    { const c = new Cloth(); dog(c, 0, 1, false, W.gold); save('dog', c.jobs, [-30, 50, 60, 45], 5); }
    { const c = new Cloth(); bird(c, 0, 0, 1); save('bird', c.jobs, [-20, -20, 40, 40], 5); }
    // Edging: diamonds and birds, repeating every 288 threads.
    const edge = new Cloth(); for (let i = -1; i < 26; i++) { const x = i * 12 + 6, k = [W.blue, W.green, W.orange, W.rose][((i % 4) + 4) % 4]; edge.fill(k, [[x - 4.4, 8], [x, 4.4], [x + 4.4, 8], [x, 11.6]], 0.6, W.night, 0.5); edge.fill(W.ivory, oval(x, 8, 1.1), 0, null); }
    for (const y of [2, 14]) edge.stem(W.gold, [[-20, y], [320, y]], 1.2); save('edge', edge.jobs, [0, 0, 288, 16], 5, 0.75);
    // The name
    for (const [n, k] of [['Aya', W.ivory], ['Laajoul', W.gold]]) { const c = new Cloth(); c.words(n, 100, 40, 33, k, { font: 'Texturina' }); save(`name/${n}`, c.jobs, [0, 0, 200, 60], 7, 0.86); }
    return out;
  }, SITE);
  fs.writeFileSync(OUT, JSON.stringify(layers)); for (const [k, v] of Object.entries(layers)) if (v.src) console.log(k.padEnd(22), Math.round(v.src.length / 1024) + ' kB', v.x.toFixed(1), v.y.toFixed(1), v.w.toFixed(1), v.h.toFixed(1));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
