"""Netlist checks the generic ERC can't express (rev A review findings, consolidated in reviews/rev-a-consolidated.md).
usage: python check_design.py <netlist.net>        exit 1 on any failure
Checks exact topology AND values; tools/test_checks.py proves each check fails on a broken copy."""
import sys, os, re, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import parse, find, first

POWER = ("P3V3_PANEL", "+3V3", "LDO_OUT", "VBUS", "VBUS_F")
VREF = (0.92, 1.08)            # TPS2116 PR1 reference, SLVSFG1A table 6.5
RTOL = 0.01                    # 1 % divider resistors
WINDOW = (2.50, 3.10)          # switchover must stay above 2.5 V and below the panel rail's 3.2 V minimum

def load(path):
    n = parse(open(path, encoding="utf-8").read())
    comps = {first(c, "ref")[1]: {"value": first(c, "value")[1], "fp": first(c, "footprint")[1]} for c in find(first(n, "components"), "comp")}
    nets = {}
    for net in find(first(n, "nets"), "net"):
        nets[first(net, "name")[1].lstrip("/")] = {(first(x, "ref")[1], first(x, "pin")[1]) for x in find(net, "node")}
    return comps, nets

def ohms(v):
    m = re.match(r"^\s*([\d.]+)\s*([RkKM]?)", v)
    if not m: return None
    return float(m.group(1)) * {"": 1, "R": 1, "k": 1e3, "K": 1e3, "M": 1e6}[m.group(2)]

def run_model(comps, nets):
    fails = []
    def check(cond, msg):
        if not cond: fails.append(msg)
    pinnet = {rp: n for n, ms in nets.items() for rp in ms}
    def net(ref, pin): return pinnet.get((ref, pin))
    def pins(ref): return {p: n for (r, p), n in pinnet.items() if r == ref}
    def is_r(ref): return ref.startswith("R")
    def other(ref, n):                       # the net on the other side of a 2-pin part
        ps = pins(ref); rest = [x for x in ps.values() if x != n]
        return rest[0] if rest else None
    def resistors_between(a, b):
        return [r for r in comps if is_r(r) and set(pins(r).values()) == {a, b}]

    # ---- F1: power OR-ing is a TPS2116 in priority mode, panel = VIN1
    check(not [r for r, c in comps.items() if c["value"].startswith("LM66100")], "F1: LM66100 present (CE-to-GND = no reverse blocking)")
    mux = [r for r, c in comps.items() if c["value"].startswith("TPS2116")]
    check(len(mux) == 1, f"F1: expected one TPS2116 power mux, got {mux}")
    if len(mux) == 1:
        u = mux[0]
        want = {"1": "GND", "2": "+3V3", "7": "+3V3", "3": "P3V3_PANEL", "5": "P3V3_PANEL", "6": "LDO_OUT"}
        for p, n in want.items(): check(net(u, p) == n, f"F1: {u} pin {p} must be {n}, is {net(u, p)}")
        pr1 = net(u, "4")
        top = [r for r in comps if is_r(r) and pr1 in pins(r).values() and other(r, pr1) == "P3V3_PANEL"]
        bot = [r for r in comps if is_r(r) and pr1 in pins(r).values() and other(r, pr1) == "GND"]
        check(len(top) == 1 and len(bot) == 1, f"F1: PR1 needs one divider resistor to P3V3_PANEL and one to GND, got {top} / {bot}")
        if len(top) == 1 and len(bot) == 1:
            rt, rb = ohms(comps[top[0]]["value"]), ohms(comps[bot[0]]["value"])
            kmin = (rt * (1 - RTOL) + rb * (1 + RTOL)) / (rb * (1 + RTOL))
            kmax = (rt * (1 + RTOL) + rb * (1 - RTOL)) / (rb * (1 - RTOL))
            lo, hi = VREF[0] * kmin, VREF[1] * kmax
            check(lo >= WINDOW[0] and hi <= WINDOW[1],
                  f"F1: worst-case switchover {lo:.2f}-{hi:.2f} V outside {WINDOW[0]}-{WINDOW[1]} V ({comps[top[0]]['value']}/{comps[bot[0]]['value']})")
    # no low-impedance 2-pin part between two different power rails (F1 the fuse is the only allowed bridge)
    for r, c in comps.items():
        ps = set(pins(r).values())
        if len(pins(r)) == 2 and len(ps) == 2 and ps <= set(POWER) and ps != {"VBUS", "VBUS_F"}:
            fails.append(f"F1: {r} ({c['value']}) bridges power rails {sorted(ps)}")
    # panel rail: defined 0 V when no panel is fitted (buffer isolation needs VCC at GND, not floating)
    pd = [r for r in resistors_between("P3V3_PANEL", "GND") if ohms(comps[r]["value"]) <= 100e3]
    check(pd, "F4: P3V3_PANEL needs a pull-down to GND (<= 100k)")

    # ---- F4: UART isolation through two SN74LVC1T45, idle-high pull-ups on each side's own rail
    bufs = {r for r, c in comps.items() if c["value"].startswith("SN74LVC1T45")}
    check(len(bufs) == 2, f"F4: expected two SN74LVC1T45 buffers, got {sorted(bufs)}")
    def chk_line(netname, owner_pins, buf_pin, rail, tag):
        ms = nets.get(netname, set())
        bp = [(r, p) for r, p in ms if r in bufs and p == buf_pin]
        rs = [r for r, p in ms if is_r(r)]
        check(len(bp) == 1, f"F4: {tag} ({netname}) must reach exactly one buffer pin {buf_pin}, has {sorted(ms)}")
        check(len(rs) == 1 and other(rs[0], netname) == rail and ohms(comps[rs[0]]["value"]) <= 10e3,
              f"F4: {tag} ({netname}) needs one 10k pull-up to {rail}, has {[(r, other(r, netname)) for r in rs]}")
        extra = ms - set(owner_pins) - set(bp) - {(r, p) for r, p in ms if r in rs}
        check(not extra, f"F4: {tag} ({netname}) has unexpected connections {sorted(extra)}")
        return bp[0][0] if len(bp) == 1 else None
    c3rx, c3tx = net("U1", "19"), net("U1", "20")
    check(c3rx not in (None, "PANEL_TX") and c3tx not in (None, "PANEL_RX"), f"F4: C3 UART pins wired straight to the panel ({c3rx}, {c3tx})")
    b_tx = chk_line(c3tx, [("U1", "20")], "3", "+3V3", "C3 TX")
    chk_line("PANEL_RX", [("J1", "8")], "4", "P3V3_PANEL", "panel RX")
    b_rx = chk_line("PANEL_TX", [("J1", "1")], "3", "P3V3_PANEL", "panel TX")
    chk_line(c3rx, [("U1", "19")], "4", "+3V3", "C3 RX")
    for b, a_rail, b_rail, tag in ((b_tx, "+3V3", "P3V3_PANEL", "TX buffer"), (b_rx, "P3V3_PANEL", "+3V3", "RX buffer")):
        if not b: continue
        want = {"1": a_rail, "2": "GND", "5": a_rail, "6": b_rail}   # VCCA, GND, DIR (A->B), VCCB
        for p, n in want.items(): check(net(b, p) == n, f"F4: {tag} {b} pin {p} must be {n}, is {net(b, p)}")
    if b_tx and b_rx:
        check(net(b_tx, "4") == "PANEL_RX" and net(b_rx, "4") == c3rx, "F4: buffer outputs crossed")

    # ---- F5: USB ESD has no VBUS pin; unplugged VBUS is bled to 0 V
    esd = [r for r, c in comps.items() if re.match(r"(TPD|USBLC|ESD|PESD)", c["value"])]
    check(len(esd) == 1, f"F5: expected one USB ESD part, got {esd}")
    for e in esd:
        ns = set(pins(e).values())
        check(not ns & {"VBUS", "VBUS_F"}, f"F5: {e} ({comps[e]['value']}) has a pin on VBUS (back-feed path)")
        check({"USB_DP", "USB_DM", "GND"} <= ns, f"F5: {e} must clamp USB_DP and USB_DM to GND, nets {sorted(ns)}")
    bleed = [r for r in resistors_between("VBUS_F", "GND") if 47e3 <= ohms(comps[r]["value"]) <= 220e3]
    check(bleed, "F5: VBUS_F needs a 47k-220k bleed resistor to GND")

    # ---- F2/F3: panel GPIO9/10 reach the reset/boot MOSFETs only through normally-open jumpers; 10k gate pull-downs
    for jpin, target, tag in (("12", net("U1", "11"), "RESET"), ("13", net("U1", "15"), "BOOT")):
        pn = net("J1", jpin); ms = nets.get(pn, set())
        jps = [r for r, _ in ms if r.startswith("JP")]
        check(len(jps) == 1 and len(ms) == 2, f"F2: {tag}: J1-{jpin} ({pn}) must go only to one jumper, has {sorted(ms)}")
        if not (len(jps) == 1): continue
        jp = jps[0]
        check("SolderJumper" in comps[jp]["fp"] and "Open" in comps[jp]["fp"], f"F2: {jp} must be a normally-open solder jumper, fp {comps[jp]['fp']}")
        gate = other(jp, pn); gms = nets.get(gate, set())
        qs = [r for r, p in gms if r.startswith("Q") and p == "1"]
        rs = [r for r, _ in gms if is_r(r)]
        check(len(qs) == 1, f"F2: {tag}: gate net {gate} must reach exactly one MOSFET gate, has {sorted(gms)}")
        check(len(rs) == 1 and other(rs[0], gate) == "GND" and ohms(comps[rs[0]]["value"]) <= 10e3,
              f"F3: {tag}: gate pull-down must be <= 10k to GND on the MOSFET side, has {[(r, comps[r]['value'], other(r, gate)) for r in rs]}")
        if qs:
            q = qs[0]
            check(net(q, "3") == target and net(q, "2") == "GND", f"F2: {tag}: {q} drain must be {target}, source GND")
            check(comps[q]["value"] == "2N7002" and comps[q]["fp"].endswith("SOT-23"), f"F2: {q} must be 2N7002 SOT-23")
    # C3 straps and EN RC
    for pin, tag in (("11", "EN"), ("15", "IO9"), ("8", "IO2")):
        n = net("U1", pin)
        ups = [r for r in comps if is_r(r) and n in pins(r).values() and other(r, n) == "+3V3" and ohms(comps[r]["value"]) == 10e3]
        check(len(ups) == 1, f"strap: {tag} needs one 10k pull-up to +3V3")
    check(any(r.startswith("C") and set(pins(r).values()) == {net("U1", "11"), "GND"} for r in comps), "strap: EN needs its RC capacitor")

    # ---- G7: the PR1 divider resistors must say 1 % in their value (it reaches the BOM and the buyer)
    if len(mux) == 1:
        for r in [r for r in comps if is_r(r) and net(mux[0], "4") in pins(r).values()]:
            check(re.search(r"(?<![\d.])1\s*%", comps[r]["value"]) is not None, f"G7: {r} ({comps[r]['value']}) sets the switchover: value must state 1%")

    # ---- G8 (rev A.1 review): exact pins and values end to end
    want_pins = {"U1": {"17": "USB_DM", "18": "USB_DP", "12": "+3V3", "11": "EN", "15": "IO9", "19": "C3_RX", "20": "C3_TX"},
                 "J2": {"A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM", "A5": "CC1", "B5": "CC2",
                        "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS"}}
    for e in esd: want_pins[e] = {"1": "USB_DP", "2": "USB_DM", "3": "GND"}
    ldo = [r for r, c in comps.items() if c["value"].startswith("AP2112")]
    check(len(ldo) == 1, f"G8: expected one AP2112 LDO, got {ldo}")
    for u in ldo: want_pins[u] = {"1": "VBUS_F", "3": "VBUS_F", "2": "GND", "5": "LDO_OUT"}
    for ref, ps in want_pins.items():
        for p, n in ps.items():
            check(net(ref, p) == n, f"G8: {ref} pin {p} must be {n}, is {net(ref, p)}")
    for cc in ("CC1", "CC2"):
        rs = [r for r in resistors_between(cc, "GND") if 4.85e3 <= ohms(comps[r]["value"]) <= 5.36e3]
        check(len(rs) == 1, f"G8: {cc} needs one 5.1k (+-5 %) to GND, has {[(r, comps[r]['value']) for r in resistors_between(cc, 'GND')]}")
    fuse = [r for r, c in comps.items() if "Fuse" in c["fp"] and set(pins(r).values()) == {"VBUS", "VBUS_F"}]
    def amps(v):
        m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(m?)A\b", v)
        return float(m.group(1)) * (1e-3 if m.group(2) else 1) if m else None
    hold = amps(comps[fuse[0]]["value"]) if len(fuse) == 1 else None
    check(hold is not None and abs(hold - 0.5) < 1e-9,     # spec 6: 500 mA; no substitutes approved (A.2-fix review, Astra M4)
          f"G8: VBUS -> VBUS_F needs one 500 mA polyfuse, got {[(r, comps[r]['value']) for r in fuse]}")
    # every pull-up / gate pull-down is 4.7k-10k: lower bound too (a 0R is a short, not a pull)
    for netname in [net("U1", "19"), net("U1", "20"), "PANEL_TX", "PANEL_RX", net("Q1", "1"), net("Q2", "1")]:
        for r in [r for r in comps if is_r(r) and netname in pins(r).values()]:
            v = ohms(comps[r]["value"])
            check(v is not None and 4.7e3 <= v <= 10e3, f"G8: {r} on {netname} is {comps[r]['value']}, want 4.7k-10k")
    def farads(v):
        m = re.match(r"^\s*([\d.]+)\s*([pnuµ])F", v)
        return float(m.group(1)) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6}[m.group(2)] if m else None
    def caps(n): return [r for r in comps if r.startswith("C") and set(pins(r).values()) == {n, "GND"}]
    def cap_ok(ref, lo, hi): f = farads(comps[ref]["value"]); return f is not None and lo <= f <= hi
    check(cap_ok("C1", 10e-6, 47e-6) if "C1" in comps else False, f"G8: C1 bulk must be 10-47 uF, is {comps.get('C1', {}).get('value')}")
    en_c = caps(net("U1", "11"))
    check(len(en_c) == 1 and cap_ok(en_c[0], 0.47e-6, 2.2e-6), f"G8: EN RC cap must be 0.47-2.2 uF, got {[(r, comps[r]['value']) for r in en_c]}")
    # local decoupling: one 100 nF per buffer supply pin (2 buffers x 2 rails)
    for rail, k, who in (("+3V3", 3, "U6.1, U7.6 and the module"), ("P3V3_PANEL", 2, "U6.6 and U7.1")):
        n100 = [r for r in caps(rail) if cap_ok(r, 80e-9, 120e-9)]
        check(len(n100) >= k, f"G8: {rail} needs a 100 nF each for {who} (>= {k}), has {n100}")
    # mux VIN2 gets its own 1 uF (TPS2116 sec. 9: CIN 1 uF), separate from the LDO's output cap (A.2 review, Astra I1)
    n1u = [r for r in caps("LDO_OUT") if cap_ok(r, 0.9e-6, 22e-6)]
    check(len(n1u) >= 2, f"G8: LDO_OUT needs >= 2 x 1 uF (LDO output + mux VIN2 input), has {n1u}")
    for ref in ("C4", "C11"):    # each named part at its nominal: LDO output cap, mux VIN2 input cap (A.2-fix review, Astra M4)
        check(ref in comps and cap_ok(ref, 0.9e-6, 1.1e-6) and set(pins(ref).values()) == {"LDO_OUT", "GND"},
              f"G8: {ref} must be 1 uF LDO_OUT-GND, is {comps.get(ref, {}).get('value')}")
    for rail, lo in (("LDO_OUT", 0.9e-6), ("VBUS_F", 0.9e-6), ("P3V3_PANEL", 0.9e-6)):
        check(any(cap_ok(r, lo, 22e-6) for r in caps(rail)), f"G8: {rail} needs >= 1 uF to GND")

    # ---- parts
    check(comps.get("U1", {}).get("fp") == "RF_Module:Heltec_HT-CT62", f"F14: U1 must use the stock RF_Module:Heltec_HT-CT62 footprint, is {comps.get('U1', {}).get('fp')}")
    c1 = comps.get("C1")
    check(c1 and "1206" in c1["fp"], f"C1 must be 1206 (22uF keeps its value at 3.3 V), got {c1}")
    return fails

def run(path): return run_model(*load(path))

if __name__ == "__main__":
    f = run(sys.argv[1])
    for x in f: print("FAIL", x)
    print("ALL PASS" if not f else f"{len(f)} failures"); sys.exit(1 if f else 0)
