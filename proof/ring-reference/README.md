# Nine capacitors on each list. Which one is C8?

A ring light assembler comparing the [LumenPnP v4.2.0 release](https://github.com/opulo-inc/lumenpnp/releases/tag/v4.2.0) sees C8 only in the bill of materials and C10 only in the placement file. Both list nine 100 nF capacitors in the same package.

**Renaming C10 to C8 in the placement file would make the lists agree and give the wrong cross-reference.** Follow the path that KiCad saves between a symbol and its footprint. [Schematic C8](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1898-L1899) links to [board C6](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L830-L832). The footprint marked [C10](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L1114-L1116) links back to [schematic C5](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1889-L1890).

| Schematic and bill | Board and placement | Path ending | Top placement row¹ |
|---|---|---|---:|
| [C1](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1877) | [C9](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L1794) | `f00d4ba4` | 9 |
| [C2](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1880) | [C1](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L650) | `613eae4a` | 2 |
| [C3](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1883) | [C2](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L875) | `61419e99` | 3 |
| [C4](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1886) | [C3](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L695) | `6141a4c2` | 4 |
| [C5](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1889) | [C10](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L1114) | `614105b9` | 10 |
| [C6](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1892) | [C4](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L920) | `6141a969` | 5 |
| [C7](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1895) | [C5](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L740) | `6141aeba` | 6 |
| [C8](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1898) | [C6](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L830) | `6141b2c3` | 7 |
| [C9](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch#L1901) | [C7](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb#L785) | `6141b7ea` | 8 |

¹ Counting the header as row 1. The bottom placement file contains just the header.

## Reproduce from the release

Keep the [AutoBOM archive](https://github.com/opulo-inc/lumenpnp/releases/download/v4.2.0/Autobom-LumenPnP-v4.2.0.zip) zipped. Put [the schematic](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_sch) and [the board](https://github.com/opulo-inc/lumenpnp/blob/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight/ringLight.kicad_pcb) together in a directory named `ringLight`. Save [ringcheck.py](ringcheck.py) next to that directory and the archive. The script reads the files offline using Python 3.8 or later.

```sh
Z=Autobom-LumenPnP-v4.2.0.zip
python3 -I -S ringcheck.py "$Z" ringLight --prefix D
python3 -I -S ringcheck.py "$Z" ringLight --projections-only
python3 -I -S ringcheck.py "$Z" ringLight
```

| Run | Question | Result on v4.2.0 | Exit |
|---|---|---|---:|
| D | Do the eight light-emitting diodes keep their references? | All eight agree | 0 |
| C, exports only | Does each export match its own source? | Both agree | 0 |
| C, linked | Do the two sources agree for each stored path? | Nine reference differences | 1 |

Exit 2 means the reader could not verify the input. This example targets the flat KiCad 6 ring light project and its two placement files. It compares references, values and packages. For an assembly query, name the source revision and both linked designators. The check establishes a labeling difference only.

[Tagged source](https://github.com/opulo-inc/lumenpnp/tree/64cf68d5b7980f095ef11913065e7f45a1e3e447/src/PCB/ringLight) · Archive SHA-256 `8f46d30b4a990f48bb4f874716c49032c9b3fa0ca28f46c52fcd0385b5831572`. The original checker and this note are available under [Apache 2.0](LICENSE).
