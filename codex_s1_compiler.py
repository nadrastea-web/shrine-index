import html
import json
import os
import re


ALLOWED_TAGS = {
    "div", "p", "span", "h1", "details", "summary",
    "strong", "em", "sub", "sup", "br"
}


def sanitize_text(raw_text: str) -> str:
    escaped = html.escape(raw_text, quote=False)
    escaped = escaped.replace("$", "&#36;")
    return escaped


def verify_wp_kses_invariance(html_block: str) -> bool:
    if re.search(r"<!--|<script|<style|<svg|<[^<>]*[\s/\"']on\w+\s*=", html_block, re.IGNORECASE):
        raise ValueError("wp_kses violation: forbidden tag, comment, or inline event detected.")
    found_tags = re.findall(r"</?([a-zA-Z0-9]+)", html_block)
    for tag in found_tags:
        if tag.lower() not in ALLOWED_TAGS:
            raise ValueError(f"wp_kses violation: unapproved HTML tag <{tag}>.")
    return True


def build_conic_shader(primary_hex: str, accent_hex: str, bg_hex: str, prime_angles=(17, 19, 37, 61)) -> str:
    a0, a1, a2, a3 = prime_angles
    return (
        f"background-color:{bg_hex};"
        f"background-image:radial-gradient(circle at 20% 20%,{primary_hex}44 0%,transparent 48%),"
        f"radial-gradient(circle at 80% 20%,{accent_hex}44 0%,transparent 48%),"
        f"repeating-conic-gradient(from {a1}deg at 50% 50%,"
        f"{primary_hex}14 0deg {a0}deg,{accent_hex}12 {a0}deg {a2}deg,{bg_hex}f5 {a2}deg {a3}deg);"
    )


def render_moore_gate(state_label: str, action_label: str, payload_ascii: str, border_hex: str, text_hex: str) -> str:
    safe_state = sanitize_text(state_label)
    safe_action = sanitize_text(action_label)
    safe_payload = sanitize_text(payload_ascii)
    return (
        f'<details style="width:100%;height:auto;box-sizing:border-box;margin-bottom:14px">'
        f'<summary style="list-style:none;cursor:pointer;outline:none;background:#020617;'
        f'border:2px solid {border_hex};border-radius:12px;padding:14px 20px;color:{text_hex};'
        f'font-family:\'Courier New\',monospace;font-size:13.5px;font-weight:bold;'
        f'display:flex;justify-content:space-between;align-items:center">'
        f'<span>{safe_state}</span>'
        f'<span style="color:#fbbf24">&#9654; {safe_action}</span>'
        f'</summary>'
        f'<div style="margin-top:12px;padding:18px;background:#030610;border:2px solid {border_hex};'
        f'border-radius:12px;overflow:scroll;white-space:pre;font-family:\'Courier New\',monospace;'
        f'font-size:13px;line-height:1.4;color:#e2e8f0">{safe_payload}</div>'
        f'</details>'
    )


def compile_codex_module(spec: dict, output_dir: str = "codex_build") -> list:
    os.makedirs(output_dir, exist_ok=True)
    p_hex = spec["palette"]["primary"]
    a_hex = spec["palette"]["accent"]
    b_hex = spec["palette"]["background"]
    shader_css = build_conic_shader(p_hex, a_hex, b_hex)

    part_1 = (
        f'<div style="position:relative;z-index:1;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:24px auto 0 auto;padding:36px 44px 24px 44px;box-sizing:border-box;{shader_css}'
        f'border-top:8px double {a_hex};border-left:8px double {p_hex};border-right:8px double {p_hex};'
        f'border-radius:160px 160px 20px 20px / 100px 100px 20px 20px;color:#f8fafc;'
        f'font-family:Georgia,\'Times New Roman\',serif">'
        f'<div style="border:3px solid {p_hex};border-radius:130px 130px 16px 16px;padding:26px 32px;'
        f'background:rgba(4,8,20,0.94);display:flex;flex-direction:column;align-items:center">'
        f'<h1 style="margin:0 0 12px 0;font-size:32px;text-align:center;color:#fef3c7">'
        f'{sanitize_text(spec["title"])}</h1>'
        f'<p style="margin:0;max-width:920px;text-align:center;font-size:15.5px;line-height:1.65;color:#cbd5e1">'
        f'{sanitize_text(spec["thesis"])}</p>'
        f'</div></div>'
    )

    eq_cards = "".join(
        f'<div style="padding:14px 18px;background:#030610;border-left:5px solid {a_hex};border-radius:10px;margin-bottom:10px">'
        f'<p style="margin:0 0 4px 0;font-family:\'Courier New\',monospace;font-size:12.5px;color:{a_hex};font-weight:bold">'
        f'{sanitize_text(eq["label"])}</p>'
        f'<p style="margin:0;font-family:\'Courier New\',monospace;font-size:14.5px;color:#f8fafc">'
        f'{sanitize_text(eq["formula"])}</p></div>'
        for eq in spec["equations"]
    )
    part_2 = (
        f'<div style="position:relative;z-index:2;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:0 auto;padding:14px 44px 20px 44px;box-sizing:border-box;background-color:{b_hex};'
        f'border-left:8px double {p_hex};border-right:8px double {p_hex};color:#f8fafc">'
        f'<div style="border:2px solid {p_hex};border-radius:16px;padding:22px 26px;background:rgba(8,14,34,0.96)">'
        f'{eq_cards}</div></div>'
    )

    gates_html = "".join(
        render_moore_gate(g["state"], g["action"], g["ascii"], p_hex, "#93c5fd")
        for g in spec["moore_gates"]
    )
    part_3 = (
        f'<div style="position:relative;z-index:2;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:0 auto;padding:14px 44px 20px 44px;box-sizing:border-box;background-color:{b_hex};'
        f'border-left:8px double {p_hex};border-right:8px double {p_hex};color:#f8fafc">'
        f'<div style="border:2px solid {a_hex};border-radius:16px;padding:22px 26px;background:rgba(4,8,20,0.96)">'
        f'{gates_html}</div></div>'
    )

    iso_rows = "".join(
        f'<div style="display:flex;justify-content:space-between;gap:14px;padding:12px 16px;'
        f'background:#030610;border-left:4px solid {p_hex};border-radius:8px;margin-bottom:10px">'
        f'<div style="width:26%;font-weight:bold;color:#93c5fd;font-size:13.5px">{sanitize_text(r["domain_a"])}</div>'
        f'<div style="width:28%;color:#e2e8f0;font-size:13.5px">{sanitize_text(r["domain_b"])}</div>'
        f'<div style="width:46%;font-family:\'Courier New\',monospace;font-size:12.5px;color:#fde68a">'
        f'{sanitize_text(r["invariant"])}</div></div>'
        for r in spec["isomorphisms"]
    )
    part_4 = (
        f'<div style="position:relative;z-index:2;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:0 auto;padding:14px 44px 20px 44px;box-sizing:border-box;background-color:{b_hex};'
        f'border-left:8px double {p_hex};border-right:8px double {p_hex};'
        f'font-family:Georgia,\'Times New Roman\',serif;color:#f8fafc">'
        f'<div style="border:2px solid {p_hex};border-radius:16px;padding:22px 26px;background:rgba(8,14,34,0.96)">'
        f'{iso_rows}</div></div>'
    )

    part_5 = (
        f'<div style="position:relative;z-index:1;width:1200px;min-width:1200px;max-width:1200px;'
        f'margin:0 auto 36px auto;padding:14px 44px 36px 44px;box-sizing:border-box;background-color:{b_hex};'
        f'border-left:8px double {p_hex};border-right:8px double {p_hex};border-bottom:8px double {a_hex};'
        f'border-radius:0 0 160px 160px / 0 0 100px 100px;color:#f8fafc;'
        f'font-family:Georgia,\'Times New Roman\',serif">'
        f'<div style="border:3px solid {p_hex};border-radius:16px 16px 130px 130px;padding:24px 30px;'
        f'background:rgba(6,12,28,0.96);text-align:center">'
        f'<p style="margin:0;font-size:13.5px;color:#bfdbfe">'
        f'<strong>{sanitize_text(spec["footer_nav"])}</strong></p>'
        f'</div></div>'
    )

    parts = [part_1, part_2, part_3, part_4, part_5]
    for idx, block in enumerate(parts, start=1):
        verify_wp_kses_invariance(block)
        out_path = os.path.join(output_dir, f"part_{idx}.html")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(block)
    return parts


if __name__ == "__main__":
    sample_spec = {
        "title": "ABSTRACT S-1: ZERO-JS MOORE STATE MACHINE & CSS SHADER COMPILER",
        "thesis": "Bijective compilation of finite-state automata into wp_kses-immune HTML5 <details> trees and prime-angle conic shaders.",
        "palette": {"primary": "#2563eb", "accent": "#f59e0b", "background": "#040814"},
        "equations": [
            {"label": "01. MOORE AUTOMATON TUPLE", "formula": "M = (Q, Sigma, delta, q0, Lambda, G)"},
            {"label": "02. WP_KSES IDEMPOTENCE", "formula": "Pi_kses(C(S)) = C(S) | Scripts(C(S)) = empty"}
        ],
        "moore_gates": [
            {
                "state": "[ STATE q0: CLOSED DOM MANIFOLD ]",
                "action": "TRANSITION delta(q0, click) -> q1",
                "ascii": "q0 (open=false) --[click]--> q1 (open=true, height=auto)"
            }
        ],
        "isomorphisms": [
            {
                "domain_a": "Abstract 0.0 (Bijection f: X <-> Y)",
                "domain_b": "AST -> wp_kses DOM Compiler",
                "invariant": "Idempotent projection Pi_kses(H) = H with zero tag loss"
            }
        ],
        "footer_nav": "TRACK C-2 // ABSTRACT S-1 COMPILER | 1200PX LOCKED | ZERO-JS VERIFIED"
    }
    compile_codex_module(sample_spec)
    print("Compiled 5 wp_kses-verified HTML blocks into ./codex_build/")
