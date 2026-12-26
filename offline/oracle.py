"""Independent small-range brute-force oracle for allocate() fixtures.

Does not import shipping or OR-Tools. Enumerates integer offer quantities.
"""

from __future__ import annotations

from itertools import product


def min_order(offer: dict) -> int:
    return max(int(offer["moq"]), 1)


def plan_cost(chosen: dict, offers: list[dict]) -> int:
    goods = 0
    used = set()
    by_key = {(o["supplier"], o["sku"]): o for o in offers}
    freight_of = {o["supplier"]: o["freight_cents"] for o in offers}
    for key, qty in chosen.items():
        if qty:
            offer = by_key[key]
            goods += qty * offer["unit_cents"]
            used.add(offer["supplier"])
    return goods + sum(freight_of[s] for s in used)


def feasible_plan(lines, offers, budget_cents, chosen: dict) -> bool:
    demand = {row["sku"]: row["quantity"] for row in lines}
    filled = {sku: 0 for sku in demand}
    by_key = {(o["supplier"], o["sku"]): o for o in offers}
    for (supplier, sku), qty in chosen.items():
        if qty == 0:
            continue
        offer = by_key.get((supplier, sku))
        if offer is None or sku not in demand:
            return False
        if qty < min_order(offer) or qty > offer["capacity"]:
            return False
        filled[sku] += qty
    if any(filled[sku] != demand[sku] for sku in demand):
        return False
    return plan_cost(chosen, offers) <= budget_cents


def brute_force(lines, offers, budget_cents, *, max_nodes: int = 200000):
    """Return (best_cost or None, nodes_visited, exhausted)."""
    demand = {row["sku"]: int(row["quantity"]) for row in lines}
    usable = []
    for offer in offers:
        sku = offer["sku"]
        if sku not in demand or demand[sku] == 0:
            continue
        usable.append(offer)

    ranges = []
    keys = []
    for offer in usable:
        cap = min(int(offer["capacity"]), demand[offer["sku"]])
        lo = min_order(offer)
        values = [0]
        if cap >= lo:
            values.extend(range(lo, cap + 1))
        keys.append((offer["supplier"], offer["sku"]))
        ranges.append(values)

    best = None
    nodes = 0
    exhausted = True
    if not keys:
        cost = 0
        return (0 if cost <= budget_cents and all(q == 0 for q in demand.values()) else None, 1, True)

    for combo in product(*ranges):
        nodes += 1
        if nodes > max_nodes:
            exhausted = False
            break
        chosen = {keys[i]: combo[i] for i in range(len(keys))}
        filled = {sku: 0 for sku in demand}
        ok = True
        for (supplier, sku), qty in chosen.items():
            filled[sku] += qty
        if any(filled[sku] != demand[sku] for sku in demand):
            continue
        cost = plan_cost(chosen, offers)
        if cost <= budget_cents and (best is None or cost < best):
            best = cost
    if all(q == 0 for q in demand.values()):
        best = 0 if 0 <= budget_cents else None
    return best, nodes, exhausted


def unit_price_sort_cost(lines, offers, budget_cents):
    """Greedy fill by ascending unit price, then freight. Used as a counterexample."""
    demand = {row["sku"]: int(row["quantity"]) for row in lines}
    remaining = dict(demand)
    chosen = {}
    ranked = sorted(offers, key=lambda o: (o["unit_cents"], o["freight_cents"], o["supplier"], o["sku"]))
    for offer in ranked:
        sku = offer["sku"]
        need = remaining.get(sku, 0)
        if need <= 0:
            continue
        cap = min(offer["capacity"], need)
        take = cap
        if take == 0:
            continue
        if take < min_order(offer):
            continue
        chosen[(offer["supplier"], offer["sku"])] = take
        remaining[sku] -= take
    if any(v != 0 for v in remaining.values()):
        return None
    cost = plan_cost(chosen, offers)
    if cost > budget_cents:
        return None
    return cost
