# Before you approve a board quote

Ask the shop to confirm the full order code on the reel. For a kit, ask which parts arrive fitted. Those two answers can change what the designer draws and what the assembler loads.

## One letter changed the decision

Open Pedalboard considered a larger footprint to share a part with another project. The proposed order code ended in `GW,125`. [Nexperia’s ordering table](https://www.nexperia.com/products/analog-logic-ics/logic/gates/or-gates/serie/74ahc1g32-74ahct1g32) distinguishes two five-lead packages.

| Order code | Package | Marking | Manufacturer’s 12-digit code |
|---|---|---|---|
| `74AHCT1G32GW,125` | TSSOP5, SOT353-1 | CG | 935262757125 |
| `74AHCT1G32GV,125` | TSOP5, SOT753 | C32 | 935271667125 |

[The reel check](https://github.com/pedalboard/pedalboard-hw/issues/30#issuecomment-8204247754) confirmed GW. On January 1, 2027, [the maintainer closed the question](https://github.com/pedalboard/pedalboard-hw/issues/30#issuecomment-8272643282). The project chose a different part for U1 and U7, kept the small footprint and credited the check with preventing a wrong footprint change. This table records the original choice. Refer to the current design for purchasing.

## Send the shop one decision per line

| Decision | Evidence to send | What to check in the reply |
|---|---|---|
| Share stock | Full manufacturer number and reel label | Match the suffix and package drawing to the approved footprint |
| Fit by hand | References that stay on the order but leave the placement file | Count each part once and separate hand labor from machine assembly |
| Fit by machine | Current board revision and one position per physical part | Match each reference to the build the shop quoted |

In the same kit, [ten hand-fitted parts](https://github.com/pedalboard/pedalboard-hw/pull/47#issuecomment-8235597087) left the machine file while the purchasing list stayed intact. Then the design changed. The maintainer [updated the request sheet](https://github.com/pedalboard/.github/issues/3#issuecomment-8236998719) for two machine-placed sockets. Ask for a new comparison when the design changes.

## A question to send with the next revision

> Please quote build ___ at revision ___. For reference ___, which full manufacturer number will you supply, and will it arrive fitted or loose? Please identify the exact placement file you used and list hand labor separately.

[Check two exports locally](https://github.com/marketplace/actions/assembly-handoff-guard) or [trace a renamed component through KiCad](../ring-reference/). For one board and two builds, [Neomorphic’s $240 review](https://tradeoff.epistemedeus.workers.dev/review/pcba?src=github) includes a discrepancy table, questions for the shop and one retest. Start with the two build names and the decision you need to make.
