"""Generate the hybrid cloud topology as topology.png and topology.drawio.

Usage: python build_diagram.py   (requires matplotlib)
Nodes are defined once and rendered to both formats.
"""
import textwrap
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HEIGHT = 70  # canvas height in layout units

# (id, label, x, y, w, h, fill colour, kind)
ZONES = [
    ("dmz", "DMZ  10.0.10.0/24", 34, 48, 28, 20, "#fff2cc", "zone"),
    ("internal", "Internal Network", 34, 2, 28, 42, "#dae8fc", "zone"),
    ("vpc", "Cloud VPC  10.1.0.0/16", 80, 2, 19, 66, "#d5e8d4", "zone"),
]
NODES = [
    ("internet", "Internet", 1, 30, 13, 10, "#f8cecc", "node"),
    ("fw1", "FW1 Perimeter NGFW + Inline IPS", 18, 30, 12, 10, "#e1d5e7", "node"),
    ("waf", "Reverse Proxy + WAF", 36, 52, 12, 8, "#ffffff", "node"),
    ("mail", "Mail Gateway + Sandbox", 50, 52, 11, 8, "#ffffff", "node"),
    ("users", "User LAN 10.0.20.0/24 (EDR)", 36, 34, 24, 6, "#ffffff", "node"),
    ("fw2", "FW2 Internal Segmentation + NIDS", 36, 26, 24, 5, "#e1d5e7", "node"),
    ("app", "App Servers 10.0.30.0/24 (HIDS)", 36, 18, 24, 6, "#ffffff", "node"),
    ("db", "Database 10.0.40.0/24 (HIDS)", 36, 10, 24, 6, "#ffffff", "node"),
    ("soc", "SOC / SIEM 10.0.99.0/24", 36, 3, 24, 5, "#ffffff", "node"),
    ("vpn", "IPsec VPN Gateway", 66, 30, 10, 10, "#e1d5e7", "node"),
    ("alb", "ALB + Cloud WAF 10.1.0.0/24 (public)", 82, 52, 15, 8, "#ffffff", "node"),
    ("capp", "App subnet 10.1.1.0/24 (SG, HIDS)", 82, 34, 15, 8, "#ffffff", "node"),
    ("cdb", "Data subnet 10.1.2.0/24 (SG)", 82, 18, 15, 8, "#ffffff", "node"),
    ("mirror", "Traffic Mirroring -> Cloud NIDS", 82, 6, 15, 7, "#ffffff", "node"),
]
EDGES = [
    ("internet", "fw1"), ("fw1", "waf"), ("fw1", "mail"), ("fw1", "users"),
    ("users", "fw2"), ("fw2", "app"), ("app", "db"), ("app", "soc"),
    ("fw2", "vpn"), ("vpn", "capp"), ("alb", "capp"), ("capp", "cdb"),
    ("capp", "mirror"),
]
BY_ID = {n[0]: n for n in ZONES + NODES}


def centre(node_id):
    _, _, x, y, w, h, _, _ = BY_ID[node_id]
    return x + w / 2, y + h / 2


def draw_png(path="topology.png"):
    fig, ax = plt.subplots(figsize=(16, 11))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, HEIGHT)
    ax.axis("off")
    for a, b in EDGES:
        (x1, y1), (x2, y2) = centre(a), centre(b)
        ax.plot([x1, x2], [y1, y2], color="#555555", lw=1.5, zorder=1)
    for _, label, x, y, w, h, fill, kind in ZONES + NODES:
        is_zone = kind == "zone"
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.2", fc=fill, ec="#333333",
            lw=1.5, ls="--" if is_zone else "-", zorder=0 if is_zone else 2))
        wrapped = "\n".join(textwrap.wrap(label, 24))
        ax.text(x + w / 2, y + h - 1 if is_zone else y + h / 2, wrapped,
                ha="center", va="top" if is_zone else "center",
                fontsize=9, weight="bold" if is_zone else "normal", zorder=3)
    ax.set_title("Hybrid Cloud Layered Defense - Network Topology", fontsize=14)
    fig.savefig(path, dpi=150, bbox_inches="tight")


def draw_drawio(path="topology.drawio"):
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for nid, label, x, y, w, h, fill, kind in ZONES + NODES:
        style = f"rounded=1;whiteSpace=wrap;html=1;fillColor={fill};strokeColor=#333333;"
        if kind == "zone":
            style += "dashed=1;verticalAlign=top;fontStyle=1;"
        cells.append(
            f'<mxCell id="{nid}" value="{escape(label)}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x * 10}" y="{(HEIGHT - y - h) * 10}" width="{w * 10}" '
            f'height="{h * 10}" as="geometry"/></mxCell>')
    for i, (a, b) in enumerate(EDGES):
        cells.append(
            f'<mxCell id="e{i}" style="endArrow=none;html=1;" edge="1" parent="1" '
            f'source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    xml = ('<mxfile><diagram name="Topology"><mxGraphModel><root>'
           + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)


if __name__ == "__main__":
    draw_png()
    draw_drawio()
    print("Wrote topology.png and topology.drawio")
