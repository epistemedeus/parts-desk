# Parts Desk Python service

Run the reference service with Python 3.12 in this directory.

```sh
python3 -m pip install -r requirements.txt
python3 tests.py
PARTS_DESK_ORIGIN=http://127.0.0.1:7860 python3 app.py
```

The examples below use the live service. Replace its origin with your own when running locally.

Check a robot part before you order. Get the exact part code, conflicting specification rows, source links and a question you can send to the seller in English or Chinese.

* **SO101 leader**. Confirm the C046 gear ratio. One datasheet prints different ratios on the cover and in its gear table.
* **OpenArm 2.0**. Ask which motor revision will ship for each joint. A single letter separates the J3 and J4 part numbers.

## Two calls

```
GET https://parts-desk.epistemedeus.workers.dev/v1/parts/so101
GET https://parts-desk.epistemedeus.workers.dev/v1/parts/openarm
```

```
curl -sS https://parts-desk.epistemedeus.workers.dev/v1/parts/so101
curl -sS https://parts-desk.epistemedeus.workers.dev/v1/parts/ST-3215-C046
curl -sS https://parts-desk.epistemedeus.workers.dev/.well-known/agent-card.json
```

`GET /` returns those two calls and a next action. `GET /v1/parts/{part_id}` returns one public part. Unknown identifiers return the known examples.

## Agent interfaces

- A2A card: `GET /.well-known/agent-card.json`
- A2A JSON-RPC: `POST /a2a`
- MCP Streamable HTTP: `/mcp`

Send a catalog name or a public part identifier. Run the following A2A request.

```
curl -sS https://parts-desk.epistemedeus.workers.dev/a2a \
  -H "Content-Type: application/json" \
  -H "A2A-Version: 1.0" \
  -d '{"jsonrpc":"2.0","id":"1","method":"SendMessage","params":{"message":{"messageId":"msg-1","role":"ROLE_USER","parts":[{"text":"Show SO101 leader parts"}]}}}'
```

The service accepts a catalog name or a public part identifier and returns the public record immediately.

## What the records show

The SO101 leader list uses C044 and C046 as separate 7.4 V servos. One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. Two public C044 sheets print different stall torque.

On OpenArm 2.0, J3 is DM-J4340P-2EC and J4 is DM-J4340-2EC. The BOM does not name a revision. Unlabeled or V1.0 pages list 9 N.m rated and 27 N.m peak. Pages labeled V1.1 list 12 N.m rated and 40 N.m peak.

Buyer questions in English and Chinese are on each catalog response. A quote link is on the same record.

## Quote requests

For a supplier comparison, a bilingual bill of materials and simulator pack, or a factory export kit, [see prices and deliverables](https://parts-desk.epistemedeus.workers.dev/v1/offers). Send the part code, revision if known and intended use to contact@neomorphic.io.

## Replay

`dataset.json` is the public projection. Check its SHA-256 against `release.json` before reuse. Source URLs and stored hashes are on each record.

Dated 2026-12-26. Public origin https://parts-desk.epistemedeus.workers.dev
