#!/usr/bin/env python3
import argparse
import hashlib
import html
import json
import os
import re
import sys

ALLOWED_TAGS = {
    "div", "p", "span", "h1", "details", "summary",
    "strong", "em", "sub", "sup", "br"
}

SAMPLE_MARKDOWN = r"""---
title: 2.3 COMPUTER ARCHITECTURE & HARDWARE SYSTEMS
subtitle: ALU Pipelines, Cache Hierarchy & Sub-Threshold Adiabatic CMOS Logic
badge_left: TRACK C // REALM 2.3 + ABSTRACT H-2
badge_mid: STANDARDS: IEEE 754-2019 • RISC-V ISA • ISO 80000-13
badge_right: LANDAUER LIMIT: k_B T ln 2
primary_hex: #4f46e5
accent_hex: #f59e0b
bg_hex: #050714
footer_nav: ← 2.2 Mechanical & Thermal | Current: 2.3 Computer Architecture | Next: 2.4 Telecommunications →
---

## Thesis
Recycling capacitive gate charge via trapezoidal clock waveforms in adiabatic CMOS logic bypasses the standard 0.5 CV² dissipation limit, reducing dynamic switching entropy toward the Landauer thermodynamic bound.

## Equations
- **01. DYNAMIC CMOS DISSIPATION**: P_dyn = alpha * C_L * V_DD² * f_clk  |  E_sw = 0.5 * C_L * V_DD²
- **02. ADIABATIC CHARGING DISSIPATION**: E_adiabatic = (2 * R * C / T_ramp) * C * V_DD²  (As T_ramp >> RC, E -> 0)
- **03. LANDAUER ERASURE BOUND**: E_min = k_B * T * ln(2) ≈ 2.87e-21 J at T = 300 K

## Gates
### [ STATE q0: CONVENTIONAL ABRUPT CMOS ] | ENGAGE ADIABATIC TRAPEZOIDAL CLOCK
```text
Abrupt Step Clock (T_ramp -> 0):
V_DD ──┐           ┌──   Full 0.5 * C * V_DD² dissipated as Joule heat across PMOS channel
0 V    └───────────┘     Entropy generated per bit erasure: dS >= k_B * ln(2)
```

### [ STATE q1: 4-PHASE ADIABATIC RECOVERY ] | INSPECT PIPELINE STAGES
```text
Trapezoidal Ramp Clock (T_ramp >> RC):
V_DD     /‾‾‾‾‾\         Charge flows back into resonant LC clock tank during discharge
0 V  ___/       \___     Energy loss scales inversely with ramp duration: E ~ (RC / T_ramp)
```

## Isomorphisms

- Abstract 0.1 (Signed Zero ±0 & IEEE 754) | Floating-Point ALU & Register File | Exact IEEE 754-2019 bit-level representation of +0.0, -0.0, NaN, and subnormals
- Abstract 0.2 (Laminar Flow Re < 2300) | Hazard-Free 5-Stage RISC-V Pipeline | Orthogonal instruction execution (IF/ID/EX/MEM/WB) with zero pipeline stalls
- Article II (Turbulence -> Bits & Heat) | Irreversible Gate Erasure vs. Reversible Toffoli Gates | Landauer bound E_min = k_B T ln(2) linking Shannon entropy to Joule heat

## Tree

```text
2.3 COMPUTER ARCHITECTURE & HARDWARE SYSTEMS (IEEE 754 / ISO 80000-13)
├── 2.3.1 Instruction Set Architecture & Pipelined Datapaths (RISC-V RV32I/RV64I)
├── 2.3.2 Memory Hierarchy & Cache Coherence Protocols (MESI / MOESI State Machines)
├── 2.3.3 Sub-Threshold & Adiabatic CMOS Logic (Abstract H-2: SkyWater 130nm PDK)
└── 2.3.4 Hardware Verification & Formal Model Checking (SystemVerilog / SymbiYosys)
```
"""
def esc(text: str) -> str:
    return html.escape(text.strip(), quote=False).replace("$", "&#36;")
def verify_wp_kses(block: str, part_num: int) -> str:
    if re.search(r"<!--|<script|<style|<svg|on\w+\s*=", block, re.IGNORECASE):
        raise ValueError(f"[Part {part_num}] wp_kses error: forbidden tag, comment, or JS handler.")
    for tag in re.findall(r"</?([a-zA-Z0-9]+)", block):
        if tag.lower() not in ALLOWED_TAGS:
            raise ValueError(f"[Part {part_num}] wp_kses error: unapproved tag <{tag}>.")
    return hashlib.sha256(block.encode("utf-8")).hexdigest()[:12]
def parse_markdown(raw: str) -> dict:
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
    fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.DOTALL)
    if fm_match:
        fm_block, body = fm_match.group(1), fm_match.group(2)
        for line in fm_block.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                key = k.strip().lower()
                if key in meta:
                    meta[key] = v.strip()
    else:
        body = raw
    sections = {}
    current_sec = None
    for line in body.splitlines():
        sec_m = re.match(r"^##\s+(.+)$", line.strip())
        if sec_m:
            current_sec = sec_m.group(1).strip().lower()
            sections[current_sec] = []
        elif current_sec is not None:
            sections[current_sec].append(line)
    thesis = " ".join(l.strip() for l in sections.get("thesis", []) if l.strip())
    equations = []
    for line in sections.get("equations", []):
        m = re.match(r"^-\s+\*\*(.+?)\*\*:\s*(.+)$", line.strip())
        if m:
            equations.append({"label": m.group(1).strip(), "formula": m.group(2).strip()})
        elif "|" in line and line.strip().startswith("-"):
            lbl, frm = line.strip()[1:].split("|", 1)
            equations.append({"label": lbl.strip(), "formula": frm.strip()})
    gates = []
    gate_lines = sections.get("gates", [])
    cur_gate = None
    in_code = False
    for line in gate_lines:
        h3 = re.match(r"^###\s+(.+)$", line.strip())
        if h3:
            if cur_gate:
                gates.append(cur_gate)
            header = h3.group(1).strip()
            if "|" in header:
                st, act = [p.strip() for p in header.split("|", 1)]
            else:
                st, act = header, "EXPAND STATE"
            cur_gate = {"state": st, "action": act, "ascii": []}
            in_code = False
        elif line.strip().startswith("```"):
            in_code = not in_code
        elif cur_gate is not None:
            if in_code or line.strip():
                cur_gate["ascii"].append(line)
    if cur_gate:
        gates.append(cur_gate)
    isomorphisms = []
    for line in sections.get("isomorphisms", []):
        clean = re.sub(r"\*\*", "", line.strip())
        if clean.startswith("-"):
            clean = clean[1:].strip()
        parts = [p.strip() for p in clean.split("|")]
        if len(parts) == 3:
            isomorphisms.append({"domain_a": parts[0], "domain_b": parts[1], "invariant": parts[2]})
    tree_lines = [l for l in sections.get("tree", []) if not l.strip().startswith("```")]
    tree_text = "\n".join(tree_lines).strip()
    return {
        "meta": meta,
        "thesis": thesis,
        "equations": equations,
        "gates": [{"state": g["state"], "action": g["action"], "ascii": "\n".join(g["ascii"]).strip()} for g in gates],
        "isomorphisms": isomorphisms,
        "tree": tree_text
    }
def compile_html_parts(data: dict) -> list:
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
        f'<span style="color:{a}">▶ {esc(g["action"])}</span></summary>'
        f'<div style="margin-top:10px;padding:16px;background:#030610;border:2px solid {a};'
        f'border-radius:12px;overflow:scroll;white-space:pre;font-family:\'Courier New\',monospace;'
        f'font-size:13px;line-height:1.4;color:#6ee7b7">{esc(g["ascii"])}</div>'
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
        f'<div style="width:26%;font-weight:bold;color:#93c5fd;font-size:13.5px">{esc(r["domain_a"])}</div>'
        f'<div style="width:28%;color:#e2e8f0;font-size:13.5px">{esc(r["domain_b"])}</div>'
        f'<div style="width:46%;font-family:\'Courier New\',monospace;font-size:12.5px;color:#fde68a">'
        f'{esc(r["invariant"])}</div></div>'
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
        f'{esc(data["tree"])}</div></details>'
        f'<p style="margin:0;font-size:13.5px;color:#bfdbfe;text-align:center">'
        f'<strong>{esc(m["footer_nav"])}</strong></p></div></div>'
    )
    return [part_1, part_2, part_3, part_4, part_5]
def main():
    parser = argparse.ArgumentParser(description="Abstract S-1: Markdown & JSON -> 5-Part wp_kses HTML CLI")
    parser.add_argument("input_file", nargs="?", help="Path to .md or .json Codex source file")
    parser.add_argument("--init-md", metavar="FILE", help="Generate a starter Markdown template")
    parser.add_argument("--init-json", metavar="FILE", help="Generate a starter JSON template")
    parser.add_argument("--out", default="dist_codex", help="Output folder (default: dist_codex)")
    args = parser.parse_args()
    if args.init_md:
        with open(args.init_md, "w", encoding="utf-8") as f:
            f.write(SAMPLE_MARKDOWN)
        print(f"[OK] Markdown starter written to: {args.init_md}")
        return
    if args.init_json:
        parsed_sample = parse_markdown(SAMPLE_MARKDOWN)
        with open(args.init_json, "w", encoding="utf-8") as f:
            json.dump(parsed_sample, f, indent=2, ensure_ascii=False)
        print(f"[OK] JSON starter written to: {args.init_json}")
        return
    if not args.input_file:
        parser.print_help()
        sys.exit(1)
    with open(args.input_file, "r", encoding="utf-8") as f:
        raw_content = f.read()
    if args.input_file.lower().endswith(".json"):
        data = json.loads(raw_content)
    else:
        data = parse_markdown(raw_content)
    parts = compile_html_parts(data)
    os.makedirs(args.out, exist_ok=True)
    bundle_lines = []
    for idx, block in enumerate(parts, start=1):
        digest = verify_wp_kses(block, idx)
        part_path = os.path.join(args.out, f"part_{idx}.html")
        with open(part_path, "w", encoding="utf-8") as out_f:
            out_f.write(block)
        bundle_lines.append(f"=== PART {idx} OF 5 (sha256:{digest}) ===\n{block}\n")
        print(f"[VERIFIED wp_kses] {part_path} | sha256:{digest}")
    bundle_path = os.path.join(args.out, "all_5_parts_bundle.txt")
    with open(bundle_path, "w", encoding="utf-8") as bf:
        bf.write("\n".join(bundle_lines))
    print(f"[BUNDLE READY] {bundle_path}")
if __name__ == "__main__":
    main()
