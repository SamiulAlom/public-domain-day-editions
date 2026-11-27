import base64, html, os, re
ICON_DIR = os.path.join(os.path.dirname(__file__), "icons")
F = "fontFamily=Arial;"
INK, G1, G2, G3 = "#222222", "#4D4D4D", "#6B6B6B", "#BDBDBD"

class Fig:
    def __init__(self, w, h):
        self.w, self.h, self.cells, self.n, self.icons = w, h, [], 1, set()
    def _id(self):
        self.n += 1; return f"t{self.n}"
    def box(self, x, y, w, h, label="", style="", fs=11, color=INK):
        self.cells.append(f'<mxCell id="{self._id()}" value="{html.escape(label, quote=True)}" style="{F}fontColor={color};fontSize={fs};html=1;whiteSpace=wrap;{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    def text(self, x, y, w, label, fs=11, align="center", color=INK, h=14):
        self.box(x, y, w, h, label, f"text;strokeColor=none;fillColor=none;align={align};verticalAlign=middle;spacing=0;", fs, color)
    def line(self, pts, color=G1, w=1, arrow=False, dash=False, curved=False, op=100, extra="", rounded=False):
        (sx, sy), (tx, ty) = pts[0], pts[-1]
        mid = "".join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts[1:-1])
        arr = f'<Array as="points">{mid}</Array>' if mid else ""
        st = f"html=1;strokeColor={color};strokeWidth={w};opacity={op};"
        st += "endArrow=block;endSize=4;endFill=1;" if arrow else "endArrow=none;"
        st += "dashed=1;dashPattern=4 3;" if dash else ""
        st += "curved=1;" if curved else ("rounded=1;arcSize=40;" if rounded else "rounded=0;")
        self.cells.append(f'<mxCell id="{self._id()}" style="{st}{extra}" edge="1" parent="1"><mxGeometry relative="1" as="geometry"><mxPoint x="{sx}" y="{sy}" as="sourcePoint"/><mxPoint x="{tx}" y="{ty}" as="targetPoint"/>{arr}</mxGeometry></mxCell>')
    def band(self, pts, w, color, op=100, curved=True, rounded=False):
        self.line(pts, color, w, curved=curved, op=op, rounded=rounded)
    def icon(self, name, x, y, size, color=G1, sw=1.6):
        svg = open(os.path.join(ICON_DIR, name + ".svg"), encoding="utf-8").read()
        svg = svg.replace('stroke="currentColor"', f'stroke="{color}"').replace('stroke-width="2"', f'stroke-width="{sw}"')
        svg = re.sub(r'\s*class="[^"]*"', "", svg)
        b64 = base64.b64encode(svg.encode()).decode()
        self.icons.add(name)
        self.cells.append(f'<mxCell id="{self._id()}" value="" style="shape=image;imageAspect=1;aspect=fixed;image=data:image/svg+xml,{b64};" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{size}" height="{size}" as="geometry"/></mxCell>')
    def badge(self, name, cx, cy, color, r=13, isz=16, fill="#FFFFFF"):
        self.box(cx - r, cy - r, 2 * r, 2 * r, "", f"ellipse;fillColor={fill};strokeColor={color};strokeWidth=1.25;")
        self.icon(name, cx - isz / 2, cy - isz / 2, isz, color)
    def save(self, path):
        xml = (f'<mxfile><diagram name="fig"><mxGraphModel dx="800" dy="600" grid="0" gridSize="4" guides="1" page="1" pageWidth="{self.w}" pageHeight="{self.h}" background="#FFFFFF"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
               # invisible frame fixes the export crop to the print width
               + f'<mxCell id="frame" value="" style="fillColor=none;strokeColor=none;" vertex="1" parent="1"><mxGeometry x="0" y="0" width="{self.w}" height="{self.h}" as="geometry"/></mxCell>'
               + "".join(self.cells) + '</root></mxGraphModel></diagram></mxfile>')
        open(path, "w", encoding="utf-8").write(xml)
        print("wrote", path, "icons:", sorted(self.icons))
