#!/usr/bin/env python3
import argparse
import hashlib
import html
import os
import re
import sys

ALLOWED_TAGS = {
    "div", "p", "span", "h1", "details", "summary",
    "strong", "em", "sub", "sup", "br"
}

SAMPLE_TEMPLATE = """[META]
title: 2.2 MECHANICAL, THERMAL & MANUFACTURING ENGINEERING
subtitle: Multilayer PCB Lamination, Micro-Vias & Solid-State Peltier Cooling
badge_left: TRACK C // REALM 2.2 + ABSTRACT H-3
badge_mid: STANDARDS: ISO 80000-4 & 5 • IPC-2221 • IEEE
badge_right: FOURIER HEAT: q = -k∇T
primary_hex: #0d9488
accent_hex: #f59e0b
bg_hex: #041014
footer_nav: ← 2.1 Electrical Engineering | Current: 2.2 Mechanical & Thermal | Next: 2.3 Computer Architecture →

[THESIS]
Pairing Bismuth Telluride (Bi2Te3) Peltier thermoelectric coolers with high-conductivity copper thermal spreaders and PID PWM governors eliminates mechanical fan turbulence while maintaining steady-state junction temperatures below 65 C.

[EQUATIONS]
01. FOURIER LAW OF THERMAL CONDUCTION | q = -k ∇T  |  R_th = ΔT / P_dissipated
02. PELTIER SEEBECK HEAT PUMPING | Q_c = α I T_c - 0.5 I² R - K ΔT

[GATES]
GATE: [ STATE q0: PASSIVE CONDUCTION BASELINE ] | ACTION: ENGAGE PELTIER PID LOOP
q0 (PWM = 0%):   Passive Al heatsink | T_junction = 78.4 C | Thermal throttling active
q1 (PWM = 62%):  Bi2Te3 active pump | T_junction = 54.1 C | Steady-state laminar cooling

[ISOMORPHISMS]
Abstract 0.1 (Meniscus ∂Ω) | Solid-State Bi2Te3 Peltier Junction | Boundary flux continuity: -k1(∂T1/∂n) = -k2(∂T2/∂n)
Abstract 0.2 (Laminar Re < 2300) | Fanless Solid-State Chassis | Elimination of Navier-Stokes advection turbulence

[TREE]
2.2 MECHANICAL, THERMAL & MANUFACTURING ENGINEERING (ISO 80000-4 / IPC-2221)
├── 2.2.1 Continuum Solid Mechanics & Stress Tensors
├── 2.2.2 Conductive & Thermoelectric Heat Transfer (Abstract H-3)
└── 2.2.3 Multilayer PCB Lamination & Micro-Via Fabrication
"""


def esc(text: str) -> str:
    return html.escape(text.strip(), quote=False).replace("$", "&#36;")


def esc_pre(text: str) -> str:
    # Keep leading spaces so ASCII diagrams stay aligned
    return html.escape(text.strip("\n").rstrip(), quote=False).replace("$", "&#36;")


def validate_wp_kses(block: str, part_num: int) -> str:
    if re.search(r"<!--|<script|<style|<svg|<[^<>]*[\s/\"']on\w+\s*=", block, re.IGNORECASE):
        raise ValueError(f"[Part {part_num}] Forbidden tag, HTML comment, or JS attribute detected.")
    for tag in re.findall(r"</?([a-zA-Z0-9]+)", block):
        if tag.lower() not in ALLOWED_TAGS:
            raise ValueError(f"[Part {part_num}] Unapproved wp_kses tag: <{tag}>")
    return hashlib.sha256(block.encode("utf-8")).hexdigest()[:12]


def parse_codex_text(raw_text: str) -> dict:
    sections = {"META": [], "THESIS": [], "EQUATIONS": [], "GATES": [], "ISOMORPHISMS": [], "TREE": []}
    current = None
    for line in raw_text.splitlines():
        header = re.match(r"^\[([A-Z]+)\]\s*$", line.strip())
        if header and header.group(1) in sections:
            current = header.group(1)
            continue
        if current is not None:
            sections[current].append(line)

    meta = {
        "title": "CODEX MODULE",
        "subtitle": "Formal Engineering & Mathematical Specification",
        "badge_left": "TRACK C // CODEX",
        "badge_mid": "ISO/IEC 80000 • IEEE • APS",
        "badge_right": "1200PX LAMINAR",
        "primary_hex": "#2563eb",
        "accent_hex": "#f59e0b",
        "bg_hex": "#040814",
        "footer_nav": "Codex Mathematica, Physica & Tekhne"
    }
    for line in sections["META"]:
        if ":" in line:
            k, v = line.split(":", 1)
            key = k.strip().lower()
            if key in meta:
                meta[key] = v.strip()

    thesis = " ".join(l.strip() for l in sections["THESIS"] if l.strip())

    equations = []
    for line in sections["EQUATIONS"]:
        if "|" in line:
            parts = [p.strip() for p in line.split("|", 1)]
            equations.append({"label": parts[0], "formula": parts[1]})

    gates = []
    active_gate = None
    for line in sections["GATES"]:
        if line.strip().startswith("GATE:"):
            if active_gate:
                gates.append(active_gate)
            header_body = line.strip()[5:].strip()
            if "|" in header_body:
                st, act = [p.strip() for p in header_body.split("|", 1)]
                act = re.sub(r"^ACTION:\s*", "", act, flags=re.IGNORECASE)
            else:
                st, act = header_body, "EXPAND STATE"
            active_gate = {"state": st, "action": act, "lines": []}
        elif active_gate is not None:
            active_gate["lines"].append(line)
    if active_gate:
        gates.append(active_gate)

    isomorphisms = []
    for line in sections["ISOMORPHISMS"]:
        parts = [p.strip() for p in line.split("|", 2)]
        if len(parts) == 3:
            isomorphisms.append({"a": parts[0], "b": parts[1], "inv": parts[2]})

    tree_text = "\n".join(sections["TREE"]).strip("\n").rstrip()

    return {
        "meta": meta,
        "thesis": thesis,
        "equations": equations,
        "gates": gates,
        "isomorphisms": isomorphisms,
        "tree": tree_text
    }


def compile_blocks(data: dict) -> list:
    m = data["meta"]
    p, a, bg = m["primary_hex"], m["accent_hex"], m["bg_hex"]

    shader = (
        f"background-color:{bg};"
        f"background-image:radial-gradient(circle at 20% 20%,{p}44 0%,transparent 46%),"
        f"radial-gradient(circle at 80% 20%,{a}44 0%,transparent 46%),"
        f"repeating-conic-gradient(from 19deg at 50% 50%,{p}12 0deg 17deg,{a}10 17deg 37deg,{bg}f5 37deg 61deg);"
    )

    part_1 = (
        f'<div style="position:relative;z-index:1;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:24px auto 0 auto;padding:36px 44px 24px 44px;box-sizing:border-box;{shader}'
        f'border-top:8px double {a};border-left:8px double {p};border-right:8px double {p};'
        f'border-radius:170px 170px 20px 20px / 105px 105px 20px 20px;color:#f8fafc;'
        f'font-family:Georgia,\'Times New Roman\',serif">'
        f'<div style="border:3px solid {p};border-radius:135px 135px 16px 16px;padding:26px 32px;'
        f'background:rgba(4,8,20,0.95);display:flex;flex-direction:column;align-items:center">'
        f'<div style="width:100%;display:flex;justify-content:space-between;align-items:center;'
        f'border:2px dashed {a};border-radius:999px;padding:8px 22px;font-family:\'Courier New\',monospace;'
        f'font-size:12px;margin-bottom:18px;box-sizing:border-box">'
        f'<span style="color:#93c5fd;font-weight:bold">{esc(m["badge_left"])}</span>'
        f'<span style="color:#fde68a">{esc(m["badge_mid"])}</span>'
        f'<span style="color:#6ee7b7">{esc(m["badge_right"])}</span></div>'
        f'<h1 style="margin:0 0 10px 0;font-size:31px;text-align:center;color:#fef3c7">'
        f'{esc(m["title"])}</h1>'
        f'<p style="margin:0 0 18px 0;text-align:center;font-style:italic;font-size:15.5px;color:#bfdbfe">'
        f'{esc(m["subtitle"])}</p>'
        f'<div style="width:100%;padding:16px 22px;background:#030610;border:2px solid {a};'
        f'border-radius:14px;box-sizing:border-box">'
        f'<p style="margin:0;font-size:14.5px;line-height:1.65;color:#e2e8f0">{esc(data["thesis"])}</p>'
        f'</div></div></div>'
    )

    eq_html = "".join(
        f'<div style="padding:14px 18px;background:#030610;border-left:5px solid {a};border-radius:10px;margin-bottom:10px">'
        f'<p style="margin:0 0 5px 0;font-family:\'Courier New\',monospace;font-size:12.5px;color:{a};font-weight:bold">'
        f'{esc(eq["label"])}</p>'
        f'<p style="margin:0;font-family:\'Courier New\',monospace;font-size:14.5px;color:#f8fafc">'
        f'{esc(eq["formula"])}</p></div>'
        for eq in data["equations"]
    )
    part_2 = (
        f'<div style="position:relative;z-index:2;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:0 auto;padding:12px 44px 20px 44px;box-sizing:border-box;background-color:{bg};'
        f'border-left:8px double {p};border-right:8px double {p};color:#f8fafc">'
        f'<div style="border:2px solid {p};border-radius:16px;padding:22px 26px;background:rgba(8,14,34,0.96)">'
        f'{eq_html}</div></div>'
    )

    gates_html = "".join(
        f'<details style="width:100%;height:auto;box-sizing:border-box;margin-bottom:12px">'
        f'<summary style="list-style:none;cursor:pointer;outline:none;background:#020617;'
        f'border:2px solid {p};border-radius:12px;padding:13px 18px;color:#93c5fd;'
        f'font-family:\'Courier New\',monospace;font-size:13.5px;font-weight:bold;'
        f'display:flex;justify-content:space-between;align-items:center">'
        f'<span>{esc(g["state"])}</span>'
        f'<span style="color:{a}">&#9654; {esc(g["action"])}</span></summary>'
        f'<div style="margin-top:10px;padding:16px;background:#030610;border:2px solid {a};'
        f'border-radius:12px;overflow:scroll;white-space:pre;font-family:\'Courier New\',monospace;'
        f'font-size:13px;line-height:1.4;color:#6ee7b7">{esc_pre(chr(10).join(g["lines"]))}</div>'
        f'</details>'
        for g in data["gates"]
    )
    part_3 = (
        f'<div style="position:relative;z-index:2;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:0 auto;padding:12px 44px 20px 44px;box-sizing:border-box;background-color:{bg};'
        f'border-left:8px double {p};border-right:8px double {p};color:#f8fafc">'
        f'<div style="border:2px solid {a};border-radius:16px;padding:22px 26px;background:rgba(4,8,20,0.96)">'
        f'{gates_html}</div></div>'
    )

    iso_html = "".join(
        f'<div style="display:flex;justify-content:space-between;gap:14px;padding:12px 16px;'
        f'background:#030610;border-left:4px solid {p};border-radius:8px;margin-bottom:10px">'
        f'<div style="width:26%;font-weight:bold;color:#93c5fd;font-size:13.5px">{esc(r["a"])}</div>'
        f'<div style="width:28%;color:#e2e8f0;font-size:13.5px">{esc(r["b"])}</div>'
        f'<div style="width:46%;font-family:\'Courier New\',monospace;font-size:12.5px;color:#fde68a">'
        f'{esc(r["inv"])}</div></div>'
        for r in data["isomorphisms"]
    )
    part_4 = (
        f'<div style="position:relative;z-index:2;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:0 auto;padding:12px 44px 20px 44px;box-sizing:border-box;background-color:{bg};'
        f'border-left:8px double {p};border-right:8px double {p};'
        f'font-family:Georgia,\'Times New Roman\',serif;color:#f8fafc">'
        f'<div style="border:2px solid {p};border-radius:16px;padding:22px 26px;background:rgba(8,14,34,0.96)">'
        f'{iso_html}</div></div>'
    )

    part_5 = (
        f'<div style="position:relative;z-index:1;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:0 auto 36px auto;padding:12px 44px 36px 44px;box-sizing:border-box;background-color:{bg};'
        f'border-left:8px double {p};border-right:8px double {p};border-bottom:8px double {a};'
        f'border-radius:0 0 170px 170px / 0 0 105px 105px;color:#f8fafc;'
        f'font-family:Georgia,\'Times New Roman\',serif">'
        f'<div style="border:3px solid {p};border-radius:16px 16px 135px 135px;padding:24px 30px;'
        f'background:rgba(6,12,28,0.96);display:flex;flex-direction:column;align-items:center">'
        f'<details style="width:100%;height:auto;margin-bottom:18px;border:2px solid {a};'
        f'border-radius:12px;padding:12px 18px;background:#030610;box-sizing:border-box">'
        f'<summary style="list-style:none;cursor:pointer;outline:none;text-align:center;'
        f'font-family:\'Courier New\',monospace;font-size:13.5px;font-weight:bold;color:#fde68a">'
        f'EXPAND COMPLETE CLASSIFICATION TREE (HEIGHT: AUTO)</summary>'
        f'<div style="margin-top:12px;padding:14px;overflow:scroll;white-space:pre;'
        f'font-family:\'Courier New\',monospace;font-size:13px;line-height:1.5;color:#bae6fd">'
        f'{esc_pre(data["tree"])}</div></details>'
        f'<p style="margin:0;font-size:13.5px;color:#bfdbfe;text-align:center">'
        f'<strong>{esc(m["footer_nav"])}</strong></p></div></div>'
    )

    return [part_1, part_2, part_3, part_4, part_5]


def main():
    parser = argparse.ArgumentParser(description="Abstract S-1: Zero-JS wp_kses 1200px HTML CLI Compiler")
    parser.add_argument("--init", metavar="FILE", help="Create a starter clean-text Codex template file")
    parser.add_argument("--compile", metavar="FILE", help="Compile clean-text file into 5 wp_kses HTML blocks")
    parser.add_argument("--out", default="dist_codex", help="Output directory (default: dist_codex)")
    args = parser.parse_args()

    if args.init:
        with open(args.init, "w", encoding="utf-8") as f:
            f.write(SAMPLE_TEMPLATE)
        print(f"[OK] Created template: {args.init}")
        return

    if args.compile:
        with open(args.compile, "r", encoding="utf-8") as f:
            parsed = parse_codex_text(f.read())
        blocks = compile_blocks(parsed)
        os.makedirs(args.out, exist_ok=True)
        for idx, html_part in enumerate(blocks, start=1):
            digest = validate_wp_kses(html_part, idx)
            path = os.path.join(args.out, f"part_{idx}.html")
            with open(path, "w", encoding="utf-8") as out_f:
                out_f.write(html_part)
            print(f"[VERIFIED wp_kses] {path} ({len(html_part.splitlines())} lines | sha256:{digest})")
        return

    parser.print_help()


if __name__ == "__main__":
    main()
