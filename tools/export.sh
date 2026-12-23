#!/bin/bash
# Fabrication files, documentation and renders from the KiCad project, into outputs/
set -e
cd "$(dirname "$0")/.."
APP=${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}; CLI=${KICAD_CLI:-$APP/MacOS/kicad-cli}
N=arisr-module; mkdir -p outputs/gerbers
$CLI sch erc --severity-all --exit-code-violations -o outputs/erc.rpt $N.kicad_sch
$CLI pcb drc --severity-all --schematic-parity --exit-code-violations -o outputs/drc.rpt $N.kicad_pcb
$CLI sch export pdf -o outputs/schematic.pdf $N.kicad_sch
$CLI sch export bom --fields 'Reference,${QUANTITY},Value,Footprint,MPN,${DNP}' --labels 'References,Qty,Value,Footprint,MPN,DNP' --group-by 'Value,Footprint,MPN,${DNP}' --ref-range-delimiter '' -o outputs/bom.csv $N.kicad_sch
$CLI pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o outputs/gerbers/ $N.kicad_pcb
$CLI pcb export drill --excellon-separate-th --generate-map --map-format gerberx2 -o outputs/gerbers/ $N.kicad_pcb
$CLI pcb export pos --format csv --units mm --side both --exclude-dnp -o outputs/positions.csv $N.kicad_pcb
$CLI pcb export step --subst-models --no-dnp -f -o outputs/$N.step $N.kicad_pcb
(cd outputs/gerbers && rm -f ../$N-gerbers.zip && zip -q ../$N-gerbers.zip *)
