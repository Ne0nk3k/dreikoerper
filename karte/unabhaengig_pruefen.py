#!/usr/bin/env python3
# unabhaengig_pruefen.py — eine zweite, unabhängige Nachrechnung der 30-Stellen-Proben der Stabilitätskarte.
#
# Geschrieben am 22.12.2026 nur aus der Beschreibung im README und im
# Kopf von daten/probes-30digit.csv — Anfangslage, Definition der Indizes, Urteilsregel —, ohne in kern.js oder
# genau.mjs zu schauen. Bewusst in allem anders als das Projekt:
#   Sprache     Python, nur Standardbibliothek          (Projekt: JavaScript)
#   Zahlen      Dezimal-Gleitkomma, 50 Stellen           (Projekt: binäres Festkomma, 320 Bit)
#   Integrator  Bulirsch–Stoer mit der Störmer-Regel     (Projekt: Taylor-Reihen)
#   Monodromie  zentrale Differenzen des Flusses aus     (Projekt: Variationsgleichungen)
#               24 leicht verschobenen Bahnen
# Grenze: derselbe Urheber (Claude) wie das Projekt. Das Programm fängt Programmier- und Genauigkeitsfehler, nicht ein
# gemeinsames Missverständnis der Aufgabe.
#
# Seit 23.12.2026: Ist der Rand kleiner als 1e-11, wird die Monodromie ein zweites Mal mit der doppelten Verschiebung
# 2e-13 gerechnet und mit der ersten zur Fünfpunktformel (4·D(h) − D(2h))/3 verbunden: der Abbruchfehler fällt von ~h²
# auf ~h⁴, ohne dass das Rauschen (~1/h) wächst. Berichtet wird das Ergebnis der Fünfpunktformel; die Änderung des Randes
# gegen h allein steht als Fehlerschätzung daneben (step_change). Anlass: II.C-11-5 (Periode 167, auch der zweite Index
# nahe +2, Fehler in M werden um ~1e4 verstärkt) gab mit h = 1e-13 den Rand 4,1e-14, die Tabelle sagt 4,1e-15. Ein erster
# Versuch mit der kleineren Verschiebung 1e-15 trug nicht: dort überwiegt das Rauschen (bei II.C-142-0.5 stieg der
# symplektische Rest von 2e-21 auf 2e-19, der Rand rückte 2,7e-15 von der Tabelle weg). Gemessen: mit 2e-13 wuchs die
# Abweichung um den Faktor 4,00 (II.C-11-5) und 4,15 (II.C-142-0.5), wie es das h²-Gesetz verlangt; die Fünfpunktformel
# trifft die Tabelle auf 1,4e-17 und 1,5e-18.
#
#   python unabhaengig_pruefen.py --probe I.B-1-0.75 1           eine Probe (entry und m3 wie in der Tabelle)
#   python unabhaengig_pruefen.py --zufall 20 [--saat 1]           zufällige angenommene Proben
#   python unabhaengig_pruefen.py --neue-befunde                   je Familie mit neuem Befund die Probe, die ihn trägt:
#                                                                  größter Rand an einer Masse ohne Listeneintrag
#   python unabhaengig_pruefen.py --alle                           alle angenommenen Proben
#   dazu: --prozesse N (parallel), --aus ergebnis.csv (Zeile je Probe, laufend geschrieben), --weiter (unterbrochenen
#   Lauf fortsetzen), --daten <ordner>
#
# Ausgabe englisch, weil die Leser es sind. Exit 1, wenn eine Probe nicht übereinstimmt.

import argparse, csv, os, random, sys, time
from decimal import Decimal as Z, getcontext, localcontext

STELLEN = 50                 # Arbeitsgenauigkeit
TOL = Z("1e-40")             # erlaubter Fehler je Schritt (absolut; Orte und Geschwindigkeiten sind von der Größe 1)
H_DIFF = Z("1e-13")          # Verschiebung für die zentralen Differenzen: Abbruchfehler ~h², Rundung ~TOL/h
VERFEINERN = Z("1e-11")      # unter diesem |Rand| (mit H_DIFF) wird die Monodromie mit 2·H_DIFF ein zweites Mal gerechnet
                             # und mit der ersten zur Fünfpunktformel verbunden (der größte Abbruchfehler mit H_DIFF in
                             # 200 Proben: 5e-14, bei II.C-48-2 an der Listenmasse 2 mit Rand 4e-7)
FOLGE = [2 * j for j in range(1, 30)]   # Unterschritte der Störmer-Regel je Zeile der Extrapolation: 2, 4, 6, ...
getcontext().prec = STELLEN


def beschleunigung(q, m):
    """Newtonsche Beschleunigungen (G = 1) der drei Körper aus den Orten q = (x1, y1, x2, y2, x3, y3)."""
    x1, y1, x2, y2, x3, y3 = q
    m1, m2, m3 = m
    dx, dy = x2 - x1, y2 - y1; r = dx * dx + dy * dy; k12 = 1 / (r * r.sqrt())
    ex, ey = x3 - x1, y3 - y1; r = ex * ex + ey * ey; k13 = 1 / (r * r.sqrt())
    fx, fy = x3 - x2, y3 - y2; r = fx * fx + fy * fy; k23 = 1 / (r * r.sqrt())
    ax12, ay12, ax13, ay13, ax23, ay23 = dx * k12, dy * k12, ex * k13, ey * k13, fx * k23, fy * k23
    return [m2 * ax12 + m3 * ax13, m2 * ay12 + m3 * ay13,
            -m1 * ax12 + m3 * ax23, -m1 * ay12 + m3 * ay23,
            -m1 * ax13 - m2 * ax23, -m1 * ay13 - m2 * ay23]


def stoermer(zustaende, m, H, n):
    """Störmer-Regel (Gragg) für q'' = a(q) über die Länge H in n gleichen Unterschritten; der Fehler entwickelt sich in
    geraden Potenzen von h, darum die Extrapolation in h². Ein Zustand: 6 Orte, dann 6 Geschwindigkeiten."""
    h = H / n; h2 = h * h; halb = h / 2
    aus = []
    for y in zustaende:
        q, v = y[:6], y[6:]
        a = beschleunigung(q, m)
        d = [h * (v[i] + halb * a[i]) for i in range(6)]
        q = [q[i] + d[i] for i in range(6)]
        for _ in range(n - 1):
            a = beschleunigung(q, m)
            d = [d[i] + h2 * a[i] for i in range(6)]
            q = [q[i] + d[i] for i in range(6)]
        a = beschleunigung(q, m)
        aus.append(q + [d[i] / h + halb * a[i] for i in range(6)])
    return aus


def bs_schritt(zustaende, m, H, kmax):
    """Ein Schritt nach Bulirsch–Stoer: Störmer mit n = 2, 4, 6, ... und Polynomextrapolation (Neville) in h² gegen
    h -> 0. Gibt (neue Zustände, Fehlerschätzung, benutzte Zeile) zurück, oder None, wenn bis kmax nicht konvergiert."""
    tafel, fehler = [], None
    for j in range(kmax):
        roh = [x for y in stoermer(zustaende, m, H, FOLGE[j]) for x in y]
        zeile = [roh]
        for k in range(1, j + 1):
            f = Z(FOLGE[j]) / Z(FOLGE[j - k]); nenner = f * f - 1
            vor, alt = zeile[k - 1], tafel[j - 1][k - 1]
            zeile.append([vor[i] + (vor[i] - alt[i]) / nenner for i in range(len(vor))])
        tafel.append(zeile)
        if j >= 2:
            fehler = max(abs(zeile[j][i] - zeile[j - 1][i]) for i in range(len(roh)))
            if fehler <= TOL:
                flach = zeile[j]
                return [flach[12 * i:12 * i + 12] for i in range(len(zustaende))], fehler, j
    return None, fehler, kmax - 1


def integriere(zustaende, m, ende, ziel=11, kmax=18):
    """Alle Zustände gemeinsam (eine Schrittweitensteuerung für alle) von 0 bis genau ende."""
    t, H, schritte, verworfen = Z(0), ende / 400, 0, 0
    while t < ende:
        if t + H > ende:
            H = ende - t
        neu, fehler, j = bs_schritt(zustaende, m, H, kmax)
        if neu is None:
            H, verworfen = H / 3, verworfen + 1
            continue
        t, zustaende, schritte = t + H, neu, schritte + 1
        # Schrittweite so führen, dass die Extrapolation um Zeile `ziel` herum konvergiert
        if j < ziel - 2:
            H *= Z("1.8")
        elif j < ziel:
            H *= Z("1.25")
        elif j > ziel:
            H *= Z("0.6")
    return zustaende, schritte, verworfen


def anfang(a, b, m3):
    """Anfangslage nach Li, Jing & Liao (2018), wie im README: r1 = (-1, 0), r2 = (1, 0), r3 = (0, 0);
    v1 = v2 = (a, b), v3 = -(2/m3)(a, b)."""
    return [Z(-1), Z(0), Z(1), Z(0), Z(0), Z(0), a, b, a, b, -2 * a / m3, -2 * b / m3]


def energie(y, m):
    x1, y1, x2, y2, x3, y3 = y[:6]
    kin = sum(m[i] * (y[6 + 2 * i] ** 2 + y[7 + 2 * i] ** 2) for i in range(3)) / 2
    r12 = ((x2 - x1) ** 2 + (y2 - y1) ** 2).sqrt(); r13 = ((x3 - x1) ** 2 + (y3 - y1) ** 2).sqrt(); r23 = ((x3 - x2) ** 2 + (y3 - y2) ** 2).sqrt()
    return kin - m[0] * m[1] / r12 - m[0] * m[2] / r13 - m[1] * m[2] / r23


def char_polynom(M):
    """Charakteristisches Polynom einer n×n-Matrix (Faddeev–LeVerrier); Koeffizienten c[0] = 1, c[1], ..., c[n] von
    λ^n + c1 λ^(n-1) + ... + cn."""
    n = len(M)
    c = [Z(1)]
    Mk = [row[:] for row in M]
    for k in range(1, n + 1):
        ck = -sum(Mk[i][i] for i in range(n)) / k
        c.append(ck)
        if k < n:
            B = [[Mk[i][j] + (ck if i == j else 0) for j in range(n)] for i in range(n)]
            Mk = [[sum(M[i][l] * B[l][j] for l in range(n)) for j in range(n)] for i in range(n)]
    return c


def durch_lambda_minus_1(c):
    """Teilt das Polynom c (höchster Koeffizient zuerst) durch (λ - 1): (Quotient, Rest)."""
    q = [c[0]]
    for x in c[1:-1]:
        q.append(x + q[-1])
    return q, c[-1] + q[-1]


def indizes(M):
    """Die zwei nichttrivialen Indizes s = λ + 1/λ: das charakteristische Polynom der 12×12-Monodromie hat den Faktor
    (λ - 1)^8 (Schwerpunkt: 4, Drehung und Drehimpuls: 2, Zeit und Energie: 2); der Rest ist symplektisch,
    λ^4 - p λ^3 + q λ^2 - p λ + 1, mit p = s1 + s2 und q = s1 s2 + 2."""
    with localcontext() as ctx:
        ctx.prec = STELLEN + 20
        c = char_polynom(M)
        groesse = max(abs(x) for x in c)
        reste = []
        for _ in range(8):
            c, rest = durch_lambda_minus_1(c)
            reste.append(abs(rest))
        # c ist jetzt die Quartik λ^4 + c1 λ^3 + c2 λ^2 + c3 λ + c4
        p, q = -c[1], c[2]
        unsymplektisch = max(abs(c[4] - 1), abs(c[3] - c[1]))
        diskr = p * p - 4 * (q - 2)
        if diskr >= 0:
            w = diskr.sqrt()
            s1, s2, im = (p + w) / 2, (p - w) / 2, Z(0)
        else:
            s1 = s2 = p / 2
            im = (-diskr).sqrt() / 2
        return +s1, +s2, +im, max(reste) / max(groesse, Z(1)), +unsymplektisch


def monodromie(y0, m, T, h):
    """Die Bahn und 24 um ±h verschobene Bahnen über eine Periode; Monodromie aus zentralen Differenzen."""
    start = [y0]
    for i in range(12):
        for s in (1, -1):
            y = y0[:]; y[i] += s * h
            start.append(y)
    ende, schritte, verworfen = integriere(start, m, T)
    M = [[(ende[1 + 2 * j][i] - ende[2 + 2 * j][i]) / (2 * h) for j in range(12)] for i in range(12)]
    return ende[0], M, schritte, verworfen


def pruefe(probe):
    """Eine Probe nachrechnen: Rückkehr nach T, Monodromie, Indizes, Urteil. Knappe Ränder mit der Fünfpunktformel."""
    t0 = time.time()
    m3 = Z(probe["m3"]); m = [Z(1), Z(1), m3]
    a, b, T = Z(probe["a"]), Z(probe["b"]), Z(probe["T"])
    y0 = anfang(a, b, m3)
    yT, M, schritte, verworfen = monodromie(y0, m, T, H_DIFF)
    rueckkehr = max(abs(yT[i] - y0[i]) for i in range(12))
    drift = abs(energie(yT, m) - energie(y0, m))
    s1, s2, im, rest, unsym = indizes(M)
    u = Z(probe["uncertainty"]) if probe.get("uncertainty") else Z("1e-15")
    rand = 2 - max(abs(s1), abs(s2))
    schritt, aenderung = f"{H_DIFF:.0e}", ""
    if abs(rand) < VERFEINERN:   # Fünfpunktformel: (4·D(h) − D(2h))/3, Abbruchfehler ~h⁴
        _, M2, s_fein, v_fein = monodromie(y0, m, T, 2 * H_DIFF)
        M = [[(4 * M[i][j] - M2[i][j]) / 3 for j in range(12)] for i in range(12)]
        s1, s2, im, rest, unsym = indizes(M)
        rand_fein = 2 - max(abs(s1), abs(s2))
        schritt, aenderung, rand = f"{H_DIFF:.0e} and {2 * H_DIFF:.0e}", f"{abs(rand_fein - rand):.3e}", rand_fein
        schritte, verworfen = schritte + s_fein, verworfen + v_fein
    if im > u:
        urteil = "unstable"
    elif im == 0 and rand > u:
        urteil = "stable"
    elif rand < -u:
        urteil = "unstable"
    else:
        urteil = "boundary"
    return {"entry": probe["entry"], "m3": probe["m3"], "verdict_table": probe["verdict"], "verdict_independent": urteil,
            "s1_table": probe["s1"], "s2_table": probe["s2"], "im_s_table": probe.get("im_s", ""), "margin_table": probe["margin"],
            "uncertainty_table": probe.get("uncertainty", ""),
            "s1": f"{s1:.25e}", "s2": f"{s2:.25e}", "im_s": f"{im:.25e}" if im else "", "margin": f"{rand:.25e}",
            "difference_step": schritt, "step_change": aenderung,
            "return_distance": f"{rueckkehr:.3e}", "energy_drift": f"{drift:.3e}", "trivial_factor_residual": f"{rest:.3e}",
            "symplectic_residual": f"{unsym:.3e}", "steps": schritte, "rejected": verworfen, "seconds": round(time.time() - t0, 1)}


def vergleich(r):
    """Stimmt die Nachrechnung mit der Tabelle? Urteil gleich; Indizes (als Paar) und Rand auf 1e-12 relativ zur Größe der
    Indizes (die Tabelle druckt sie in doppelter Genauigkeit); wo der Rand das Urteil trägt (|Rand| über der Unsicherheit),
    zusätzlich auf ein Zehntel seines Abstands von ihr — sonst trüge die Nachrechnung das Urteil nicht selbst (seit
    23.12.2026; vorher ließ die Regel bei Haarfällen 2e-12 absolut durch); Rückkehr klein gegen die Größe der Indizes."""
    gruende = []
    if r["verdict_independent"] != r["verdict_table"]:
        gruende.append(f"verdict {r['verdict_independent']} vs table {r['verdict_table']}")
    s, st = [float(r["s1"]), float(r["s2"])], [float(r["s1_table"]), float(r["s2_table"])]
    skala = max(1.0, *map(abs, s))
    abw = min(max(abs(s[0] - st[0]), abs(s[1] - st[1])), max(abs(s[0] - st[1]), abs(s[1] - st[0])))
    if abw > 1e-12 * skala:
        gruende.append(f"indices differ by {abw:.2e}")
    d, mt, u = abs(float(r["margin"]) - float(r["margin_table"])), abs(float(r["margin_table"])), float(r.get("uncertainty_table") or 1e-15)
    imt, di = float(r["im_s_table"] or 0), abs(float(r["im_s"] or 0) - float(r["im_s_table"] or 0))
    grenze = min(1e-12 * skala, 0.1 * (mt - u)) if imt == 0 and mt > u else 1e-12 * skala   # trägt der Rand das Urteil?
    if d > grenze:
        gruende.append(f"margin differs by {d:.2e} (allowed {grenze:.1e})")
    grenze_im = min(1e-12 * skala, 0.1 * (imt - u)) if imt > u else 1e-12 * skala         # komplexes Paar: trägt der Imaginärteil?
    if di > grenze_im:
        gruende.append(f"imaginary part differs by {di:.2e} (allowed {grenze_im:.1e})")
    if float(r["return_distance"]) > 1e-20 * skala:
        gruende.append(f"return distance {r['return_distance']}")
    return gruende


def lies(pfad):
    with open(pfad, newline="", encoding="utf-8") as f:
        zeilen = [z for z in f if not z.startswith("#")]
    return list(csv.DictReader(zeilen))


def neue_befunde(daten, proben):
    """Je Familie mit neuem Befund (candidates.csv, status new) die Probe, die ihn trägt: die stabile Probe mit dem größten
    Rand an einer Masse, an der keine Liste die Bahn hat (listed_at in list-entries.csv), in einem Kandidatenstück ihres
    Eintrags, das nicht als bekannt vermerkt ist — die Probe, deren Rand candidates.csv als max_margin_new nennt.
    (Bis 23.12.2026 fehlte „keine Listenmasse“: in 15 Familien fiel die Wahl auf die Probe an der Listenmasse, wo die
    Stabilität schon veröffentlicht ist.)"""
    kand, stuecke = lies(os.path.join(daten, "candidates.csv")), lies(os.path.join(daten, "stable-pieces.csv"))
    gelistet = {e["entry"]: [float(x.split(":")[0]) for x in e["listed_at"].split(";") if x]
                for e in lies(os.path.join(daten, "list-entries.csv"))}
    familie = {k["entry"]: k["family"] for k in kand if k["status"] == "new"}
    beste = {}
    for p in proben:
        if p["verdict"] != "stable" or p["entry"] not in familie:
            continue
        m3 = float(p["m3"])
        if any(abs(m3 - g) < 1e-9 for g in gelistet[p["entry"]]):
            continue
        if not any(s["entry"] == p["entry"] and s["candidate_piece"] == "yes" and not s["known"] and float(s["from_m3"]) - 1e-12 <= m3 <= float(s["to_m3"]) + 1e-12 for s in stuecke):
            continue
        f = familie[p["entry"]]
        if f not in beste or float(p["margin"]) > float(beste[f]["margin"]):
            beste[f] = p
    return [beste[f] for f in sorted(beste)]


def main():
    ap = argparse.ArgumentParser(description="Independent re-computation of the 30-digit probes of the stability map.")
    ap.add_argument("--daten", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "daten"))
    ap.add_argument("--probe", nargs=2, metavar=("ENTRY", "M3"))
    ap.add_argument("--zufall", type=int); ap.add_argument("--saat", type=int, default=1)
    ap.add_argument("--neue-befunde", action="store_true"); ap.add_argument("--alle", action="store_true")
    ap.add_argument("--prozesse", type=int, default=1); ap.add_argument("--aus")
    ap.add_argument("--weiter", action="store_true", help="continue an interrupted run: skip the probes already in --aus")
    arg = ap.parse_args()
    proben = [p for p in lies(os.path.join(arg.daten, "probes-30digit.csv")) if p["accepted"] == "yes"]
    if arg.probe:
        auswahl = [p for p in proben if p["entry"] == arg.probe[0] and abs(float(p["m3"]) - float(arg.probe[1])) < 1e-9]
    elif arg.zufall:
        auswahl = random.Random(arg.saat).sample(proben, arg.zufall)
    elif arg.neue_befunde:
        auswahl = neue_befunde(arg.daten, proben)
    elif arg.alle:
        auswahl = proben
    else:
        ap.error("choose --probe, --zufall, --neue-befunde or --alle")
    if not auswahl:
        ap.error("no matching accepted probe")
    # --weiter: einen unterbrochenen Lauf fortsetzen — was schon in --aus steht, wird übersprungen, neue Zeilen angehängt
    fertig = set()
    if arg.weiter and arg.aus and os.path.exists(arg.aus) and os.path.getsize(arg.aus) > 0:
        fertig = {(r["entry"], r["m3"]) for r in lies(arg.aus)}
        auswahl = [p for p in auswahl if (p["entry"], p["m3"]) not in fertig]
        print(f"continuing: {len(fertig)} probes already in {arg.aus}", flush=True)
    print(f"{len(auswahl)} probes, {STELLEN} digits, step tolerance {TOL}, difference step {H_DIFF}, {arg.prozesse} process(es)", flush=True)
    schreiber, datei, fehlschlaege, t0 = None, None, 0, time.time()
    if arg.prozesse > 1:
        import multiprocessing
        pool = multiprocessing.Pool(arg.prozesse)
        ergebnisse = pool.imap_unordered(pruefe, auswahl)
    else:
        pool, ergebnisse = None, map(pruefe, auswahl)
    for i, r in enumerate(ergebnisse, 1):
        gruende = vergleich(r)
        r["agrees"] = "yes" if not gruende else "no: " + "; ".join(gruende)
        fehlschlaege += bool(gruende)
        if arg.aus:
            if schreiber is None:
                if fertig:   # anhängen: Spalten wie in der Datei, und sie müssen zu dieser Fassung des Programms passen
                    with open(arg.aus, encoding="utf-8") as f:
                        kopf = next(z for z in f if not z.startswith("#")).strip().split(",")
                    if set(kopf) != set(r):
                        sys.exit(f"{arg.aus}: its columns differ from this version of the program; start a new file")
                    datei = open(arg.aus, "a", newline="", encoding="utf-8")
                    schreiber = csv.DictWriter(datei, fieldnames=kopf)
                else:
                    datei = open(arg.aus, "w", newline="", encoding="utf-8")
                    schreiber = csv.DictWriter(datei, fieldnames=list(r.keys()))
                    schreiber.writeheader()
            schreiber.writerow(r); datei.flush()
        print(f"[{i}/{len(auswahl)}] {r['entry']} m3 {r['m3']}: {r['verdict_independent']} (table {r['verdict_table']}), margin {float(r['margin']):.6e} "
              f"(table {float(r['margin_table']):.6e}), return {r['return_distance']}, {r['steps']} steps, {r['seconds']} s -> {'AGREES' if not gruende else 'DIFFERS: ' + '; '.join(gruende)}", flush=True)
    if pool:
        pool.close(); pool.join()
    if datei:
        datei.close()
    print(f"\nRESULT: {len(auswahl) - fehlschlaege} of {len(auswahl)} probes agree with the table ({time.time() - t0:.0f} s)")
    sys.exit(1 if fehlschlaege else 0)


if __name__ == "__main__":
    main()
