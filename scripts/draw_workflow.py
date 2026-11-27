import csv, os
from drawio_shapes import Fig, INK, G1, G2, G3
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "outputs", "full", "review", "data_flow_table.csv"), encoding="utf-8")))
assert [r["stage"] for r in rows] == ["registrations", "class_A", "US", "original", "deduplicated", "linked_2018"]
GK = ["renewed_1923_1929", "renewed_1930_1935", "never_renewed_1923_1935"]
for r in rows: assert sum(int(r[k]) for k in GK) == int(r["total"])
n = lambda v: f"{int(v):,}"

VERD, VERD_T, OAK, OAK_T, PAR, PAR_T, PAR_L, BAND = "#16857F", "#A8D3CF", "#6B3F2A", "#A98672", "#E2CF9E", "#F2E9D0", "#8C7A45", "#F3F1EC"
COL, TINT, LINE = [VERD, OAK, PAR], [VERD_T, OAK_T, PAR_T], [VERD, OAK, PAR_L]
f = Fig(658, 612)
def rect(x, y, w, h, fill, stroke="none", extra=""): f.box(x, y, w, h, "", f"fillColor={fill};strokeColor={stroke};{extra}")
def poly(pts, fill):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]; x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    pc = ",".join(f"[{(x - x0) / w:.4f},{(y - y0) / h:.4f}]" for x, y in pts)
    f.box(x0, y0, w, h, "", f"shape=mxgraph.basic.polygon;polyCoords=[{pc}];polyline=0;fillColor={fill};strokeColor=none;")
def panel(letter, title, y):
    f.text(14, y, 12, f"<b>{letter}</b>", 14, "left"); f.text(30, y, 120, title, 12, "left")

# ---------- a  Frame: three streams, height proportional to registrations ----------
panel("a", "Frame", 0)
f.icon("books", 76, 21, 16); f.text(96, 22, 100, "CCE registrations", align="left")
f.line([(124, 42), (124, 55)], G1, 1, arrow=True)
f.text(444, 22, 120, "Open Library dump"); f.line([(504, 42), (504, 55)], G1, 1, arrow=True)
NAMES = ["Registrations", "Book class", "US place", "Original", "Deduplicated", "Linked"]
Y0, H, BW = 92, 232, 20
S = H / int(rows[0]["total"]); CX = [124 + 76 * i for i in range(6)]
edges = []                                   # per column: cumulative y edges of the three segments
for r in rows:
    e = [Y0]
    for k in GK: e.append(e[-1] + int(r[k]) * S)
    edges.append(e)
for i in range(5):                           # ribbons first, bars on top
    xa, xb = CX[i] + BW / 2, CX[i + 1] - BW / 2
    for g in range(3):
        poly([(xa, edges[i][g]), (xb, edges[i + 1][g]), (xb, edges[i + 1][g + 1]), (xa, edges[i][g + 1])], TINT[g])
for i, r in enumerate(rows):
    f.text(CX[i] - 38, 58, 76, NAMES[i]); f.text(CX[i] - 38, 72, 76, f"<b>{n(r['total'])}</b>", 12)
    for g in range(3):
        rect(CX[i] - BW / 2, edges[i][g], BW, edges[i][g + 1] - edges[i][g], COL[g])
    rect(CX[i] - BW / 2, edges[i][2], BW, edges[i][3] - edges[i][2], "none", PAR_L, "strokeWidth=0.75;")
for g in range(3):                           # start counts, left of the first bar
    f.text(52, (edges[0][g] + edges[0][g + 1]) / 2 - 7, 56, f"<b>{n(rows[0][GK[g]])}</b>", 12, "right")
yb = edges[0][2]                             # boundary renewed / never renewed: what the renewal match decides
f.line([(16, yb), (112, yb)], G1, 1, arrow=True)
f.icon("rubber-stamp", 16, yb + 8, 16); f.text(36, yb + 9, 72, "CCE renewals", align="left")
f.text(36, yb + 23, 72, "exact match", align="left", color=G2)
f.text(300, 296, 160, "height ∝ registrations", color=G2)
# groups
rect(536, 56, 122, 220, BAND); f.text(542, 62, 100, "Groups", 12, "left")
GN, GI = ["Renewed 1923–29", "Renewed 1930–35", "Never renewed"], ["lock-open", "lock", None]
for g in range(3):
    cy = 84 + 64 * g
    yc = (edges[5][g] + edges[5][g + 1]) / 2
    f.line([(CX[5] + BW / 2, yc), (524, yc), (528, cy + 28), (542, cy + 28)], LINE[g], 1.5, curved=True)
    rect(542, cy, 112, 56, "#FFFFFF"); rect(542, cy, 6, 56, COL[g], PAR_L if g == 2 else "none", "strokeWidth=0.75;" if g == 2 else "")
    f.box(554, cy + 8, 98, 14, GN[g], "text;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;spacing=0;whiteSpace=nowrap;"); f.text(554, cy + 30, 60, f"<b>{n(rows[5][GK[g]])}</b>", 12, "left")
    if GI[g]: f.icon(GI[g], 632, cy + 29, 16, LINE[g])
f.line([(594, 276), (594, 354)], G1, 1.5, arrow=True)
f.text(500, 306, 86, "linked works", align="right", color=G2)

# ---------- b  Outcomes ----------
panel("b", "Outcomes", 336); rect(0, 356, 658, 104, BAND)
for x in [28, 236, 444]: rect(x, 368, 184, 44, "#FFFFFF")
for k in range(7): rect(38 + 10 * k, 386, 8, 8, "#FFFFFF", G1, "strokeWidth=0.75;")          # year strip
f.text(116, 376, 92, "New editions", align="left"); f.text(116, 391, 92, "Y1, yearly", align="left", color=G2)
for k, c in enumerate([G1, "#8A8A8A", G3, "#FFFFFF"]): rect(246 + 12 * k, 385, 10, 10, c, G1, "strokeWidth=0.75;")  # four types
f.text(304, 376, 112, "Publisher types", align="left"); rect(304, 394, 8, 8, VERD); f.text(316, 391, 100, "1923–29 only", align="left", color=G2)
rect(460, 380, 14, 18, "#FFFFFF", G1, "strokeWidth=0.75;"); rect(466, 384, 14, 18, "#FFFFFF", G1, "strokeWidth=0.75;")     # copies
f.text(492, 376, 130, "Free copies", align="left"); f.text(492, 391, 130, "first release", align="left", color=G2)
f.text(150, 438, 150, "Open Library editions")
f.line([(180, 436), (180, 414)], G1, 1, arrow=True); f.line([(270, 436), (270, 414)], G1, 1, arrow=True)
f.text(452, 438, 72, "Gutenberg"); f.text(540, 438, 76, "HathiTrust")
f.line([(488, 436), (488, 414)], G1, 1, arrow=True); f.line([(578, 436), (578, 414)], G1, 1, arrow=True)

# ---------- c  Audit ----------
panel("c", "Audit", 476); rect(0, 496, 658, 114, BAND)
f.line([(10, 92), (4, 92), (4, 540), (20, 540)], G2, 1, arrow=True, dash=True)
rect(20, 500, 96, 80, "#FFFFFF")
f.text(28, 505, 86, "Seeded samples", align="left", color=G2)
for k, s in enumerate(["Renewal status", "Work links", "Edition links", "Work-years"]): f.text(28, 519 + 14 * k, 86, s, align="left")
BOX = f"fillColor=#FFFFFF;strokeColor={G1};rounded=1;absoluteArcSize=1;arcSize=6;"
f.line([(116, 540), (140, 540)], G1, 1, arrow=True)
f.box(140, 528, 88, 24, "Evidence packs", BOX)
f.line([(228, 540), (246, 540), (246, 518), (264, 518)], G1, 1, arrow=True); f.line([(246, 540), (246, 562), (264, 562)], G1, 1, arrow=True)
f.box(264, 506, 80, 24, "AI coder 1", BOX); f.box(264, 550, 80, 24, "AI coder 2", BOX)
f.icon("eye-off", 280, 532, 16); f.text(300, 533, 40, "blind", align="left", color=G2)
f.line([(344, 518), (364, 518), (364, 540), (380, 540)], G1, 1, arrow=True); f.line([(344, 562), (364, 562), (364, 540)], G1, 1)
f.box(380, 532, 16, 16, "=", f"ellipse;fillColor=#FFFFFF;strokeColor={G1};spacing=0;")
f.line([(396, 540), (544, 540)], G1, 1, arrow=True); f.text(440, 524, 50, "agree", color=G2)
f.box(544, 528, 104, 24, "AI-coded reference", f"fillColor=#FFFFFF;strokeColor={INK};strokeWidth=1.5;rounded=1;absoluteArcSize=1;arcSize=6;")
f.line([(388, 548), (388, 584), (448, 584)], G1, 1, arrow=True); f.text(392, 568, 52, "disagree", color=G2)
f.box(448, 566, 116, 36, "", BOX); f.icon("scale", 455, 576, 16)
f.text(476, 570, 84, "Adjudication", align="left"); f.text(476, 584, 84, "author approves", align="left", color=G2)
f.line([(564, 584), (596, 584), (596, 553)], G1, 1, arrow=True)
destination = os.path.join(HERE, "..", "figures")
os.makedirs(destination, exist_ok=True)
f.save(os.path.join(destination, "fig_method_workflow.drawio"))
