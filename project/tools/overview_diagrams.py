"""Draws three diagrams of the SP5 framework as editable draw.io SVG files in images/.

Each file is an SVG that draw.io opens for editing: the shapes are drawn twice from one list, as SVG for the page
and as draw.io cells in the `content` attribute. Run `python3 project/tools/overview_diagrams.py` to write them.
Never edit the SVG by hand: edit the lists here and run the script again.

    sp5-framework-diagram.drawio.svg        the five P: strategy, policy, process, people, pillars, platform
    pillar-inputs-diagram.drawio.svg        what feeds contention, performance, capacity and value
    present-future-health-diagram.drawio.svg  present health and future health
"""
import os
from xml.sax.saxutils import escape, quoteattr

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INK, TEAL, TEAL_FILL, PANEL, GREY, RED, GREEN, WHITE = '#1B1F24', '#0F7B8A', '#DDF1F3', '#F6F8FB', '#8A94A6', '#D92D20', '#1A9E5C', '#FFFFFF'
BAND = '#E8EDF5'
FONT = "'Segoe UI', Helvetica, Arial, sans-serif"


class Drawing:
    def __init__(self, w, h, title, desc):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.svg, self.cells, self.n = [], [], 1

    def _id(self):
        self.n += 1
        return f'c{self.n}'

    def rect(self, x, y, w, h, fill, stroke=None, sw=1.5, dash=False, rx=10, line=None, text=None, top=False):
        """A box. text is a list of (string, size, bold, colour), centred."""
        sa = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ''
        da = ' stroke-dasharray="6 4"' if dash else ''
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{sa}{da}/>')
        style = f'rounded=1;arcSize={int(rx * 100 / min(w, h))};whiteSpace=wrap;html=1;fillColor={fill};' + \
            (f'strokeColor={stroke};strokeWidth={sw};' if stroke else 'strokeColor=none;') + ('dashed=1;' if dash else '')
        value = ''
        if text:
            self._label(x + w / 2, y, h, text, 'middle', top)
            value = self._html(text)
            style += ('verticalAlign=top;spacingTop=10;' if top else '') + f'fontSize={text[0][1]};fontColor={text[0][3]};fontStyle={1 if text[0][2] else 0};'
        self.cells.append(f'<mxCell id="{self._id()}" value={quoteattr(value)} style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def _html(self, text):
        parts = []
        for k, (s, size, bold, col) in enumerate(text):
            e = escape(s)
            parts.append(e if k == 0 else f'<font style="font-size:{size}px;font-weight:{"bold" if bold else "normal"};color:{col}">{e}</font>')
        return '<br>'.join(parts)

    def _label(self, cx, y, h, text, anchor, top=False):
        total = sum(t[1] * 1.3 for t in text)
        yy = y + 12 if top else y + (h - total) / 2
        out = []
        for s, size, bold, col in text:
            yy += size * 1.3
            out.append(f'<text x="{cx}" y="{yy - size * 0.28:.1f}" font-size="{size}" font-weight="{"bold" if bold else "normal"}" '
                       f'fill="{col}" text-anchor="{anchor}">{escape(s)}</text>')
        self.svg.append(''.join(out))
        return ''

    def label(self, x, y, text, size=16, bold=False, col=INK, anchor='start', w=None, h=None):
        """Free text. Anchor start puts x at the left edge; middle puts x at the centre."""
        w, h = w or max(40, int(len(text) * size * 0.6)), h or int(size * 1.6)
        self.svg.append(f'<text x="{x}" y="{y + h / 2 + size * 0.35:.1f}" font-size="{size}" font-weight="{"bold" if bold else "normal"}" '
                        f'fill="{col}" text-anchor="{anchor}">{escape(text)}</text>')
        left = x if anchor == 'start' else x - w / 2
        al = 'left' if anchor == 'start' else 'center'
        style = f'text;html=1;strokeColor=none;fillColor=none;align={al};verticalAlign=middle;whiteSpace=wrap;fontSize={size};fontColor={col};fontStyle={1 if bold else 0};'
        self.cells.append(f'<mxCell id="{self._id()}" value={quoteattr(escape(text))} style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{left}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def arrow(self, pts, col=GREY, width=4, dash=False, both=False, name=''):
        d = 'M ' + ' L '.join(f'{x} {y}' for x, y in pts)
        da = ' stroke-dasharray="3 6"' if dash else ''
        mk = 'ahr' if col == RED else 'ahg' if col == GREEN else 'ah'
        start = f' marker-start="url(#{mk})"' if both else ''
        self.svg.append(f'<path d="{d}" data-arrow={quoteattr(name)} fill="none" stroke="{col}" stroke-width="{width}" stroke-linecap="round" '
                        f'stroke-linejoin="round"{da}{start} marker-end="url(#{mk})"/>')
        mid = ''.join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts[1:-1])
        arr = f'<Array as="points">{mid}</Array>' if mid else ''
        style = (f'edgeStyle=none;rounded=0;html=1;endArrow=block;endFill=1;strokeColor={col};strokeWidth={width};'
                 + ('startArrow=block;startFill=1;' if both else '') + ('dashed=1;dashPattern=3 6;' if dash else ''))
        self.cells.append(f'<mxCell id="{self._id()}" value={quoteattr(escape(name))} style="{style}" edge="1" parent="1">'
                          f'<mxGeometry relative="1" as="geometry"><mxPoint x="{pts[0][0]}" y="{pts[0][1]}" as="sourcePoint"/>'
                          f'<mxPoint x="{pts[-1][0]}" y="{pts[-1][1]}" as="targetPoint"/>{arr}</mxGeometry></mxCell>')

    def save(self, name):
        model = (f'<mxfile host="app.diagrams.net"><diagram name={quoteattr(self.title)} id="{name}">'
                 f'<mxGraphModel dx="{self.w}" dy="{self.h}" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
                 f'page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" math="0" shadow="0"><root>'
                 f'<mxCell id="0"/><mxCell id="1" parent="0"/>' + ''.join(self.cells) + '</root></mxGraphModel></diagram></mxfile>')
        mk = ''.join(f'<marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="4" markerHeight="4" orient="auto-start-reverse" '
                     f'markerUnits="strokeWidth"><path d="M0 0 L10 5 L0 10 Z" fill="{c}"/></marker>'
                     for i, c in (('ah', GREY), ('ahr', RED), ('ahg', GREEN)))
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" '
                f'aria-label={quoteattr(self.title)} font-family={quoteattr(FONT)} content={quoteattr(model)}>\n'
                f'<title>{escape(self.title)}</title><desc>{escape(self.desc)}</desc>\n'
                f'<rect x="0" y="0" width="{self.w}" height="{self.h}" rx="14" fill="{WHITE}"/>\n<defs>{mk}</defs>\n')
        path = os.path.join(ROOT, 'images', name)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(head + '\n'.join(self.svg) + '\n</svg>\n')


def sp5():
    d = Drawing(1100, 760, 'SP5 framework: the five P',
                'Three layers. Business: strategy (an SLA-backed enterprise private cloud); policy (business, IT), process (Day 2, Day 0, Day 1) '
                'and people (users, IT apps, IT infra, leadership) along one timeline. Operations: the five pillars of IT operations management '
                '(availability, performance, security, capacity, value) over inventory and configuration. Architecture: the platform '
                '(management and portal; compute, storage, network; security). Policy and process point down to the pillars.')
    d.rect(0, 0, 1100, 304, PANEL, rx=0)
    d.rect(0, 304, 1100, 226, BAND, rx=0)
    d.rect(0, 530, 1100, 230, PANEL, rx=0)
    d.label(24, 14, 'Business', 20, True, GREY)
    d.label(24, 318, 'Operations', 20, True, GREY)
    d.label(24, 544, 'Architecture', 20, True, GREY)
    d.rect(230, 20, 840, 76, WHITE, TEAL, 2, text=[('Strategy', 24, True, INK), ('SLA-backed enterprise private cloud', 16, False, INK)])
    d.rect(230, 112, 250, 90, TEAL_FILL, TEAL, 2, text=[('Policy', 22, True, TEAL), ('Business | IT', 16, False, INK)])
    d.rect(820, 112, 250, 90, TEAL_FILL, TEAL, 2, text=[('Process', 22, True, TEAL), ('Day 2 → Day 0 → Day 1', 16, False, INK)])
    d.rect(520, 150, 260, 130, TEAL_FILL, TEAL, 2, text=[('People', 22, True, TEAL), ('Users | IT apps', 16, False, INK), ('IT infra | Leadership', 16, False, INK)])
    d.arrow([(490, 132), (810, 132)], GREY, 4, both=True, name='timeline')
    d.label(650, 112, 'timeline', 14, False, GREY, 'middle', 100, 22)
    d.arrow([(355, 206), (355, 316)], GREY, 6, name='Policy to the pillars')
    d.arrow([(945, 206), (945, 316)], GREY, 6, name='Process to the pillars')
    d.label(550, 326, 'The five pillars of IT operations management', 20, True, INK, 'middle', 560, 30)
    names = ('Availability', 'Performance', 'Security', 'Capacity', 'Value')
    for k, n in enumerate(names):
        x = 230 + k * 170
        d.rect(x, 372, 160, 56, TEAL_FILL, TEAL, 2.5, text=[(n, 18, True, INK)])
    d.rect(230, 444, 840, 56, WHITE, GREY, 1.5, text=[('Inventory | Configuration', 18, False, INK)])
    d.rect(230, 560, 840, 180, WHITE, TEAL, 2, top=True, text=[('Platform', 24, True, TEAL), ('System architecture of the enterprise private cloud', 16, False, INK)])
    d.rect(330, 636, 640, 96, PANEL, GREY, 1.2, top=True, text=[('Management + portal', 16, False, INK)])
    for k, n in enumerate(('Compute', 'Storage', 'Network')):
        d.rect(345 + k * 210, 670, 190, 22, WHITE, rx=4, text=[(n, 15, False, INK)])
    d.rect(345, 698, 610, 22, WHITE, rx=4, text=[('Security', 15, False, INK)])
    d.save('sp5-framework-diagram.drawio.svg')


def inputs():
    d = Drawing(1040, 600, 'Inputs to what you manage: performance, capacity and value',
                'Boxes with a white fill are inputs. Boxes with a teal fill are what you manage. Share to contention (quality of service, green dotted). '
                'Utilization to contention (causes, red dotted). Contention to performance. Utilization to capacity. Reservation to capacity. '
                'Commitment to capacity. Allocation to capacity, only in plan (dotted). Reservation becomes share. Share, reservation, commitment '
                'and allocation justify value (cost and price).')
    d.rect(0, 0, 1040, 540, PANEL, rx=14)
    W, H = 220, 70
    ins = {'Share': (40, 50), 'Reservation': (340, 50), 'Commitment': (640, 50),
           'Contention': (40, 180), 'Utilization': (340, 180), 'Allocation': (640, 180)}
    for n, (x, y) in ins.items():
        d.rect(x, y, W, H, WHITE, GREY, 2, text=[(n, 20, False, INK)])
    for n, x, sub in (('Performance', 40, None), ('Capacity', 340, None), ('Value', 640, 'Cost | Price')):
        t = [(n, 20, True, INK)] + ([(sub, 15, False, INK)] if sub else [])
        d.rect(x, 380, W, 80, TEAL_FILL, TEAL, 3, text=t)
    d.arrow([(340, 85), (260, 85)], GREY, 4, name='Reservation becomes Share')
    d.label(300, 55, 'becomes', 14, False, INK, 'middle', 80, 22)
    d.arrow([(150, 120), (150, 180)], GREEN, 4, dash=True, name='Share to Contention (quality of service)')
    d.label(166, 134, 'QoS', 14, False, INK)
    d.arrow([(340, 215), (260, 215)], RED, 4, dash=True, name='Utilization causes Contention')
    d.label(300, 185, 'causes', 14, False, INK, 'middle', 80, 22)
    d.arrow([(150, 250), (150, 380)], GREY, 4, name='Contention to Performance')
    d.arrow([(450, 250), (450, 380)], GREY, 4, name='Utilization to Capacity')
    d.arrow([(560, 70), (595, 70), (595, 415), (560, 415)], GREY, 4, name='Reservation to Capacity')
    d.arrow([(640, 100), (615, 100), (615, 435), (560, 435)], GREY, 4, name='Commitment to Capacity')
    d.arrow([(640, 225), (575, 225), (575, 395), (560, 395)], GREY, 3, dash=True, name='Allocation to Capacity, only in plan')
    d.label(515, 300, 'only in plan', 14, False, INK, 'middle', 100, 22)
    d.arrow([(750, 250), (750, 380)], GREY, 4, name='Allocation to Value')
    d.label(762, 300, 'justifies', 14, False, INK)
    d.arrow([(860, 70), (950, 70), (950, 405), (860, 405)], GREY, 4, name='Commitment to Value')
    d.arrow([(450, 50), (450, 30), (975, 30), (975, 425), (860, 425)], GREY, 4, name='Reservation to Value')
    d.arrow([(150, 50), (150, 14), (1000, 14), (1000, 445), (860, 445)], GREY, 4, name='Share to Value')
    d.label(520, 2, 'justifies', 14, False, INK, 'middle', 80, 22)
    d.rect(300, 552, 26, 26, TEAL_FILL, TEAL, 2, rx=4)
    d.label(336, 550, 'What you manage', 16)
    d.rect(560, 552, 26, 26, WHITE, GREY, 2, rx=4)
    d.label(596, 550, 'Input to what you manage', 16)
    d.save('pillar-inputs-diagram.drawio.svg')


def health():
    d = Drawing(1100, 600, 'Health: present health, future health and the sequence of a Health Check',
                'Title Health. Present health (now): reality, actual. 1 Is it up? Availability management. 2 Is it fast? Performance management. '
                '3 Is it safe? Security and compliance management. Future health: risk, potential. 4 Will it be enough? Capacity management. '
                'An arrow from now to future joins the two panels. Below them an arrow labelled the sequence of a Health Check runs left to right. '
                'A supporting information panel holds configuration and inventory.')
    d.label(20, 8, 'Health', 30, True, INK)
    d.rect(20, 60, 640, 310, TEAL_FILL, TEAL, 2.5, rx=12)
    d.rect(740, 60, 340, 310, PANEL, GREY, 2.5, rx=12)
    d.label(44, 74, 'Present health', 24, True, TEAL)
    d.label(44, 114, 'Now. Reality. Actual.', 18)
    for k, s in enumerate(('1. Is it up? Availability management.', '2. Is it fast? Performance management.', '3. Is it safe? Security and compliance management.')):
        d.rect(44, 170 + k * 62, 592, 50, WHITE, TEAL, 1.5, rx=8)
        d.label(60, 177 + k * 62, s, 19, False, INK, w=560, h=34)
    d.label(764, 74, 'Future health', 24, True, GREY)
    d.label(764, 114, 'Future. Risk. Potential.', 18)
    d.rect(764, 170, 292, 74, WHITE, GREY, 1.5, rx=8, text=[('4. Will it be enough?', 19, False, INK), ('Capacity management.', 19, False, INK)])
    d.arrow([(670, 215), (730, 215)], GREY, 8, name='Now to future')
    d.label(550, 384, 'The sequence of a Health Check', 18, True, INK, 'middle', 400, 26)
    d.arrow([(40, 424), (1060, 424)], GREY, 6, name='The sequence of a Health Check')
    d.rect(20, 450, 1060, 130, BAND, GREY, 1.5, rx=12)
    d.label(44, 460, 'Supporting information', 20, True, INK)
    d.rect(44, 505, 480, 56, WHITE, GREY, 1.5, rx=8, text=[('Configuration', 19, False, INK)])
    d.rect(560, 505, 496, 56, WHITE, GREY, 1.5, rx=8, text=[('Inventory', 19, False, INK)])
    d.save('present-future-health-diagram.drawio.svg')


def main():
    sp5()
    inputs()
    health()
    for n in ('sp5-framework-diagram', 'pillar-inputs-diagram', 'present-future-health-diagram'):
        print(f'images/{n}.drawio.svg written')


if __name__ == '__main__':
    main()
