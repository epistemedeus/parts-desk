# Parts Desk by Neomorphic

Check a robot part before you order. Get the exact part code, conflicting specification rows, source links and a question you can send to the seller in English or Chinese.

* **SO101 leader**. Confirm the C046 gear ratio. One datasheet prints different ratios on the cover and in its gear table.
* **OpenArm 2.0**. Ask which motor revision will ship for each joint. A single letter separates the J3 and J4 part numbers.

Public part checks are free. Written quotes go to contact@neomorphic.io.

| Offer | Price |
| --- | --- |
| Factory and specification dossier with supplier records, cited data sheets, differences to confirm and a ready-to-send request for quotation. | USD 199 |
| Bill of materials, English and Chinese quotation requests and URDF or MJCF simulator files from agreed geometry. | USD 750 to 1500 |
| Factory export kit with English part records, MCP tools, an A2A card, llms.txt and simulator files from agreed geometry. | USD 1500 to 2500 |

## Two calls

Use these URLs in a browser or agent.

```
GET https://parts-desk.epistemedeus.workers.dev/v1/parts/so101
GET https://parts-desk.epistemedeus.workers.dev/v1/parts/openarm
```

```
curl -sS https://parts-desk.epistemedeus.workers.dev/v1/parts/so101
curl -sS https://parts-desk.epistemedeus.workers.dev/v1/parts/ST-3215-C046
curl -sS https://parts-desk.epistemedeus.workers.dev/v1/offers
curl -sS https://parts-desk.epistemedeus.workers.dev/.well-known/agent-card.json
```

`GET /` returns those catalog calls, the quote address and the current prices. `GET /v1/parts/{part_id}` returns one public part. Unknown identifiers return the known examples. `HEAD` is supported on the GET routes.

## Agent interfaces

- A2A card: `GET /.well-known/agent-card.json`
- A2A JSON-RPC: `POST /a2a`
- MCP Streamable HTTP: `/mcp`
- Discovery text: `GET /llms.txt`
- Registration: `GET /.well-known/agent-registration.json`
- Parts kit recipe: `GET /v1/kit`

Send a catalog name or a public part identifier. To get the offline kit recipe, send `Get the parts kit` or `{"operation":"kit"}`.

```
curl -sS https://parts-desk.epistemedeus.workers.dev/a2a \
  -H "Content-Type: application/json" \
  -H "A2A-Version: 1.0" \
  -d '{"jsonrpc":"2.0","id":"1","method":"SendMessage","params":{"message":{"messageId":"msg-1","role":"ROLE_USER","parts":[{"text":"Show SO101 leader parts"}]}}}'
```

The A2A reply is an immediate message with the same public record as text and as data. The service does not keep task history.

## Parts kit

`GET /v1/kit` returns the recipe for the offline kit. The A2A card lists the skill Get the parts kit and points `documentationUrl` at `/llms.txt`. MCP tool `get_parts_kit` returns the same typed recipe.

The recipe names the canonical repository `https://github.com/epistemedeus/parts-desk` and the SHA-256 of `offline/release.json`. Run the listed commands in order from the repository root with Python 3.12. Parts lists and offers stay in local files. The sample command prints a fictional feasible plan. The last command checks a pinned signature on ephemeral synthetic TEST keys. Written quotes go to contact@neomorphic.io. Prices are on `GET /v1/offers`.

## What the records show

The SO101 leader list uses C044 and C046 as separate 7.4 V servos. One public C046 sheet prints 1:191 on the cover and 1/147 in the gear-ratio row. Two public C044 sheets print different stall torque.

On OpenArm 2.0, J3 is DM-J4340P-2EC and J4 is DM-J4340-2EC. The BOM does not name a revision. Unlabeled or V1.0 pages list 9 N.m rated and 27 N.m peak. Pages labeled V1.1 list 12 N.m rated and 40 N.m peak.

Buyer questions in English and Chinese are on each catalog response. Prices and the quote address are on `GET /` and `GET /v1/offers`.

## Deploy on Cloudflare Workers Free

The runtime file is `worker.js`. It is one ES module with the public dataset already inside. It needs no API token, no KV, and no other Cloudflare product.

1. Create a Worker in the Cloudflare dashboard.
2. Open Edit code.
3. Replace the default module with the contents of `worker.js`.
4. Save and deploy.
5. Open the new Worker origin and confirm the two catalog calls.

The Worker builds its public links from the incoming `https://*.workers.dev` request. It does not copy other Host values into those links.

See the [current runtime limits](https://developers.cloudflare.com/workers/platform/limits/).

## Rebuild and local check

Use Python 3.12 and a local [workerd](https://www.npmjs.com/package/workerd) binary dated December 1, 2026 or later.

`dataset.json` is the public projection. Its SHA-256 is `fbfdf895a066ca29e836274a2a9bf289b53b6cbcbf3ba94bd307b0819b566ad6`.

```
python3 -m pip install -r ../service/requirements.txt
python3 generate.py
WORKERD_BIN="$(command -v workerd)" python3 tests.py
```

`generate.py` uses the original `catalog.py` functions to precompute the public records, then writes `worker.js`. `tests.py` starts the published `workerd` runtime locally. It does not upload the Worker or call Cloudflare.

`GET /v1/usage` reports in-memory lookup counts for the current isolate. Those counts reset when the isolate restarts. They are not durable metrics, independent users, or revenue.

Dated 2026-12-26.
