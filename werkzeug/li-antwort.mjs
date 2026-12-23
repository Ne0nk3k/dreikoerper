// dreikoerper/werkzeug/li-antwort.mjs — die Antwort der Autoren des BHH-Katalogs 2020 zu I.B-3-2 in die Daten
// (22.11.2026, für Version 1.1.0 der Stabilitätskarte; Felix: „ja, bereite version 1.1 vor“).
//
//   node werkzeug/li-antwort.mjs --stand offen
//   node werkzeug/li-antwort.mjs --stand nicht-im-katalog --datum 2026-12-03 [--zitieren ja]
//   node werkzeug/li-antwort.mjs --stand im-katalog --datum 2026-12-03 [--von 1.387 --bis 1.621] [--zitieren ja]
//
// Schreibt ergebnisse/bekannte-funde.json. Danach: node werkzeug/pruefe-alles.mjs --schluss, node werkzeug/
// pruefe-pruefer.mjs, node werkzeug/karte-bauen.mjs. Die Klasse und alle Zahlen bestimmt der Lauf, nicht dieses Skript.
//   offen             Stand der Veröffentlichung 1.0.0: Eintrag „art: offen“, I.B-3-2 zählt gesondert, nicht als neu.
//   nicht-im-katalog  „offen“ entfällt: I.B-3-2 zählt wie jede andere Familie (erwartet: neu, Klasse c).
//   im-katalog        „offen“ entfällt, dafür ein bekanntes Stück von … bis (unser m3; in ihrer Normierung
//                     m1 = m2 = m, m3 = 1 entspricht das m3 = 1/m). Wie bei jedem bekannten Stück zählt jedes stabile
//                     Stück der Familie nicht als neu, das den Bereich berührt. Vorgabe: unser ganzes Stück.
// Die Antwort steht unter „antworten“ (Datum, Ergebnis, Bereich, zitieren). Eine private Mitteilung wird nur zitiert,
// wenn der Absender zugestimmt hat: ohne „--zitieren ja“ verweigern karte-bauen.mjs (außer mit --entwurf) und
// oeffentlich-bauen.mjs den Bau. Aus der Mail selbst kommt nichts in die Daten, nur Datum und Ergebnis.

import { readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { HIER } from "../quellen.mjs";

const DATEI = join(HIER, "ergebnisse", "bekannte-funde.json"), EINTRAG = "I.B-3-2";
// das unveränderte Stück der Familie (stable-pieces.csv der Karte 1.0.0) und der Eintrag „offen“ der Veröffentlichung 1.0.0
const STUECK = { von: 1.3870544433593746, bis: 1.620837 };
const OFFEN = { art: "offen", datei: "I.B-3-2", kurz: "BHH-Katalog 2020 nicht prüfbar", wo: "Li & Liao (2020), arXiv 2008.13550, BHH-Bahnen und -Satelliten, m3 = 1, m1, m2 in [0,1; 1). I.B-3-2 ist stabil für m3 = 1,387 … 1,621, in deren Normierung m1 = m2 = 0,617 … 0,721 — im Bereich des Katalogs — und erreicht die BHH-Startlage (kleinster Längsanteil 6,9·10⁻¹⁴). Drehimpuls 0 schließt die Katalogbahnen nicht aus (die Startlage erzwingt L ≠ 0 nicht; Abb. 3 dort zeigt keine Bahn mit m1 = m2 < 1). Die Zusatzdaten sind nicht öffentlich; Anfrage an Xiaoming Li am 21.11.2026 abgeschickt. Bis zu einer Antwort: nicht als neu gezählt." };

const argv = process.argv.slice(2), wert = n => (argv.includes(n) ? argv[argv.indexOf(n) + 1] : null);
const stopp = t => { console.error(t); process.exit(2); };
const stand = wert("--stand"), datum = wert("--datum"), zitieren = wert("--zitieren") === "ja";
if (!["offen", "nicht-im-katalog", "im-katalog"].includes(stand)) stopp("--stand offen | nicht-im-katalog | im-katalog");
if (stand !== "offen" && !/^\d{4}-\d{2}-\d{2}$/.test(datum || "")) stopp("--datum JJJJ-MM-TT (Tag der Antwort) fehlt");
if (stand === "offen" && (datum || zitieren)) stopp("--stand offen nimmt kein Datum und kein --zitieren");
const von = wert("--von") != null ? +wert("--von") : STUECK.von, bis = wert("--bis") != null ? +wert("--bis") : STUECK.bis;
if (!(Number.isFinite(von) && Number.isFinite(bis) && von < bis && von >= 0.5 && bis <= 10)) stopp("--von < --bis, beide in [0.5, 10] (unser m3)");
if (stand !== "im-katalog" && (wert("--von") != null || wert("--bis") != null)) stopp("--von/--bis nur bei --stand im-katalog");

const alt = readFileSync(DATEI, "utf8");
// Zeilenende der vorhandenen Datei übernehmen: git (autocrlf) checkt sie unter Windows mit CRLF aus, Skripte schreiben
// LF. Gemischt darf sie nicht sein (22.11.2026: die erste Fassung brach bei CRLF ab, ein Durchlauf ohne Prüfung des
// Rückgabewerts baute daraufhin zweimal „offen“ statt der Antwort-Fassungen).
const crlf = /\r\n/.test(alt);
if (crlf && /[^\r]\n/.test(alt)) stopp("bekannte-funde.json hat gemischte Zeilenenden — von Hand prüfen");
const B = JSON.parse(alt);
// alles entfernen, was zu I.B-3-2 aus dem Eintrag „offen“ oder aus einem früheren Lauf dieses Skripts stammt
const vorher = B.funde.length;
B.funde = B.funde.filter(f => !(f.datei === EINTRAG && (f.art === "offen" || f.durch === "li-antwort.mjs")));
const fremd = B.funde.filter(f => f.datei === EINTRAG);
if (fremd.length) stopp(`bekannte-funde.json hat ${fremd.length} weitere Einträge zu ${EINTRAG}, die nicht von hier stammen — von Hand prüfen`);
const antworten = (B.antworten || []).filter(a => a.datei !== EINTRAG);

if (stand === "offen") B.funde.push(OFFEN);
else {
  const ergebnis = stand === "nicht-im-katalog" ? "nicht im Katalog" : "im Katalog";
  antworten.push({ datei: EINTRAG, katalog: "Li & Liao (2020), arXiv 2008.13550, BHH-Katalog", ergebnis, datum, ...(stand === "im-katalog" ? { von, bis } : {}), zitieren });
  if (stand === "im-katalog") B.funde.push({ art: "stueck", datei: EINTRAG, von, bis, kurz: "BHH-Katalog 2020 (Auskunft der Autoren)",
    wo: `Li & Liao (2020), arXiv 2008.13550, BHH-Katalog: enthält I.B-3-2 für m3 = ${von} … ${bis} (unsere Normierung), nach Auskunft von Xiaoming Li vom ${datum}.`, durch: "li-antwort.mjs" });
}
if (antworten.length) B.antworten = antworten; else delete B.antworten;

const einzug = (alt.match(/^\{\r?\n( +)"/) || [, " "])[1].length;
const neuLf = JSON.stringify(B, null, einzug) + (alt.endsWith("\n") ? "\n" : "");
writeFileSync(DATEI, crlf ? neuLf.replace(/\n/g, "\r\n") : neuLf);
console.log(`bekannte-funde.json: Stand „${stand}“ für ${EINTRAG}${stand !== "offen" ? ` (Antwort vom ${datum}${stand === "im-katalog" ? `, bekannt für m3 ${von} … ${bis}` : ""}; zitieren: ${zitieren ? "ja" : "NEIN — so nicht veröffentlichen"})` : ""}; Funde ${vorher} → ${B.funde.length}`);
console.log("Weiter: node werkzeug/pruefe-alles.mjs --schluss && node werkzeug/pruefe-pruefer.mjs && node werkzeug/karte-bauen.mjs …");
