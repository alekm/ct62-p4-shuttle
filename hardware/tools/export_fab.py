"""Builds the rev A fabrication package from the schematic and board (Task 8): gerbers + drill (zipped), BOM with
manufacturer part numbers, CPL, assembly drawings. Then run check_fab.py on it.
  usage (KiCad python, from hardware/): python tools/export_fab.py [out dir, default fab/revA]
MPNs live here, keyed by the schematic's Value + footprint, so adding them never touches the routed board. A part
with no entry stops the export."""
import csv, os, subprocess, sys, tempfile, zipfile

K = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCH, PCB = os.path.join(HW, "ct62-slot-shuttle.kicad_sch"), os.path.join(HW, "ct62-slot-shuttle.kicad_pcb")
LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"

# (value, footprint name) -> (manufacturer, MPN, description, type, LCSC #, alternate, notes). Stock checked on LCSC 2026-12-13.
PARTS = {
 ("22uF 10V X5R", "C_1206_3216Metric"): ("Samsung", "CL31A226KPHNNNE", "22uF 10V X5R 10% 1206", "SMD", "C5672", "", ""),
 ("100nF", "C_0402_1005Metric"): ("Samsung", "CL05B104KO5NNNC", "100nF 16V X7R 10% 0402", "SMD", "C1525", "", ""),
 ("1uF", "C_0402_1005Metric"): ("Samsung", "CL05A105KO5NNNC", "1uF 16V X5R 10% 0402", "SMD", "C29266", "", "16 V rating: C3 sits on 5 V USB"),
 ("500mA", "Fuse_1206_3216Metric"): ("Bourns", "MF-NSMF050-2", "PTC resettable fuse 500mA hold 1A trip 13.2V 1206", "SMD", "C75464", "", ""),
 ("USB-C", "USB_C_HRO_TYPE-C-31-M-12_Narrow"): ("Korean Hroparts Elec", "TYPE-C-31-M-12", "USB-C receptacle 16P, top mount", "SMD + THT shell legs", "C165948", "",
                                               "Hand-solder and inspect all four plated shell legs after SMT (no paste on them in the stencil). Land per HRO drawing 2020-12-08"),
 ("2N7002", "SOT-23"): ("Nexperia", "2N7002,215", "N-MOSFET 60V 300mA SOT-23", "SMD", "C65189", "", ""),
 ("10k", "R_0402_1005Metric"): ("UNI-ROYAL", "0402WGF1002TCE", "10k 1% 1/16W 0402", "SMD", "C25744", "", ""),
 ("5.1k", "R_0402_1005Metric"): ("UNI-ROYAL", "0402WGF5101TCE", "5.1k 1% 1/16W 0402", "SMD", "C25905", "", "USB-C CC pull-downs"),
 ("180k 1%", "R_0402_1005Metric"): ("UNI-ROYAL", "0402WGF1803TCE", "180k 1% 1/16W 0402", "SMD", "C25760", "", "Must be 1 %: sets the panel->USB switchover"),
 ("100k 1%", "R_0402_1005Metric"): ("UNI-ROYAL", "0402WGF1003TCE", "100k 1% 1/16W 0402", "SMD", "C25741", "", "Must be 1 %: sets the panel->USB switchover"),
 ("100k", "R_0402_1005Metric"): ("UNI-ROYAL", "0402WGF1003TCE", "100k 1% 1/16W 0402", "SMD", "C25741", "", ""),
 ("RESET", "SW_Push_1P1T_NO_CK_KMR2"): ("C&K", "KMR221NGLFS", "Tactile switch SPST 2N, 4 terminals, NO ground pin (KMR2 NG)", "SMD", "C269272", "KMR211NGLFS",
                                       "NG = no ground pin: the land has 4 pads, a G part won't seat. LCSC stock 0 on 2026-12-13: DigiKey/Mouser. Low-current (ULC) variant preferred if offered"),
 ("BOOT", "SW_Push_1P1T_NO_CK_KMR2"): ("C&K", "KMR221NGLFS", "Tactile switch SPST 2N, 4 terminals, NO ground pin (KMR2 NG)", "SMD", "C269272", "KMR211NGLFS",
                                      "NG = no ground pin: the land has 4 pads, a G part won't seat. LCSC stock 0 on 2026-12-13: DigiKey/Mouser. Low-current (ULC) variant preferred if offered"),
 ("HT-CT62-HF", "Heltec_HT-CT62"): ("Heltec Automation", "HT-CT62-HF", "ESP32-C3 + SX1262 LoRa module, castellated", "SMD", "", "",
                                   "Buy for me from Heltec, or consigned. HF (sub-GHz high band) variant for US 902-928 MHz; confirm the exact order code with Heltec. Do NOT substitute HT-CT62-LF. Pin 1 per assembly-top.pdf"),
 ("TPD2E2U06DCK", "SOT-323_SC-70"): ("TECH PUBLIC", "TPD2E2U06DCKR-TP", "2-ch USB ESD protection SC-70-3", "SMD", "C5350871", "TPD2E2U06DCKR (TI, C1855726); TPD2E2U06QDCKRQ1 (TI)",
                                    "As built for rev A (PCBWay, 2026-12-17): TI part out of stock at LCSC. Same SC-70-3 pinout as TI (1=D+, 2=D-, 3=GND)"),
 ("AP2112K-3.3", "SOT-23-5"): ("Diodes Inc", "AP2112K-3.3TRG1", "LDO 3.3V 600mA SOT-25", "SMD", "C51118", "", ""),
 ("TPS2116DRL", "SOT-583-8_Narrow"): ("Texas Instruments", "TPS2116DRLR", "Priority power mux 2.5A SOT-583", "SMD", "C3235557", "", ""),
 ("SN74LVC1T45DCK", "SOT-363_SC-70-6"): ("Texas Instruments", "SN74LVC1T45DCKR", "1-bit dual-supply bus transceiver SC-70-6", "SMD", "C9382", "", ""),
}

def run(*a):
    r = subprocess.run([K, *a], capture_output=True, text=True)
    if r.returncode: sys.exit(f"kicad-cli {' '.join(a[:3])} failed: {r.stderr or r.stdout}")

def main(out):
    gd = os.path.join(out, "gerbers"); os.makedirs(gd, exist_ok=True)
    for f in os.listdir(gd): os.remove(os.path.join(gd, f))
    # --subtract-soldermask: KiCad CLI ignores the board's own setting (A.2 reviews: Carbon I1, Ergo I3)
    run("pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask", "--no-x2", "-o", gd + os.sep, PCB)
    run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--excellon-units", "mm",
        "--generate-map", "--map-format", "pdf", "-o", gd + os.sep, PCB)
    for f in os.listdir(gd):     # job file: its finish ("None") and stroke-inclusive size contradict the order (fab reviews)
        if f.endswith(".gbrjob"): os.remove(os.path.join(gd, f))
    z = os.path.join(out, "ct62-slot-shuttle-revA-gerbers.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(gd)):
            if not f.endswith(".pdf"): zf.write(os.path.join(gd, f), f)
    with tempfile.TemporaryDirectory() as t:
        raw = os.path.join(t, "bom.csv")
        run("sch", "export", "bom", "--fields", "Reference,Value,Footprint,${DNP},${EXCLUDE_FROM_BOM}",
            "--group-by", "Value,Footprint", "--ref-range-delimiter", "", "-o", raw, SCH)
        rows = list(csv.DictReader(open(raw, newline="", encoding="utf-8")))
        pos = os.path.join(t, "pos.csv")
        run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp", "-o", pos, PCB)
        prow = list(csv.DictReader(open(pos, newline="", encoding="utf-8")))
    bom, refs, missing = [], set(), []
    for r in rows:
        if r.get("DNP") or r.get("EXCLUDE_FROM_BOM"): continue
        key = (r["Value"], r["Footprint"].split(":")[-1])
        if key not in PARTS: missing.append(key); continue
        m = PARTS[key]; rs = [x.strip() for x in r["Reference"].split(",")]; refs |= set(rs)
        bom.append({"Designator": ",".join(rs), "Qty": str(len(rs)), "Manufacturer": m[0], "Mfg Part #": m[1],
                    "Description": m[2], "Package": key[1], "Type": m[3],
                    "LCSC #": m[4], "Alternate": m[5], "Notes": m[6]})
    if missing: sys.exit(f"no MPN for {missing}: add them to PARTS in export_fab.py")
    with open(os.path.join(out, "bom.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["Item", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description", "Package", "Type", "LCSC #", "Alternate", "Notes"])
        w.writeheader()
        for i, r in enumerate(bom, 1): w.writerow({"Item": i, **r})
    with open(os.path.join(out, "cpl.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in prow:
            if r["Ref"] in refs or r["Ref"].startswith("FID"):     # fiducials stay in the CPL (A.1 ruling), out of the BOM
                w.writerow([r["Ref"], f"{float(r['PosX']):.4f}", f"{float(r['PosY']):.4f}", "Top" if r["Side"] == "top" else "Bottom", f"{float(r['Rot']):g}"])
    run("pcb", "export", "pdf", "--layers", "F.Fab,F.Silkscreen,Edge.Cuts", "--black-and-white", "--scale", "0", "--exclude-value", "--sketch-pads-on-fab-layers", "--hide-DNP-footprints-on-fab-layers",
        "-o", os.path.join(out, "assembly-top.pdf"), PCB)
    run("pcb", "export", "pdf", "--layers", "B.Fab,B.Silkscreen,Edge.Cuts", "--mirror", "--black-and-white", "--scale", "0", "--exclude-value", "--sketch-pads-on-fab-layers", "--hide-DNP-footprints-on-fab-layers",
        "-o", os.path.join(out, "assembly-bottom.pdf"), PCB)
    print(f"fab package in {out}: {len(bom)} BOM lines, {len(refs)} placed parts")

if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HW, "fab", "revA")))
