# Shunt | KiCad 10 assembly comparison

Can an importer count every resistor correctly and still fit the wrong one?
Switch from the default assembly to **Trim**. All six references stay in
every file. R1 changes from 1k to 2k2 in both the BOM and the positions.

Unzip, enter the project directory and run with Python 3.9+ and
`kicad-cli` 10 on PATH. No Python packages or installed parts libraries
are needed.

```sh
python3 check.py
```

The command works in a temporary copy. It runs ERC, board DRC with
schematic parity, a schematic metadata check and 12 native CSV exports.
It compares each CSV by reference, including all position columns, then
checks the 18 rows in `matrix.csv`. A built-in negative control substitutes
the Base result for Trim R1 in memory and requires a value mismatch.

To inspect the design, open `Shunt.kicad_pro` and select the default,
**Trim** or **Bench** in the editor toolbar. Six 0805 resistors share two
copper rails. The footprint and symbol libraries travel with the project.
This is an export test coupon. No fabrication or electrical performance
is specified.

## Did the returned project preserve your other builds?

[Compare two unpacked projects](REPLAY.md) locally. In our [one-page example](Shunt-reopening-check.pdf), the returned copy works for Trim. Switch back to Default and both lists still call for the Trim resistor. Choose the original for edits.

The original ZIP contains the example and `check.py`. [Download the separate comparison command](replay.py) beside the unpacked files to run the demonstration.

## What to look for

Base means the default selection. Each named selection starts from Base.

| Ref | Base | Trim | Bench |
| --- | --- | --- | --- |
| R1 | 1k | 2k2 in BOM and positions | 1k |
| R2 | 4k7 | same | DNP, removed by both `--exclude-dnp` runs |
| R3 | 10k | same | Supplied separately, in positions only |
| R4 | 22k | same | Hand fitted, in BOM only |
| R5 | 47k | same | BOM says `Excluded from board`, still positioned |
| R6 | 100k | same | Unchanged control |

Base and Trim have six rows in every export. Bench has five BOM rows
and five positions. With `--exclude-dnp`, both counts drop to four.
The four BOM references are R1, R4, R5 and R6. The four placements are
R1, R3, R5 and R6. Comparing counts misses the exchange of R3 and R4.

## Test an importer

Emit a CSV with the header and keys in `matrix.csv`, using the importer's
own results. Run the same comparison with that file.

```sh
python3 check.py candidate.csv
```

Use one row per `build,ref` in any order. Missing, extra or duplicate keys,
malformed rows and differing fields fail with a nonzero exit. Values are
literal strings. Membership is 1 or 0. Use `-` for an unobserved value or
flag. A missing BOM row gives no evidence about its DNP or board flag.

| Columns | Native observation |
| --- | --- |
| bom, bom_value | BOM membership and Value |
| dnp, exclude_board | DNP and NoBoard cells in the ordinary BOM, 1 if marked |
| bom_no_dnp | BOM membership with `--exclude-dnp` |
| pos, pos_value | Position membership and Val |
| pos_no_dnp, pos_no_dnp_value | Position membership and Val with `--exclude-dnp` |

## Native inputs and commands

The project declares the names and descriptions under `schematic.variants`.
Each schematic override lives inside a symbol's
`instances / project / path / variant`. The board stores its own footprint
variants. Both sides carry the R1 Value field and R2 DNP. Schematic
`in_bom no` and `in_pos_files no` correspond to PCB `exclude_from_bom yes`
and `exclude_from_pos_files yes`. The R5 instance has `on_board no` for
Bench. KiCad 10.0.9 reports this in the schematic BOM. There is no matching
board variant switch here. The shared board keeps R5 and both position
exports list it. Keep this flag separate from placement membership.

These are the Bench commands. For Trim change the name. For Base omit
`--variant Bench`. Run each again with `--exclude-dnp` and a new output name.

```sh
kicad-cli sch export bom --fields Reference,Value,DNP,EXCLUDE_FROM_BOARD --labels Ref,Value,DNP,NoBoard --sort-field Reference --variant Bench -o Bench.bom.csv Shunt.kicad_sch
kicad-cli pcb export pos --format csv --units mm --side both --variant Bench -o Bench.pos.csv Shunt.kicad_pcb
```

The unmodified CSVs in `golden/` came from KiCad 10.0.9, Noble amd64
release package `10.0.9~ubuntu24.04.1`. The script joins actual exports.
It never removes rows to simulate a selection. The XML netlist check
confirms R4 also carries the hand-fit flag in the schematic.

Use one selection per process. In this build an unknown name produced
Base results without an error. Two names in one position command wrote
one file for the first name and left `${VARIANT}` literal in its filename.
A Trim fabrication PDF showed the base R1 text. Use the CSVs for this
comparison. No editor synchronization or manufacturing workflow is tested.

## Which sheet took R6 off the order?

[Open the separate **Option** example](./Shunt-Option.zip) in a fresh folder.
It contains eight KiCad project and library files. Five resistors are on the
root sheet. R6, 100k, is on the **Option** sheet, which is excluded from
the purchase list. The PCB carries the same exclusion.

In the Shunt folder, run these commands on a copy.

```sh
kicad-cli sch export bom --fields Reference,Value,DNP,EXCLUDE_FROM_BOARD --labels Ref,Value,DNP,NoBoard --sort-field Reference --exclude-dnp -o order.csv Shunt.kicad_sch
kicad-cli pcb export pos --format csv --units mm --side both --exclude-dnp -o machine.csv Shunt.kicad_pcb
```

With the default selection, `order.csv` has five parts. `machine.csv` still
lists R6. Excluding a part from purchasing and excluding it from
placement are two different decisions. If the shop must supply R6, ask
who will buy it before sending these files.

For export tools, compare the saved list to the explanation of what it
omits. In the 0.4.0 release of [HeyPCB’s local export](https://github.com/HeyPCB/heypcb-mcp/blob/6443a9451a50d6a6a8eeaba6de138df0de819e41/README.md#L768-L788),
the BOM had the expected five parts. A direct symbol exclusion named R6
in the omission list. The inherited exclusion produced the same five rows
and reported no omissions. The combined fabrication review caught the
exclusion in both cases when we required R6.

Checked with KiCad 10.0.9 on Linux. Archive SHA-256
`7758462757905474bce4fd6a6c0bae00723b322f962b055569c14c2b0a257622`.

## Reuse

Anyone may use, copy, modify, publish, distribute, sublicense or sell
these files for any purpose, with or without attribution. The files are
provided as is, without warranty.
