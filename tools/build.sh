#!/bin/bash
# Regenerates everything from the scripts: schematic, board, checks. Needs KiCad 8 and, to route, Java and freerouting 1.9 (FREEROUTING=/path/to.jar)
set -e
cd "$(dirname "$0")/.."
APP=${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}
CLI=${KICAD_CLI:-$APP/MacOS/kicad-cli}; PY=${KICAD_PY:-$APP/Frameworks/Python.framework/Versions/Current/bin/python3}
mkdir -p outputs work
python3 tools/gen_sch.py
$CLI sch export netlist --format kicadsexpr -o outputs/arisr-module.net arisr-module.kicad_sch >/dev/null
$PY tools/gen_pcb.py place
java -jar "${FREEROUTING:?set FREEROUTING to the jar}" -de work/board.dsn -do work/board.ses -mp ${PASSES:-30} -mt 0 -dct 0 > work/route.log 2>&1; tail -3 work/route.log
$PY tools/gen_pcb.py finish
$CLI sch erc --severity-all --exit-code-violations -o outputs/erc.rpt arisr-module.kicad_sch
$CLI pcb drc --severity-all --schematic-parity --exit-code-violations -o outputs/drc.rpt arisr-module.kicad_pcb
