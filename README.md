# Parts Desk

Check which motor a robot design calls for, ask the supplier the right question and compare delivered prices locally.

**[Check SO101 leader servos](https://parts-desk.epistemedeus.workers.dev/v1/parts/so101)** · **[Check OpenArm J3 and J4](https://parts-desk.epistemedeus.workers.dev/v1/parts/openarm)** · **[Prices and written quotes](https://parts-desk.epistemedeus.workers.dev/v1/offers)**

## Before you order

| What you have | What to check |
| --- | --- |
| ST-3215-C046 | One data sheet prints 1:191 on its cover and 1/147 in the gear table. Ask for a photo of the gear label. |
| OpenArm 2.0 | Keep J3 `DM-J4340P-2EC` and J4 `DM-J4340-2EC` on separate lines. Ask which revision the seller will ship. |

Each response includes sources and a supplier question in English and Chinese. Start with a public part code.

```sh
curl -fsS https://parts-desk.epistemedeus.workers.dev/v1/parts/ST-3215-C046
```

## Compare offers privately

Run the fictional example with Python 3.12 from this repository.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r offline/requirements.txt
.venv/bin/python offline/client.py sample
```

The example has two lines. Sorting compatible offers by unit price gives a delivered cost of $890. Counting freight once per supplier finds an $848 plan. The default output shows a feasible plan with one supplier and keeps prices local.

Use the [file format and worked examples](offline/README.md) for your own data. The [evidence verifier](offline/metrology_seal.py) checks a report against the public keys you supply. The [local broker](offline/intent_clear.py) binds private records to commitment cards and checks both approvals before disclosure. Keep records, keys and broker state with the trusted operator.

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
