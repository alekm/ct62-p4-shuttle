#!/bin/sh
# Full regenerate + autoroute: schematic -> netlist -> placement + hand routes -> Freerouting -> import -> checks
# usage: sh tools/route.sh <scratch dir>     (run from hardware/, Windows Git Bash, KiCad 10 installed)
# Freerouting 2.6.0: runs locally by default (java on PATH, FR_JAR = path to freerouting-2.6.0.jar).
# To route on another machine instead: FR_HOST=<ssh host> FR_DIR=<dir on it holding the jar and a java runtime>
set -e
SP="$1"; K="/c/Program Files/KiCad/10.0/bin"
FR_HOST="${FR_HOST:-}"; FR_DIR="${FR_DIR:-.}"; FR_JAR="${FR_JAR:-freerouting-2.6.0.jar}"
FRARGS="-Dgui.enabled=false -jar freerouting-2.6.0.jar -de shuttle.dsn -do shuttle.ses -mp 100 -mt 0"
BRD=ct62-slot-shuttle.kicad_pcb
python -I tools/gen_sch.py
"$K/kicad-cli.exe" sch erc --severity-all --exit-code-violations -o "$SP/erc.rpt" ct62-slot-shuttle.kicad_sch
"$K/kicad-cli.exe" sch export netlist --format kicadsexpr -o "$SP/shuttle.net" ct62-slot-shuttle.kicad_sch
python -I tools/check_design.py "$SP/shuttle.net"
"$K/python.exe" tools/check_lib.py > "$SP/check_lib.log"; tail -1 "$SP/check_lib.log"
"$K/python.exe" tools/gen_pcb.py "$SP/shuttle.net"
cp $BRD "$SP/placed.kicad_pcb"
"$K/python.exe" tools/route_io.py export $BRD "$SP/shuttle.dsn"
[ -n "$FR_HOST" ] && scp -q "$SP/shuttle.dsn" "$FR_HOST:$FR_DIR/"
# Freerouting is not run-to-run deterministic, and its own 'unrouted' count includes GND the pours connect. So each try is
# imported and judged by KiCad's DRC (with zones filled); the first try with no unconnected items and no errors wins.
# Optimizer off (-mt 0): it's single-threaded at ~140 s a pass; the hand routes carry the critical nets (G1/G3).
ok=0
for i in 1 2 3 4 5 6 7 8; do
  if [ -n "$FR_HOST" ]; then
    ssh "$FR_HOST" "cd $FR_DIR && rm -f shuttle.ses && jre/bin/java $FRARGS > fr.log 2>&1"
    scp -q "$FR_HOST:$FR_DIR/shuttle.ses" "$SP/"
  else
    (cd "$SP" && rm -f shuttle.ses && java -Dgui.enabled=false -jar "$FR_JAR" -de shuttle.dsn -do shuttle.ses -mp 100 -mt 0 > fr.log 2>&1)
  fi
  cp "$SP/placed.kicad_pcb" $BRD
  "$K/python.exe" tools/route_io.py import $BRD "$SP/shuttle.ses" > "$SP/import.log" 2>&1
  if "$K/kicad-cli.exe" pcb drc --severity-error --schematic-parity --exit-code-violations -o "$SP/drc.rpt" $BRD > /dev/null; then
    echo "try $i: DRC clean"; ok=1; break
  fi
  echo "try $i: $(grep -cE '^\[' "$SP/drc.rpt") DRC errors ($(grep -oE '^\[[a-z_]+' "$SP/drc.rpt" | sort | uniq -c | tr '\n' ' '))"
done
[ $ok = 1 ] || { echo "no clean route in 8 tries"; exit 1; }
"$K/kicad-cli.exe" pcb drc --severity-all --schematic-parity --exit-code-violations -o "$SP/drc.rpt" $BRD
"$K/python.exe" tools/make_fit_test.py
"$K/python.exe" tools/make_fit_test.py --check
# 1:1 paper (black and white: pale silk yellow vanishes on office printers -- A.2 review, Carbon M4)
"$K/kicad-cli.exe" pcb export pdf --layers "Edge.Cuts,F.Cu,F.Silkscreen,F.Fab" --mode-single --include-border-title --black-and-white -o fit-test/fit-test-1to1.pdf fit-test/fit-test.kicad_pcb
"$K/python.exe" tools/check_board.py $BRD
"$K/python.exe" tools/test_checks.py "$SP/shuttle.net" $BRD
# fab package (Task 8): gerbers with --subtract-soldermask, drill, BOM with MPNs, CPL, assembly drawings; then verify it
"$K/python.exe" tools/export_fab.py
"$K/python.exe" tools/check_fab.py --selftest fab/revA $BRD
