// dreikoerper/werkzeug/atlas-karte.mjs — liegt eine Bahn des Atlas threebodyorbits.com auf einer Fortsetzung der
// Stabilitätskarte? (22.11.2026; die Lücke: atlas-pruefen.mjs prüft nur Funde der Suchmaschine bei festen Massen,
// für die Karte wurde der Atlas bis dahin nur für die Stabilitätsurteile von 2023 benutzt.)
//
//   node werkzeug/atlas-karte.mjs           Atlas-Bahnen mit ungleichen Massen auf unserer Linie (1, 1, m3)
//   node werkzeug/atlas-karte.mjs --alle    auch die mit gleichen Massen (m3 = 1)
//   node werkzeug/atlas-karte.mjs --json    dazu ergebnisse/atlas-karte.json (für karte-bauen.mjs: nur Schlüssel des
//                                           Atlas, Massen und Güte der Treffer, keine fremden Perioden oder Energien)
//
// Liest quelle/atlas/catalogue.json (daten-holen.mjs holt ihn) und die veröffentlichten Tabellen der Karte; das
// Repository dreikoerper-stability-map muss neben diesem liegen (..\dreikoerper-stability-map\daten).
// Vergleich über Größen, die beim Umskalieren von Längen und Massen gleich bleiben:
//     t = T |E|^1.5 / M^2.5          rN = r_min |E| / M^2          (M Gesamtmasse)
// Atlas-Bahn: zwei gleiche Massen, Drehimpuls null, ungleiche / gleiche Masse = m3 in [0.5, 10].
// Unsere Bahn: Polygonzug je Listeneintrag (abwärts umgedreht, 30-Stellen-Probe an der Listenmasse, aufwärts),
// linear interpoliert; erlaubt ist 5 x (linear gegen quadratisch) + 5e-6 relativ (der Atlas gibt E mit sieben
// Stellen), dazu kleinster Abstand auf 15 %. Eichung: die Atlas-Bahnen ohne Quellenangabe bei den Listenmassen
// (die Liste von 2018) müssen wiedergefunden werden, soweit die Karte sie fortgesetzt hat.
// Stand 22.11.2026: Eichung 1314 von 1349 (= 1306 fortgesetzt + 8 auf fremder Fortsetzung); 63 Atlas-Bahnen mit
// ungleichen Massen auf der Linie, 9 Treffer (7 Li, Li & Liao 2021 im bekannten Fenster von I.B-1, 2 Titov 2012 auf
// I.A-1, instabil), g der Treffer 0,18–0,21, bester Nichttreffer g 1,6 mit Abstandsverhältnis 60.

import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { HIER } from "../quellen.mjs";

const KARTE = join(HIER, "..", "dreikoerper-stability-map", "daten");
const ALLE = process.argv.includes("--alle"), JSON_AUS = process.argv.includes("--json");
if (ALLE && JSON_AUS) { console.error("--json nur ohne --alle (die Ergebnisdatei gilt den ungleichen Massen)"); process.exit(2); }
// --atlas <pfad> (22.12.2026): einen anderen Stand des Atlas lesen, etwa einen frisch geholten in einem leeren Ordner,
// ohne den geprüften Stand in quelle\ anzutasten; mit --json nur der geprüfte Stand (die Ergebnisdatei gilt ihm)
const ATLAS = process.argv.includes("--atlas") ? process.argv[process.argv.indexOf("--atlas") + 1] : join(HIER, "quelle", "atlas", "catalogue.json");
if (process.argv.includes("--atlas") && JSON_AUS) { console.error("--atlas nur ohne --json"); process.exit(2); }
const csv = datei => { const z = readFileSync(join(KARTE, datei), "utf8").split(/\r?\n/).filter(x => x && !x.startsWith("#")); const k = z[0].split(","); return z.slice(1).map(l => { const f = l.split(","); const o = {}; k.forEach((n, i) => (o[n] = f[i])); return o; }); };
const energie = (a, b, m3) => (a * a + b * b) * (1 + 2 / m3) - 0.5 - 2 * m3;
const punkt = (m3, a, b, Ts, rmin) => { const M = 2 + m3, E = energie(a, b, m3); return { m3, t: Ts / M ** 2.5, rN: rmin * Math.abs(E) / M ** 2 }; };

// Unsere Fortsetzungen als Polygonzüge
const proben = csv("probes-30digit.csv"), stuecke = csv("stable-pieces.csv");
const start = new Map();
for (const p of proben) { const lm = +p.entry.split("-").pop(); if (Math.abs(+p.m3 - lm) < 1e-12 && p.T_star) start.set(p.entry, punkt(+p.m3, +p.a, +p.b, +p.T_star, +p.r_min)); }
const folgen = new Map();
for (const d of ["continuations-double-I.csv", "continuations-double-II.csv"]) for (const r of csv(d)) {
  if (!folgen.has(r.entry)) folgen.set(r.entry, { down: [], up: [] });
  folgen.get(r.entry)[r.direction === "down" ? "down" : "up"].push(punkt(+r.m3, +r.a, +r.b, +r.T_star, +r.r_min));
}
const zuege = [];
for (const [e, f] of folgen) zuege.push({ e, p: [...f.down.slice().reverse(), ...(start.has(e) ? [start.get(e)] : []), ...f.up] });
for (const [e, s] of start) if (!folgen.has(e)) zuege.push({ e, p: [s] });

// Atlas-Bahnen auf unserer Linie
const A = [];
for (const o of JSON.parse(readFileSync(ATLAS, "utf8")).orbits) {
  const s = o.masses.slice().sort((x, y) => x - y), M = s[0] + s[1] + s[2];
  if (Math.abs(o.L) * Math.sqrt(Math.abs(o.E)) / M ** 2.5 > 1e-6) continue;
  let m3;
  if (Math.abs(s[0] - s[1]) < 1e-9 && Math.abs(s[1] - s[2]) < 1e-9) m3 = 1;
  else if (Math.abs(s[0] - s[1]) < 1e-9) m3 = s[2] / s[0];
  else if (Math.abs(s[1] - s[2]) < 1e-9) m3 = s[0] / s[1];
  else continue;
  if (m3 < 0.5 - 1e-9 || m3 > 10 + 1e-9) continue;
  A.push({ o, m3, t: o.T * Math.abs(o.E) ** 1.5 / M ** 2.5, rN: o.rmin * Math.abs(o.E) / M ** 2, quelle: o.source || "(ohne)" });
}

// Bestes Stück je Fortsetzung: g = Abweichung / erlaubte Abweichung, rq = Abstandsverhältnis
const vergleiche = a => {
  const aus = [];
  for (const z of zuege) {
    const p = z.p;
    for (let i = 0; i < p.length; i++) {
      const j = i + 1 < p.length ? i + 1 : i;
      if (j === i ? Math.abs(p[i].m3 - a.m3) > 1e-12 : (p[i].m3 - a.m3) * (p[j].m3 - a.m3) > 0) continue;
      let t = p[i].t, rN = p[i].rN, fehler = 0;
      if (j !== i && p[j].m3 !== p[i].m3) {
        const w = (a.m3 - p[i].m3) / (p[j].m3 - p[i].m3);
        t = p[i].t + w * (p[j].t - p[i].t); rN = p[i].rN + w * (p[j].rN - p[i].rN);
        const k = i > 0 ? i - 1 : j + 1 < p.length ? j + 1 : -1;
        if (k >= 0) { const [x0, x1, x2] = [p[k], p[i], p[j]]; const L = (x, u, v) => ((a.m3 - u.m3) * (a.m3 - v.m3)) / ((x.m3 - u.m3) * (x.m3 - v.m3)); const q = x0.t * L(x0, x1, x2) + x1.t * L(x1, x0, x2) + x2.t * L(x2, x0, x1); if (Number.isFinite(q)) fehler = Math.abs(q - t); }
      }
      const g = Math.abs(t - a.t) / (5 * fehler + 5e-6 * a.t);
      aus.push({ e: z.e, g, dt: Math.abs(t - a.t) / a.t, rq: rN / a.rN, treffer: g <= 1 && Math.abs(rN / a.rN - 1) <= 0.15 });
    }
  }
  return aus;
};

const LISTE = [0.5, 0.75, 2, 4, 5, 8, 10];
const istListe = a => a.quelle === "(ohne)" && LISTE.some(m => Math.abs(a.m3 - m) < 1e-9);
// Seit dem Atlas vom Dezember 2026 (geholt 22.12.2026) stehen vier Listenbahnen dort mit der halben Periode: die Liste
// von 2018 führt sie zweimal durchlaufen (nach T/2 sind Orte und Geschwindigkeiten wieder die des Anfangs, geprüft am
// 22.12.2026). Wer mit der Listenperiode nicht passt, wird darum auch mit der doppelten Atlas-Periode gesucht und
// eigens gezählt.
const eich = A.filter(istListe), einfach = new Set(eich.filter(a => vergleiche(a).some(x => x.treffer)));
const doppelt = eich.filter(a => !einfach.has(a)).map(a => ({ a, x: vergleiche({ ...a, t: 2 * a.t }).find(x => x.treffer) })).filter(d => d.x);
const eichGefunden = einfach.size + doppelt.length;
console.log(`Eichung: ${eichGefunden} von ${eich.length} Atlas-Bahnen der Liste von 2018 wiedergefunden (möglich: so viele, wie die Karte fortgesetzt hat)` +
  (doppelt.length ? `; davon ${doppelt.length} mit der doppelten Atlas-Periode (in der Liste zweimal durchlaufen: ${doppelt.map(d => d.x.e).join(", ")})` : ""));
const rest = A.filter(a => !istListe(a) && (ALLE || Math.abs(a.m3 - 1) > 1e-9));
// Stand je Familie (candidates.csv): berührt ein Treffer ein stabiles Stück einer Familie mit neuem Befund, das nicht
// schon als bekannt markiert ist? Das Stück reicht bis zu den schließenden instabilen Proben, wo es welche gibt.
const standFamilie = new Map(csv("candidates.csv").map(k => [k.family, k.status]));
let n = 0; const zeilen = [], trefferAus = [];
for (const a of rest) {
  const v = vergleiche(a), tr = v.filter(x => x.treffer);
  const bestes = v.sort((x, y) => x.g - y.g)[0];
  zeilen.push({ a, bestes });
  if (!tr.length) continue;
  n++;
  for (const x of tr) {
    const nah = proben.filter(p => p.entry === x.e && Math.abs(+p.m3 - a.m3) <= 0.02).sort((u, w) => Math.abs(+u.m3 - a.m3) - Math.abs(+w.m3 - a.m3)).slice(0, 3).map(p => `${(+p.m3).toFixed(5)} ${p.verdict}`).join(", ");
    const hier = stuecke.filter(s => s.entry === x.e && (s.unstable_below === "" ? +s.from_m3 : +s.unstable_below) - 1e-12 <= a.m3 && a.m3 <= (s.unstable_above === "" ? +s.to_m3 : +s.unstable_above) + 1e-12);
    const st = hier.map(s => `Stück ${(+s.from_m3).toFixed(4)}–${(+s.to_m3).toFixed(4)} Klasse ${s.class || "-"}${s.known ? ", bekannt" : ""}`).join("; ");
    const neuBeruehrt = hier.some(s => s.candidate_piece === "yes" && !s.known && standFamilie.get(s.family) === "new");
    trefferAus.push({ atlas: a.o.key, quelle: a.quelle, m3: +a.m3.toFixed(6), eintrag: x.e, g: +x.g.toFixed(3), abstandsverhaeltnis: +x.rq.toFixed(4),
      stuecke: hier.map(s => ({ von: +s.from_m3, bis: +s.to_m3, klasse: s.class || null, bekannt: !!s.known, familie: s.family, stand: standFamilie.get(s.family) || null })), neuBeruehrt });
    console.log(`TREFFER ${a.o.key} [${a.quelle}] m3 ${a.m3.toFixed(6)} stab ${a.o.stab} -> ${x.e} | g ${x.g.toFixed(2)} | Abstandsverh. ${x.rq.toFixed(3)} | Proben: ${nah || "-"} | ${st || "kein stabiles Stück hier"}${neuBeruehrt ? " | BERÜHRT EINEN NEUEN BEFUND" : ""}`);
  }
}
console.log(`${n} von ${rest.length} Atlas-Bahnen${ALLE ? "" : " mit ungleichen Massen"} liegen auf einer Fortsetzung der Karte; einen neuen Befund berühren ${new Set(trefferAus.filter(t => t.neuBeruehrt).map(t => t.atlas)).size}`);
console.log("Trennschärfe (beste Übereinstimmung je Atlas-Bahn, ohne Abstandsbedingung), die ersten 14:");
const sortiert = zeilen.filter(z => z.bestes).sort((x, y) => x.bestes.g - y.bestes.g);
for (const { a, bestes } of sortiert.slice(0, 14))
  console.log(`  g ${bestes.g.toExponential(1).padStart(8)}  Abstandsverh. ${bestes.rq.toFixed(3).padStart(8)}  ${a.quelle.padEnd(13)} ${a.o.key.slice(0, 36).padEnd(36)} m3 ${a.m3.toFixed(4)} -> ${bestes.e}`);

if (JSON_AUS) {
  const istTreffer = z => z.bestes.g <= 1 && Math.abs(z.bestes.rq - 1) <= 0.15;
  const nichtTreffer = sortiert.filter(z => !istTreffer(z));
  const nachQuelle = {}; for (const t of new Map(trefferAus.map(t => [t.atlas, t])).values()) nachQuelle[t.quelle] = (nachQuelle[t.quelle] || 0) + 1;
  const atlasDatei = JSON.parse(readFileSync(ATLAS, "utf8"));
  const aus = {
    zweck: "Atlas threebodyorbits.com gegen alle Fortsetzungen der Stabilitätskarte (werkzeug/atlas-karte.mjs --json). Nur Schlüssel des Atlas, Massen und Güte der Treffer; keine Perioden oder Energien des Atlas.",
    stand: new Date().toLocaleDateString("sv-SE"), atlasStand: atlasDatei.generated ? new Date(atlasDatei.generated * 1000).toISOString().slice(0, 10) : null,
    eichung: { gefunden: eichGefunden, listenbahnen: eich.length, zweimalDurchlaufen: doppelt.map(d => ({ atlas: d.a.o.key, eintrag: d.x.e, m3: +d.a.m3.toFixed(6), kandidat: csv("candidates.csv").some(k => k.entry === d.x.e) })) },
    linie: { ungleich: rest.length, aufFortsetzung: n, nachQuelle, beruehrenNeuenBefund: new Set(trefferAus.filter(t => t.neuBeruehrt).map(t => t.atlas)).size },
    trennschaerfe: { trefferGMax: +Math.max(...trefferAus.map(t => t.g)).toFixed(3), nichtTrefferGMin: nichtTreffer.length ? +nichtTreffer[0].bestes.g.toFixed(3) : null, nichtTrefferAbstandsverhaeltnis: nichtTreffer.length ? +nichtTreffer[0].bestes.rq.toFixed(3) : null },
    treffer: trefferAus };
  writeFileSync(join(HIER, "ergebnisse", "atlas-karte.json"), JSON.stringify(aus, null, 1) + "\n");
  console.log(`geschrieben: ergebnisse/atlas-karte.json (${trefferAus.length} Treffer-Zeilen)`);
}
