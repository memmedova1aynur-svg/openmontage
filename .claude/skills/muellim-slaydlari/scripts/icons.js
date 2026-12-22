// prints every icon name used by a spec (one per line)
const s = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8')); const out = new Set(['Teacher', 'Girl', 'Boy', 'Thinking face', 'Light bulb', 'Party popper', 'Glowing star', 'Sparkles', 'Trophy']);
const add = a => (a || []).forEach(x => x && out.add(x));
add(s.cover.icons); add(s.cover.row); add([s.cover.deco]); add(s.plan.icons); add(s.motivation.scene);
add((s.concept.visual || []).map(v => v[0])); add([s.concept.corner, s.task1.corner, s.task2.corner, s.final.hero]);
add(s.dialog.q.map(q => q[1])); add(s.more.cols.map(c => c[0])); add(s.life.items.map(i => i[0]));
add(s.task1.cards.map(c => c[0])); add(s.task2.cards.map(c => c[0])); add(s.game.scene); add(s.summary.rows.flatMap(r => [r[1], r[2]])); add(s.final.row);
console.log([...out].join('\n'));
