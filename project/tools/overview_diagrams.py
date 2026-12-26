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

    def tri(self, x, y, w, h, fill):
        self.svg.append(f'<polygon points="{x},{y} {x + w},{y + h / 2} {x},{y + h}" fill="{fill}"/>')
        self.cells.append(f'<mxCell id="{self._id()}" value="" style="triangle;whiteSpace=wrap;html=1;fillColor={fill};strokeColor=none;" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    def para(self, x, y, paras, size=14, step=18, gap=10):
        """Left-aligned paragraphs; each paragraph is a list of lines. Returns the y after the last line."""
        for lines in paras:
            for ln in lines:
                self.label(x, y, ln, size, False, INK, w=int(len(ln) * size * 0.62) + 10, h=step)
                y += step
            y += gap
        return y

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
    d = Drawing(1100, 800, 'SP5 framework: the five P',
                'Three layers. Business: strategy (an SLA-backed enterprise private cloud); policy (business, IT), process (Day 2, Day 0, Day 1) '
                'and people (users, IT apps, IT infra, leadership) along one timeline. Operations: the five pillars of IT operations management '
                '(availability, performance, security, capacity, value) over inventory, configuration and sustainability. Architecture: the platform '
                '(management and portal; compute, storage, network; security). Policy and process point down to the pillars.')
    d.rect(0, 0, 1100, 304, PANEL, rx=0)
    d.rect(0, 304, 1100, 266, BAND, rx=0)
    d.rect(0, 570, 1100, 230, PANEL, rx=0)
    d.label(24, 14, 'Business', 20, True, GREY)
    d.label(24, 318, 'Operations', 20, True, GREY)
    d.label(24, 584, 'Architecture', 20, True, GREY)
    d.rect(230, 20, 840, 76, WHITE, TEAL, 2, text=[('Strategy', 24, True, INK), ('SLA-backed enterprise private cloud', 16, False, INK)])
    d.rect(230, 112, 250, 90, TEAL_FILL, TEAL, 2, text=[('Policy', 22, True, TEAL), ('Business | IT', 16, False, INK)])
    d.rect(820, 112, 250, 90, TEAL_FILL, TEAL, 2, text=[('Process', 22, True, TEAL), ('Day 2 → Day 0 → Day 1', 16, False, INK)])
    d.rect(520, 176, 260, 104, TEAL_FILL, TEAL, 2, text=[('People', 22, True, TEAL), ('Users | IT apps | IT infra | Leadership', 14, False, INK)])
    d.arrow([(490, 144), (810, 144)], GREY, 4, both=True, name='timeline, policy to process')
    d.arrow([(650, 108), (650, 176)], GREY, 4, both=True, name='timeline, strategy to people')
    d.rect(610, 130, 80, 28, PANEL, rx=4, text=[('timeline', 14, False, INK)])
    d.arrow([(355, 206), (355, 316)], GREY, 6, name='Policy to the pillars')
    d.arrow([(945, 206), (945, 316)], GREY, 6, name='Process to the pillars')
    d.label(550, 326, 'The five pillars of IT operations management for SDDC', 20, True, INK, 'middle', 640, 30)
    names = ('Availability', 'Performance', 'Security', 'Capacity', 'Value')
    for k, n in enumerate(names):
        x = 230 + k * 170
        d.rect(x, 372, 160, 56, TEAL_FILL, TEAL, 2.5, text=[(n, 18, True, INK)])
    d.rect(230, 444, 840, 56, WHITE, GREY, 1.5, text=[('Inventory | Configuration', 18, False, INK)])
    d.rect(230, 510, 840, 44, WHITE, GREY, 1.5, text=[('Sustainability', 18, False, INK)])
    d.rect(230, 600, 840, 180, WHITE, TEAL, 2, top=True, text=[('Platform', 24, True, TEAL), ('System architecture of the enterprise private cloud', 16, False, INK)])
    d.rect(330, 676, 640, 96, PANEL, GREY, 1.2, top=True, text=[('Management + portal', 16, False, INK)])
    for k, n in enumerate(('Compute', 'Storage', 'Network')):
        d.rect(345 + k * 210, 710, 190, 22, WHITE, rx=4, text=[(n, 15, False, INK)])
    d.rect(345, 738, 610, 22, WHITE, rx=4, text=[('Security', 15, False, INK)])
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
    d = Drawing(1200, 890, 'Health: what exactly is health, and why it is hard to define',
                'Title Health: what exactly is health, and why it is hard to define. Present health holds three columns, future health one. '
                'A sequence arrow across the top reads The sequence of a Health Check. Questions in order, with arrows between them: Is it up? '
                '(Availability), Is it fast? (Performance), Is it safe? (Security, Compliance), Will it be healthy? (Capacity). A description under each box. '
                'Below, Supporting Information holds Configuration and Inventory, each with its description.')
    d.label(10, 6, 'Health', 34, False, TEAL, h=48)
    d.label(10, 56, "What exactly is health, and why it's hard to define", 20, False, INK, h=30)
    d.rect(20, 110, 700, 540, PANEL, rx=0)
    d.rect(760, 110, 420, 540, PANEL, rx=0)
    d.label(370, 120, 'PRESENT HEALTH', 24, True, TEAL, 'middle', 400, 34)
    d.label(970, 120, 'FUTURE HEALTH', 24, True, TEAL, 'middle', 400, 34)
    d.rect(32, 170, 1130, 34, TEAL, rx=0, text=[('The sequence of a Health Check', 16, False, WHITE)])
    d.tri(1162, 160, 28, 54, TEAL)
    qs = ((32, 200, 'Is it up?'), (262, 200, 'Is it fast?'), (492, 200, 'Is it safe?'), (772, 390, 'Will it be healthy?'))
    for x, w, q in qs:
        d.rect(x, 224, w, 44, '#BDBDBD', rx=0, text=[(q, 19, False, INK)])
    for x in (238, 468, 718):
        d.tri(x, 235, 22, 20, INK)
    boxes = ((32, ['Availability']), (262, ['Performance']), (492, ['Security', 'Compliance']), (772, ['Capacity']))
    for x, names in boxes:
        d.rect(x, 282, 200, 62, '#D9D9D9', rx=0, text=[(n, 19, True, INK) for n in names])
    d.para(32, 356, (['Cover both workload (VM,', 'K8) availability and', 'infrastructure availability', '(VCF appliances, ESXi).'],
                    ['Any crash or unscheduled', 'downtime?'], ['Data is mostly coming', 'from logs, not metrics.']))
    d.para(262, 356, (['Cover both actual slowness', '(contention) and primary', 'cause of contention (very', 'high consumption).'],
                     ['It should show trend over', 'time.'], ['Use both KPI and SLA.']))
    d.para(492, 356, (['Cover security, audit, and', 'compliance.'], ['Are we being attacked?', 'Any undesirable activities?', 'Do we meet regulatory', 'compliance?'],
                     ['Data needs to be from', 'logs, events, and metrics.']))
    d.para(772, 356, (['Cover rightsizing, reclamation and capacity planning', '(What If, Commit). It should show trend over time.'],
                     ["What's the overall capacity? Is there imbalance?", 'Should we rebalance?']))
    d.rect(20, 670, 1160, 200, PANEL, rx=0)
    d.label(600, 680, 'Supporting Information', 24, True, TEAL, 'middle', 500, 34)
    d.rect(60, 740, 200, 62, '#D9D9D9', rx=0, text=[('Configuration', 19, True, INK)])
    d.para(272, 730, (['Cover 4 types of settings issue (incorrect,', 'outdated, complex, and suboptimal).'], ['Focus on most urgent issue.'],
                     ['Tech Debt. Keep up with versions to remain', 'supported.']), 14, 18, 6)
    d.rect(640, 740, 200, 62, '#D9D9D9', rx=0, text=[('Inventory', 19, True, INK)])
    d.para(852, 730, (['Cover movement in the inventory over time,', 'not just the present situation.'],
                     ['Is the environment dynamics matching', 'expectation?']), 14, 18, 6)
    d.save('present-future-health-diagram.drawio.svg')


def main():
    sp5()
    inputs()
    health()
    for n in ('sp5-framework-diagram', 'pillar-inputs-diagram', 'present-future-health-diagram'):
        print(f'images/{n}.drawio.svg written')


if __name__ == '__main__':
    main()
