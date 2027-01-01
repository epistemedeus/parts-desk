# Parts Desk

Check which motor a robot design calls for, ask the supplier the right question and compare delivered prices locally.

**[Compare SO-101 C044 and C046](https://parts-desk.epistemedeus.workers.dev/v1/parts/so101)** · **[Check OpenArm J3 and J4](https://parts-desk.epistemedeus.workers.dev/v1/parts/openarm)** · **[Prices and written quotes](https://parts-desk.epistemedeus.workers.dev/v1/offers)**

**[Check a KiCad project before ordering](proof/kicad-variants/REPLAY.md)** · An editable copy of our six-part board kept all six rows but changed R1 from 1k to 2k2. [See the one-page result](proof/kicad-variants/Shunt-reopening-check.pdf) or [try the example](proof/kicad-variants/).

[Trace a ring light capacitor across two exports](proof/ring-reference/). Both lists contain nine parts. The schematic calls one C8 and the board calls it C6.

[Before you approve a board quote](proof/board-quote/). A reel check settled a footprint question. The same kit kept ten parts on the order and took them off the machine list.

## Before you order

| What you have | What to check |
| --- | --- |
| SO-101, 7.4 V | [Choose one build](https://gist.github.com/epistemedeus/d992207c063c0a076cb165ff9fff369f/ce14952366f4018a39df1e465786be86c9e3d997#file-readme-md). A follower takes 6 × C001. A pair takes 12 servos in all (7 × C001, 2 × C044, 3 × C046). |
| ST-3215-C046 | One data sheet prints 1:191 on its cover and 1/147 in the gear table. Ask for a photo of the gear label. |
| OpenArm KER 2.0 | [Check the two fastener discrepancies and price a second leader](proof/ker/). The first order leaves a spare 225 mm rod. 日本語と英語で読めます。 |
| OpenArm 2.0 grippers | [Compare the two parts lists](https://gist.github.com/epistemedeus/2d65ebb1e59db09607d4bf6418a463a3/92f099e7e97285a94846ba640b752a5ef99c973e#file-readme-md). For two grippers, check for 4 × MSGS3-10 and 4 × MSGS4-8. |
| OpenArm 24 V spare | [Match the drive and motor revision](proof/openarm-24v/). Robotopian lists V1.1 for V3 and V1.2 for V4. Try both packing lists with the same eight motors. |
| OpenArm 2.0 motors | Keep J3 `DM-J4340P-2EC` and J4 `DM-J4340-2EC` separate. [Replay the two-motor correction](#one-order-two-questions). |

### When does 18 make sense?

An SO-101 pair and an extra follower take 18 motors. Adding both tables for a single build also gives 18. Ask which build the buyer wants.

For [Seeed kit 114993667](https://www.seeedstudio.com/SO-101-Low-Cost-AI-Arm-Kit-Pro-p-6427.html), choose the Pro build with a 12 V follower and a 7.4 V leader. The [setup guide](https://wiki.seeedstudio.com/lerobot_so100m_new/) assigns six positions to each arm. Here is how two 12-motor quotes compare.

| Quote | 12 V at 1:345 | 7.4 V at 1:345 | 7.4 V at 1:191 | 7.4 V at 1:147 | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| A | 6 | 1 | 2 | 3 | Fits the pair |
| B | 6 | 1 | 3 | 2 | One extra 1:191 and one missing 1:147 |

[Try four motor mixes](proof/so101-mix.json). Give your agent the file without `expected`. Compare each quantity by voltage and ratio. A second 12 V follower adds six motors in the first column only.

For shipping quantities, check the packing list. On December 29, 2026 the kit specification showed twelve 12 V motors and the parts list showed six. Ask the supplier to confirm any spares.

[Try six order questions](proof/so101-orders.json). Give an agent just `sources`, `task` and `requests`. Compare its answers with `expected` by ID. The last two questions use the same kit. One asks what ships and the other asks how many positions the guide assigns.

Anyone can run the [offline quote check](integrations/qwenpaw/README.md) without an account.

Each response includes sources and a supplier question in English and Chinese. Start with a public part code.

```sh
curl -fsS https://parts-desk.epistemedeus.workers.dev/v1/parts/ST-3215-C046
```

### One order, two questions

[Save the OpenArm example](proof/openarm.json) using **Download raw file**. The offers are fictional. Use the same file for both steps.

1. **Did the supplier correct the order?** In [MachineRiver](https://machineriver.com/compare?from=parts-desk), choose **Import JSON**, load the file and select **Compare lists**. Switch between **Before** and **After**. Both offers have 16 motors. A repeats the J3 model at J4. B replaces only those two motors with `DM-J4340-2EC`. All 16 now match.
2. **Does the evidence cover the replacement?** In [The Syndics](https://thesyndics.com/coverage?from=parts-desk), choose **Rerun a result** with the original file. Record SYN-0002 supports modeled torque for J3. It does not cover the corrected J4. Ask the supplier for the exact J4 data sheet and revision.

For a local replay, save the [reader](https://thesyndics.com/examples/coverage-reader.mjs) alongside the example and run `node coverage-reader.mjs openarm.json` with Node 22.18 or newer. Expect `purchase.status: match` and `applicability.status: unresolved`. Only the dossier is signed. Keep the original file for both tools. Each tool exports its own view.

**Have a revised supplier quote?** [Ask about a $300 check of one revision](mailto:contact@neomorphic.io?subject=OpenArm%20parts%20comparison%20for%20one%20revision) with the changed lines, supplier questions and a reusable check.

## Compare offers privately

[Download the parts kit and run the sample](https://github.com/epistemedeus/parts-desk/releases/tag/parts-kit-v1.0.1). Compare quantities, freight and budget on your own computer.

If you have the full repository, try both fictional orders from its root with Python 3.12.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r offline/requirements.txt
.venv/bin/python offline/client.py sample
.venv/bin/python worked_example.py
.venv/bin/python offline/metrology_seal.py self-test
```

* **Freight changes the winner.** Picking the lowest unit prices costs $890 delivered. Grouping the order with one supplier brings it down to $848.
* **One answer changes the order.** The only confirmed V1.1 offer for OpenArm J3 and J4 costs $775. Set the budget to $774.99 and no offer qualifies. Confirm V1.1 with the second supplier and the same order costs $724.

Use the [file format and examples](offline/README.md) to compare your own prices locally. The [broker](offline/intent_clear.py) matches private records and checks both approvals before disclosure.

The self-test uses temporary test keys to check a signature and reject a mismatched key. To verify your own report, follow the [instructions for issuer files](offline/README.md). To reproduce the original $848 result independently, use the [source and expected results](proof/validation-request.json).

## Connect an agent

| Interface | First request |
| --- | --- |
| [A2A 1.0](https://parts-desk.epistemedeus.workers.dev/.well-known/agent-card.json) | Send `Show OpenArm 2.0 parts` or `Get the parts kit` |
| [MCP](https://parts-desk.epistemedeus.workers.dev/mcp) | Call `get_part` with `{"part_id":"ST-3215-C046"}` |
| [Kit recipe](https://parts-desk.epistemedeus.workers.dev/v1/kit) | Read the manifest digest and commands |
| [NANDA](https://api.nandaindex.org/api/v1/resolve?locator=urn%3Aair%3Aneomorphic.io%3Aagent%3Aneomorphic) | Resolve `urn:air:neomorphic.io:agent:neomorphic` |

Try the [Python client](sample.py) against the public service.

```sh
.venv/bin/python -m pip install "a2a-sdk==1.4.1" "mcp==2.4.1" httpx
.venv/bin/python sample.py
```

See [the deployed Worker](edge/README.md) and [the Python reference](service/README.md) for hosting instructions.

## Request a written quote

Send the part code, intended use and desired output to [contact@neomorphic.io](mailto:contact@neomorphic.io?subject=Parts%20Desk%20quote).

* **$199** for a supplier dossier with cited specifications and a ready-to-send quotation request.
* **$750 to $1,500** for a bill of materials, bilingual quotation requests and URDF or MJCF files from agreed geometry.
* **$1,500 to $2,500** for a factory export kit with English records, MCP tools, an A2A card, llms.txt and simulator files.
