# Parts quote check

Paste a public SO101 or OpenArm 2.0 label, or a supplier quote line. The checker returns the next decision and one question you can send back, in English and Simplified Chinese.

A mistyped OpenArm J3 line such as `DM-J4340X-2EC` stays unknown. The answer asks the supplier to quote `DM-J4340P-2EC` for J3 and to confirm the revision printed on the motor.

把公开的 SO101 或 OpenArm 2.0 型号，或供应商报价行贴进来。结果给出下一步决定，以及一条可直接发给供应商的中英文问句。

## Run from a fresh clone

Python 3.10 or later. Standard library only. No account.

```sh
git clone https://github.com/epistemedeus/parts-desk.git
cd parts-desk
printf '%s\n' '{"label":"ST-3215-C046"}' | python3 integrations/qwenpaw/quote_check.py
```

The same command works from any working directory if you pass the script path.

## Run from plugin.tgz

```sh
tar -xzf plugin.tgz
printf '%s\n' '{"label":"openarm","joint":"J3","quoted_sku":"DM-J4340X-2EC","revision":"V1.1"}' | python3 parts-quote-check/quote_check.py
```

## Build the plugin

From the repository root:

```sh
python3 integrations/qwenpaw/build.py
```

The builder writes `integrations/qwenpaw/.build/plugin.tgz`. QwenPaw 2.3.1.post1 can load that tree:

```sh
python3 -m pip install qwenpaw==2.3.1.post1
tar -xzf integrations/qwenpaw/.build/plugin.tgz
python3 -m qwenpaw.plugins.check parts-quote-check
python3 -m qwenpaw.plugins.check parts-quote-check --runtime
qwenpaw plugin install parts-quote-check
```

`quote_check.py` also runs without QwenPaw.

## Three inputs

1. Lookup

```json
{"label": "ST-3215-C046"}
```

Decision: `ask_supplier`. One public C046 sheet prints 1:191 on the cover and 1/147 in the gear table. The question keeps that difference.

2. Mistyped J3 quote

```json
{"label": "openarm", "joint": "J3", "quoted_sku": "DM-J4340X-2EC", "revision": "V1.1"}
```

Decision: `hold_quoted_substitution`. `DM-J4340X-2EC` stays unknown. Expected J3 part: `DM-J4340P-2EC`.

3. Named V1.1 quote

```json
{"label": "openarm", "lines": [{"quoted_sku": "DM-J4340P-2EC", "joint": "J3", "revision": "V1.1", "ratio": "40:1"}, {"quoted_sku": "DM-J4340-2EC", "joint": "J4", "revision": "V1.1", "ratio": "40:1"}]}
```

Decision: `confirm_named_revision`. The quote names V1.1, J3 `DM-J4340P-2EC` and J4 `DM-J4340-2EC`. Confirm that V1.1 is printed on each motor.

## Fields

| Field | Use |
| --- | --- |
| `label` | Public code such as `ST-3215-C046`, `DM-J4340P-2EC`, `so101`, `openarm`, `J3` or `J4` |
| `quoted_sku` | SKU printed on the quote line |
| `joint` | Target joint, `J3` or `J4` |
| `revision` | Revision printed on the quote |
| `ratio` | Ratio printed on the quote, such as `1/147` |
| `lines` | Two or more quote lines with the same fields |

Records come from [epistemedeus/parts-desk](https://github.com/epistemedeus/parts-desk) commit `84c12216ae555a7fc4cd4aadfb8b75cf9b08fb42`.
