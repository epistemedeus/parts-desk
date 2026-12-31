# Can the returned KiCad project replace the original?

The returned copy worked for the **Trim** build. When we reopened **Default**, the resistor at R1 was 2k2 instead of 1k. The drawings showed the same revision and both lists still had six rows. Keep the original for future edits.

[Print the comparison](Shunt-reopening-check.pdf) · [Get the Python command](replay.py) · [Download the Shunt board](Shunt-KiCad10.zip)

## Compare two projects

Save the raw [replay.py](replay.py) file to a trusted tools directory. Use Python 3.10 or newer with `kicad-cli` 10 on PATH. We tested with KiCad 10.0.9. Unpack each project in its own directory.

```sh
python3 -I replay.py original/Board.kicad_pro returned/Board.kicad_pro
```

| Exit | Decision |
| --- | --- |
| 0 MATCH | The checked outputs and symbol fields agree. |
| 1 HOLD | Review the first reference and the other changes before replacing the original. |
| 2 INCOMPLETE | Keep the original. Check the named input or export and rerun. |

In CI use the same command and keep its exit code. Reports can contain part and supplier data. Treat logs like the inputs.

## Try Shunt

Save `replay.py` inside the unpacked Shunt folder beside `Shunt.kicad_pro`. Run this command there.

```sh
python3 -I replay.py --demo
```

You should see **HOLD** with exit code **1**. The demo writes Trim’s value into the default R1 in two temporary files. No row counts change.

```text
HOLD   |  2 of 3 builds changed
First  Default / R1  |  BOM + POS (both runs)  |  Value 1k -> 2k2  qty 1
```

For a positive control, compare the untouched board with itself. Expect **MATCH** and exit code **0**.

```sh
python3 -I replay.py Shunt.kicad_pro Shunt.kicad_pro
```

## Can you trust a placement file with 109 rows?

The [Open Pedalboard team](https://github.com/pedalboard/pedalboard-hw/issues/44) wanted ten hand-fitted parts on the order and off the machine. The [follow-up](https://github.com/pedalboard/pedalboard-hw/pull/47#issuecomment-8230287338) also required the schematic to carry the change. CM1 spans two sheets. Both units must carry the exclusion.

Unpack the [original](https://github.com/pedalboard/pedalboard-hw/tree/dbaf003e4e3f4e5caea0b83b202ecbe7e14cd62a) under `parent/` and the [accepted change](https://github.com/pedalboard/pedalboard-hw/tree/bb95478a52b6faac91805b15baf46961909d587d) under `merge/`. Run the comparison from their common directory.

```sh
python3 -I replay.py --smd-only parent/pedalboard-hw.kicad_pro merge/pedalboard-hw.kicad_pro
```

The machine file includes four fiducials. These are row counts with DNP parts omitted. We made the last four controls in disposable copies.

| Project | Purchasing | Machine | What to look for |
| --- | ---: | ---: | --- |
| Parent | 138 | 119 | Ten extra placements |
| Accepted change | 138 | 109 | CM1, J9, J14, J28 and SW5 through SW10 stay on the order |
| New board with old schematic | 138 | 109 | All ten schematic exclusions missing |
| Restore only CM1 unit 2 | 138 | 109 | All CSV rows and component XML still agree with the accepted change |
| Restore SW10 and exclude R18 | 138 | 109 | Wrong parts, right counts |
| Mark the ten DNP instead | 128 | 109 | Ten missing purchases |

The first comparison should say **HOLD**. Review the exact ten changes, then regenerate the placement file from the accepted revision. For a later handoff, compare the return to that revision. Here is what the command prints if just the second CM1 unit lost its setting.

```text
HOLD   |  Assembly changed
First  Default / CM1  |  SCH  |  NoPos yes -> unit 1 yes, unit 2 no (XML yes)
```

`NoPos yes` means to exclude a part from placement. Confirm the hand-fit list with the assembler. A previously saved machine job can still contain old instructions.

## What the comparison covers

- Use a complete, annotated, self-contained project with one same-stem schematic and board. Linked sheets must be regular sibling files. Use an explicit `schematic.variants` list, empty for default only. Missing or renamed selections stop the run before export.
- Each side gets fresh copies and isolated settings. Each build gets four separate KiCad processes. Default omits `--variant`. Named BOM rows must echo the selected name. A star marks a second export with `--exclude-dnp`.
- BOM compares one unit per reference, value, footprint, DNP, board exclusion and the literal fields `MPN`, `Manufacturer`, `Supplier` and `Unit` when populated. POS independently compares membership, value, package, side, rotation and absolute X/Y in mm. Add `--smd-only` for surface-mount positions. Both full lists must have rows. Absence on one list says nothing about the other.
- SCH checks unit names and effective DNP, BOM and position exclusions, including variant changes. When the XML lists several units of one component, the command reads their settings in the staged schematics too. An unresolved unit or a conflict between filtered and full rows stops the comparison. An explicit setting equal to the inherited value can compare the same.

The command runs native exports in temporary directories. It leaves the originals alone and writes the report to your terminal. Use the result to review assembly lists. Check electrical performance and fabrication plots separately.

## Need a second check?

[Request a comparison](mailto:contact@neomorphic.io?subject=KiCad%20assembly%20comparison) for one agreed board and two builds. USD 240 includes a part-by-part report, a review of any discrepancies and one retest. Start with the two build names and the decision you need to make.
