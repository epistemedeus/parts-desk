# Compare quotes and freight offline

Compare a local parts list with local offers, then build a freight-aware allocation on your machine. The public result says whether a local plan exists. Supplier names, prices, destinations, and part numbers stay in files you keep.

## Install

Python 3.12 or compatible, plus the pinned packages:

```
python3 -m pip install -r requirements.txt
```

## Public comparison

Run the fictional sample, or bring your own packet that follows `schema.json` and `sample.json`:

```
python3 client.py sample
python3 client.py run --input sample.json
python3 client.py run --input packet.json
```

The sample asks for two joint motors with a named V1.1 revision. Wrong suffixes, the other revision, and unmarked offers drop out. A higher unit price can still win after one freight charge per supplier. Identical repeats of the same specification add their quantities. Two different specifications of one part code stop for a clarification before any plan. One missing revision holds the whole list. A named ratio that disagrees with the catalog record also holds. Repeated supplier rows must share the same price, capacity, and freight.

The public result contains `ok`, `feasible`, `status`, counts and a question for the buyer.

Write the local plan only when you ask for it:

```
python3 client.py run --input packet.json --private-out plan.private.json
```

That file is created once, with mode 0600. If the path already exists, the kit leaves it unchanged.

Keep the parts list and offers on the machine that runs the kit. Hand off only a later mutual-consent result.

## Direct module use

Compile a parts list:

```
python3 hardware_compiler.py compile --input lines.json
python3 hardware_compiler.py sample --example openarm_j3_j4
```

Compare one buyer record with one supplier record:

```
python3 intent_clear.py compare --buyer buyer.json --supplier supplier.json
```

Allocate freight with CP-SAT:

```
python3 shipping.py allocate --input allocate.sample.json
```

`allocate.sample.json` is a fictional compatible catalog. Freight is counted once per supplier. The approved budget covers goods plus that freight.

Read the unsigned metrology specimen, then run the isolated self-test. The self-test signs with ephemeral synthetic TEST keys, checks the pinned signature, and checks a wrong pin:

```
python3 metrology_seal.py sample
python3 metrology_seal.py self-test
```

To verify your own report, supply the two real files you hold:

```
python3 metrology_seal.py verify envelope.json --trusted pins.json
```

If `envelope.json` or `pins.json` is missing, the command exits and names the missing file. A valid signature is not a factory test, a registry record, or a physical measurement. Source hashes in the specimen and compiler citations are dated examples, not a live OEM certificate. Earlier English page hashes in those two modules can differ because they are separate dated captures.

## Invoice check

```
python3 client.py invoice --plan plan.json --invoice invoice.json
```

The invoice must match the local plan, count freight once per supplier, and stay inside the named budget.

## Commitments and consent

The local broker holds both input records and keeps the pair keys in its private state directory. Share only the resulting commitment cards. Each approval refers to the same two cards, revision and expiry. Run the fictional example from start to finish.

```sh
python3 intent_clear.py card-demo
python3 -m unittest tests.KitTests.test_broker_cli_mutual_reveal_and_unilateral_deny
```

The test shows two decisions. The buyer alone cannot open the pair. After the supplier consents to that same pair, the broker releases the agreed details. See [the complete local sequence](tests.py) for the record formats. Use a trusted operator for the broker. The example models both parties on one machine and does not establish outside identities.

## Before ordering

Ask for the revision printed on the actual units. Keep C044 and C046 on separate lines. Treat a feasible plan as a comparison to review before placing any order.
