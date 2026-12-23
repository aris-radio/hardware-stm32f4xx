# hardware-stm32f4xx

ARISR LoRa module: STM32F411 + SX1276, designed in KiCad 8. Four layers, 78.5 x 40 mm, U.FL antenna connector.

![The board, from its 3D model](docs/board.png)

> **Status: revision A, designed and checked by the tools, never built.** ERC and DRC pass with no exclusions and the board
> matches the schematic. Nobody has measured it. The RF values are calculated starting points, so the first boards need a
> VNA and a spectrum analyser before anyone relies on range, output power or harmonics. It has no certification
> (CE, FCC or any other).

## What is on it

| Block | Parts |
|---|---|
| Microcontroller | STM32F411CEU6, 8 MHz crystal, SWD header, RESET / BOOT / USER buttons |
| Radio | SX1276 at 863-928 MHz, 32 MHz crystal, PA_BOOST output, separate receive path, PE4259 antenna switch driven by the radio itself |
| Host | SPI slave with interrupt line and ESD protection; USB-C serial (CH340C) with automatic reset and bootloader entry |
| Expansion | Second radio on the same SPI bus (courier role) and I2C |
| Supply | 5 V from USB or header, 500 mA resettable fuse, reverse protection, AP2112K 3.3 V, filtered plane for the radio |

The pin map is the one in [`firmware-core`](https://github.com/aris-radio/firmware-core).

## Files

| | |
|---|---|
| `arisr-module.kicad_pro / _sch / _pcb` | Open these in KiCad 8 |
| `outputs/schematic.pdf` | Schematic |
| `outputs/arisr-module-gerbers.zip`, `positions.csv`, `bom.csv` | Fabrication and assembly |
| `outputs/arisr-module.step` | 3D model |
| `outputs/erc.rpt`, `drc.rpt` | Reports of the checks |
| `tools/gen_sch.py`, `gen_pcb.py` | The scripts that write the design. `tools/build.sh` runs them, `tools/export.sh` makes the outputs |
| `tools/rf_match.py` | Matching network, harmonic filter and 50 ohm line |

Once the design is edited by hand in KiCad, stop using `build.sh`: it overwrites the board.

## Fabrication

* 4 layers, 1.6 mm, stack-up JLC04161H-7628 (0.21 mm of prepreg between layers 1 and 2). With another stack-up recalculate
  the 0.38 mm antenna line with `rf_match.py`.
* Layers: signal and ground / ground / supply (3.3 V, and a separate area for the radio) / signal and ground.
* Smallest track and gap 0.18 / 0.15 mm, smallest hole 0.3 mm. Holes under the two QFN chips: ask for filled or plugged vias, or
  accept some loss of solder.
* Check stock and every MPN of the BOM before ordering: they come from the design, not from a purchase.

## Radio section

The topology follows Semtech's reference module SX1276RF1JAS (application note AN1200.19, figure 3). That note does not
give the component values nor the load impedance of PA_BOOST above 490 MHz. From its 13.7 to 14 ohm at 434-490 MHz this
design **assumes 14 ohm** at 868 MHz.

| Path | Fitted | To do on the first board |
|---|---|---|
| Transmit | 14 to 50 ohm match and low-pass with a notch; calculated 0.5 dB of loss, -39 dB at the second harmonic | Measure power and harmonics, adjust L2, C28, L3, C29, C30 |
| Receive | Through line (L4 = 0 ohm) | Match RFI_HF with C31, L4, C32: until then sensitivity is worse than the datasheet |
| Antenna | Through line (L5 = 0 ohm) | Match the antenna in its enclosure with C35, L5, C36 |

For 433 MHz the radio would need its other pins (RFO_LF, RFI_LF): this revision does not support it.

**Never transmit without an antenna**: it can destroy the power amplifier.

> Looking for a board to use? See the family in [`hardware`](https://github.com/aris-radio/hardware). This one is for whoever wants the radio chip on their own board.

## Bring-up

1. Without the radio section powered (FB1 not fitted): 3.3 V present, the chip answers over SWD.
2. `./FLASH.sh swd` in `firmware-stm32f4xx`; `arisr info` answers over USB and says `unprovisioned`. It does not look for the radio until it is configured.
3. Fit FB1, connect the 50 ohm load or an antenna to U.FL, and configure it: `arisr config --net-a TEST --region EU868 --power 2`, with your region. `arisr info` says `radios 1`.
4. Measure on U.FL before raising the power.

Licence: [CERN-OHL-S-2.0](LICENSE).
