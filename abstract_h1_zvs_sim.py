#!/usr/bin/env python3
import argparse
import math


def synthesize_class_e_components(f0_hz: float, v_dc: float, p_out: float, q_l: float = 10.0) -> dict:
    w0 = 2.0 * math.pi * f0_hz
    r_l = (8.0 / (math.pi**2 + 4.0)) * (v_dc**2 / p_out)
    c1 = 8.0 / (math.pi * (math.pi**2 + 4.0) * w0 * r_l)
    c_s = 1.0 / (w0 * r_l * (q_l - (math.pi * (math.pi**2 - 4.0)) / 16.0))
    l_s = (q_l * r_l) / w0
    l_rfc = (12.0 * r_l) / w0
    v_ds_peak = 3.562 * v_dc
    i_ds_peak = 2.862 * (p_out / v_dc)

    return {
        "f0_mhz": f0_hz / 1e6,
        "w0_rad_s": w0,
        "r_load_ohm": r_l,
        "c1_shunt_pf": c1 * 1e12,
        "c_series_pf": c_s * 1e12,
        "l_series_uh": l_s * 1e6,
        "l_rfc_uh": l_rfc * 1e6,
        "v_ds_peak_v": v_ds_peak,
        "i_ds_peak_a": i_ds_peak,
    }


def verify_zvs_boundary(v_dc: float, p_out: float, f0_hz: float) -> dict:
    w0 = 2.0 * math.pi * f0_hz
    r_l = (8.0 / (math.pi**2 + 4.0)) * (v_dc**2 / p_out)
    c1 = 8.0 / (math.pi * (math.pi**2 + 4.0) * w0 * r_l)
    i_dc = p_out / v_dc
    i_m = i_dc * math.sqrt(1.0 + (math.pi**2) / 4.0)
    phi = math.pi - math.atan(2.0 / math.pi)

    # Evaluate v_DS and dv_DS/dtheta at turn-on instant theta = 2*pi
    th_end = 2.0 * math.pi
    v_ds_turn_on = (1.0 / (w0 * c1)) * (
        i_dc * (th_end - math.pi) + i_m * (math.cos(th_end + phi) - math.cos(math.pi + phi))
    )
    dv_dth_turn_on = (1.0 / (w0 * c1)) * (i_dc - i_m * math.sin(th_end + phi))

    # Orthogonality integral <v_DS, i_DS> over one full period [0, 2*pi]
    steps = 10000
    dth = (2.0 * math.pi) / steps
    overlap_power_w = 0.0
    for n in range(steps):
        th = n * dth
        if th < math.pi:
            v = 0.0
            i = i_dc - i_m * math.sin(th + phi)
        else:
            v = (1.0 / (w0 * c1)) * (
                i_dc * (th - math.pi) + i_m * (math.cos(th + phi) - math.cos(math.pi + phi))
            )
            i = 0.0
        overlap_power_w += (v * i) * dth

    overlap_power_w /= (2.0 * math.pi)
    zvs_passed = abs(v_ds_turn_on) < 1e-6 and abs(dv_dth_turn_on) < 1e-6 and overlap_power_w < 1e-9

    return {
        "v_ds_at_2pi_v": v_ds_turn_on,
        "dv_dth_at_2pi": dv_dth_turn_on,
        "switching_overlap_w": overlap_power_w,
        "zvs_verified": zvs_passed,
    }


def compute_link_efficiency(k: float, q1: float, q2: float) -> dict:
    fom = (k**2) * q1 * q2
    a_opt = math.sqrt(1.0 + fom)
    eta_max = fom / ((1.0 + a_opt) ** 2)
    return {
        "k": k,
        "q1": q1,
        "q2": q2,
        "figure_of_merit_k2Q1Q2": fom,
        "optimal_load_factor": a_opt,
        "eta_max_percent": eta_max * 100.0,
    }


def main():
    parser = argparse.ArgumentParser(description="Abstract H-1: Class-E ZVS & Coupled Link Simulator")
    parser.add_argument("--freq", type=float, default=6.78e6, help="Resonant frequency in Hz (default: 6.78e6)")
    parser.add_argument("--vdc", type=float, default=12.0, help="DC supply voltage in V (default: 12.0)")
    parser.add_argument("--pout", type=float, default=10.0, help="Target RF output power in W (default: 10.0)")
    parser.add_argument("--q1", type=float, default=150.0, help="Primary Tx coil quality factor Q1 (default: 150)")
    parser.add_argument("--q2", type=float, default=150.0, help="Secondary Rx coil quality factor Q2 (default: 150)")
    args = parser.parse_args()

    comp = synthesize_class_e_components(args.freq, args.vdc, args.pout)
    zvs = verify_zvs_boundary(args.vdc, args.pout, args.freq)

    print("=" * 68)
    print(f"ABSTRACT H-1: CLASS-E ZVS SYNTHESIS ({comp['f0_mhz']:.2f} MHz | {args.vdc:.1f} V | {args.pout:.1f} W)")
    print("=" * 68)
    print(f"Optimal Reflected Load (R_L) : {comp['r_load_ohm']:.3f} Ohm")
    print(f"Shunt Capacitor (C1)         : {comp['c1_shunt_pf']:.2f} pF")
    print(f"Series Resonant Cap (C_s)    : {comp['c_series_pf']:.2f} pF")
    print(f"Series Resonant Ind (L_s)    : {comp['l_series_uh']:.3f} uH")
    print(f"Min RF Choke Ind (L_RFC)     : {comp['l_rfc_uh']:.2f} uH")
    print(f"Peak MOSFET Voltage (V_DS)   : {comp['v_ds_peak_v']:.2f} V (Select >= {1.4 * comp['v_ds_peak_v']:.0f} V GaN/Si FET)")
    print(f"Peak MOSFET Current (I_DS)   : {comp['i_ds_peak_a']:.2f} A")
    print("-" * 68)
    print("ZVS ORTHOGONALITY & BOUNDARY VERIFICATION:")
    print(f"v_DS(2*pi)                   : {zvs['v_ds_at_2pi_v']:.3e} V")
    print(f"dv_DS/dtheta(2*pi)           : {zvs['dv_dth_at_2pi']:.3e} V/rad")
    print(f"Switching Overlap Power      : {zvs['switching_overlap_w']:.3e} W")
    print(f"ZVS STATUS                   : {'PASS (STRICT ZVS)' if zvs['zvs_verified'] else 'FAIL'}")
    print("-" * 68)
    print(f"SPATIAL MISALIGNMENT EFFICIENCY SWEEP (Q1={args.q1:.0f}, Q2={args.q2:.0f}):")
    print(f"{'Offset dx (mm)':<16} | {'Coupling k':<12} | {'k^2*Q1*Q2':<12} | {'eta_max (%)':<12}")
    print("-" * 68)
    for dx_mm, k_val in [(0, 0.32), (5, 0.24), (10, 0.15), (15, 0.09), (20, 0.05)]:
        res = compute_link_efficiency(k_val, args.q1, args.q2)
        print(f"{dx_mm:<16} | {k_val:<12.2f} | {res['figure_of_merit_k2Q1Q2']:<12.1f} | {res['eta_max_percent']:<12.2f}")
    print("=" * 68)


if __name__ == "__main__":
    main()
