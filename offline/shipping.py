"""Local multi-supplier integer allocation with one fixed freight fee per supplier.

Uses OR-Tools CP-SAT for ordinary cost minimization. No orders, payments, or
network calls. SKU strings are exact identities.
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from ortools.sat.python import cp_model


class AllocationError(ValueError):
    """Invalid allocate() input."""


def input_digest(lines: Any, offers: Any, budget_cents: Any) -> str:
    """Stable digest of the caller inputs after JSON canonicalization."""
    payload = {"lines": lines, "offers": offers, "budget_cents": budget_cents}
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def allocate(
    lines,
    offers,
    budget_cents,
    *,
    time_limit_s: float = 10.0,
    previous: dict | None = None,
    num_workers: int = 2,
) -> dict:
    """Split integer demand across eligible supplier offers under a budget.

    lines: iterable of {sku, quantity}
    offers: iterable of {supplier, sku, capacity, moq, unit_cents, freight_cents}
    budget_cents: integer cents, goods plus one freight fee per used supplier
    previous: optional prior allocate() result. Reused only when input_digest matches.
    time_limit_s: solver wall budget. On interruption the best feasible plan is returned.

    Returns a dict with feasible, optimal, status, costs, allocations, suppliers_used,
    input_digest, elapsed_s, and message. optimal is true only when CP-SAT proved it.
    """
    t0 = time.monotonic()
    digest = input_digest(lines, offers, budget_cents)
    try:
        demand, catalog, budget = _validate(lines, offers, budget_cents)
        limit = _validate_limit(time_limit_s)
        workers = _validate_workers(num_workers)
    except AllocationError as exc:
        return _result(
            feasible=False,
            optimal=False,
            status="invalid",
            digest=digest,
            elapsed=time.monotonic() - t0,
            message=str(exc),
        )

    if previous is not None:
        prev_digest = previous.get("input_digest") if isinstance(previous, dict) else None
        if prev_digest != digest:
            return _result(
                feasible=False,
                optimal=False,
                status="rejected",
                digest=digest,
                elapsed=time.monotonic() - t0,
                message="previous result rejected because inputs changed",
            )

    if all(qty == 0 for qty in demand.values()):
        return _finalize_plan(
            demand=demand,
            catalog=catalog,
            budget=budget,
            chosen={},
            digest=digest,
            elapsed=time.monotonic() - t0,
            optimal=True,
            status="optimal",
            message="zero demand",
        )

    model, qty_vars, use_offer, use_supplier, freight_of = _build_model(demand, catalog, budget)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max(0.01, float(limit))
    solver.parameters.num_search_workers = workers
    callback = _BestPlan(qty_vars, demand, catalog)
    status_code = solver.Solve(model, callback)
    elapsed = time.monotonic() - t0

    chosen = None
    proved_optimal = status_code == cp_model.OPTIMAL
    if status_code in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        chosen = {key: int(solver.Value(var)) for key, var in qty_vars.items()}
    elif callback.best is not None:
        chosen = callback.best
        proved_optimal = False

    if chosen is None:
        if status_code == cp_model.INFEASIBLE:
            return _result(
                feasible=False,
                optimal=False,
                status="infeasible",
                digest=digest,
                elapsed=elapsed,
                message="no allocation meets quantity, capacity, MOQ, and budget",
            )
        recovered = None
        if previous and previous.get("feasible") and previous.get("input_digest") == digest:
            recovered = _plan_from_previous(previous, demand, catalog, budget)
        if recovered is not None:
            return _finalize_plan(
                demand=demand,
                catalog=catalog,
                budget=budget,
                chosen=recovered,
                digest=digest,
                elapsed=elapsed,
                optimal=False,
                status="feasible",
                message="solver interrupted; reused previous feasible plan for the same inputs",
            )
        return _result(
            feasible=False,
            optimal=False,
            status="timeout",
            digest=digest,
            elapsed=elapsed,
            message="time budget ended before a feasible plan was proved",
        )

    status = "optimal" if proved_optimal else "feasible"
    message = "proved minimum cost" if proved_optimal else "best feasible plan within the time budget"
    return _finalize_plan(
        demand=demand,
        catalog=catalog,
        budget=budget,
        chosen=chosen,
        digest=digest,
        elapsed=elapsed,
        optimal=proved_optimal,
        status=status,
        message=message,
    )


def public_aggregate(result: dict) -> dict:
    """Buyer-facing totals only. Omits per-offer quantities."""
    return {
        "feasible": bool(result.get("feasible")),
        "optimal": bool(result.get("optimal")),
        "status": result.get("status"),
        "cost_cents": result.get("cost_cents"),
        "goods_cents": result.get("goods_cents"),
        "freight_cents": result.get("freight_cents"),
        "supplier_count": len(result.get("suppliers_used") or []),
        "line_count": len(result.get("allocations") or []),
    }


class _BestPlan(cp_model.CpSolverSolutionCallback):
    def __init__(self, qty_vars, demand, catalog):
        super().__init__()
        self._qty_vars = qty_vars
        self._demand = demand
        self._catalog = catalog
        self.best = None
        self.best_cost = None

    def on_solution_callback(self) -> None:
        chosen = {key: int(self.Value(var)) for key, var in self._qty_vars.items()}
        cost = _plan_cost(chosen, self._catalog)
        if self.best_cost is None or cost < self.best_cost:
            self.best = chosen
            self.best_cost = cost


def _validate(lines, offers, budget_cents):
    if not isinstance(budget_cents, int) or isinstance(budget_cents, bool) or budget_cents < 0:
        raise AllocationError("budget_cents must be a nonnegative integer")
    if not isinstance(lines, (list, tuple)):
        raise AllocationError("lines must be a list of {sku, quantity}")
    if not isinstance(offers, (list, tuple)):
        raise AllocationError("offers must be a list of offer objects")

    demand: dict[str, int] = {}
    for i, line in enumerate(lines):
        if not isinstance(line, dict):
            raise AllocationError(f"lines[{i}] must be an object")
        sku = line.get("sku")
        qty = line.get("quantity")
        if not isinstance(sku, str) or sku == "":
            raise AllocationError(f"lines[{i}].sku must be a nonempty string")
        if not isinstance(qty, int) or isinstance(qty, bool) or qty < 0:
            raise AllocationError(f"lines[{i}].quantity must be a nonnegative integer")
        if sku in demand:
            raise AllocationError(f"duplicate sku identity {sku!r} in lines")
        demand[sku] = qty

    catalog = []
    seen = set()
    freight_of: dict[str, int] = {}
    for i, offer in enumerate(offers):
        if not isinstance(offer, dict):
            raise AllocationError(f"offers[{i}] must be an object")
        supplier = offer.get("supplier")
        sku = offer.get("sku")
        if not isinstance(supplier, str) or supplier == "":
            raise AllocationError(f"offers[{i}].supplier must be a nonempty string")
        if not isinstance(sku, str) or sku == "":
            raise AllocationError(f"offers[{i}].sku must be a nonempty string")
        nums = {}
        for field in ("capacity", "moq", "unit_cents", "freight_cents"):
            value = offer.get(field)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise AllocationError(f"offers[{i}].{field} must be a nonnegative integer")
            nums[field] = value
        if nums["moq"] > nums["capacity"] and nums["capacity"] > 0:
            raise AllocationError(f"offers[{i}] moq exceeds capacity")
        key = (supplier, sku)
        if key in seen:
            raise AllocationError(f"duplicate offer for supplier {supplier!r} sku {sku!r}")
        seen.add(key)
        if supplier in freight_of and freight_of[supplier] != nums["freight_cents"]:
            raise AllocationError(f"supplier {supplier!r} has conflicting freight_cents")
        freight_of[supplier] = nums["freight_cents"]
        catalog.append(
            {
                "supplier": supplier,
                "sku": sku,
                "capacity": nums["capacity"],
                "moq": nums["moq"],
                "unit_cents": nums["unit_cents"],
                "freight_cents": nums["freight_cents"],
            }
        )
    return demand, catalog, budget_cents


def _validate_limit(time_limit_s) -> float:
    if isinstance(time_limit_s, bool) or not isinstance(time_limit_s, (int, float)):
        raise AllocationError("time_limit_s must be a positive number")
    if time_limit_s <= 0:
        raise AllocationError("time_limit_s must be a positive number")
    return float(time_limit_s)


def _validate_workers(num_workers) -> int:
    if not isinstance(num_workers, int) or isinstance(num_workers, bool) or num_workers < 1:
        raise AllocationError("num_workers must be a positive integer")
    return min(num_workers, 2)


def _min_order(offer) -> int:
    return max(int(offer["moq"]), 1)


def _build_model(demand, catalog, budget):
    model = cp_model.CpModel()
    qty_vars = {}
    use_offer = {}
    suppliers = sorted({o["supplier"] for o in catalog})
    freight_of = {o["supplier"]: o["freight_cents"] for o in catalog}
    use_supplier = {s: model.NewBoolVar(f"use_{s}") for s in suppliers}

    offers_for_sku: dict[str, list[int]] = {sku: [] for sku in demand}
    for idx, offer in enumerate(catalog):
        sku = offer["sku"]
        if sku not in demand or demand[sku] == 0:
            continue
        cap = min(offer["capacity"], demand[sku])
        min_q = _min_order(offer)
        x = model.NewIntVar(0, cap, f"q_{idx}")
        b = model.NewBoolVar(f"b_{idx}")
        qty_vars[(offer["supplier"], sku)] = x
        use_offer[(offer["supplier"], sku)] = b
        offers_for_sku[sku].append(idx)
        if cap < min_q:
            model.Add(x == 0)
            model.Add(b == 0)
        else:
            model.Add(x == 0).OnlyEnforceIf(b.Not())
            model.Add(x >= min_q).OnlyEnforceIf(b)
            model.Add(x <= cap).OnlyEnforceIf(b)
        model.AddImplication(b, use_supplier[offer["supplier"]])

    for sku, qty in demand.items():
        vars_ = [qty_vars[(catalog[i]["supplier"], sku)] for i in offers_for_sku[sku]]
        if qty == 0:
            continue
        if not vars_:
            dummy = model.NewIntVar(0, 0, f"missing_{sku}")
            model.Add(dummy == 1)
            continue
        model.Add(sum(vars_) == qty)

    for supplier in suppliers:
        related = [b for (sup, _sku), b in use_offer.items() if sup == supplier]
        if related:
            model.AddMaxEquality(use_supplier[supplier], related)
        else:
            model.Add(use_supplier[supplier] == 0)

    goods = []
    for (supplier, sku), var in qty_vars.items():
        unit = next(o["unit_cents"] for o in catalog if o["supplier"] == supplier and o["sku"] == sku)
        goods.append(var * unit)
    freight = [use_supplier[s] * freight_of[s] for s in suppliers]
    total = sum(goods) + sum(freight)
    model.Add(total <= budget)
    model.Minimize(total)
    return model, qty_vars, use_offer, use_supplier, freight_of


def _plan_cost(chosen, catalog) -> int:
    goods = 0
    used = set()
    by_key = {(o["supplier"], o["sku"]): o for o in catalog}
    for key, qty in chosen.items():
        if qty:
            offer = by_key[key]
            goods += qty * offer["unit_cents"]
            used.add(offer["supplier"])
    freight = sum(next(o["freight_cents"] for o in catalog if o["supplier"] == s) for s in used)
    return goods + freight


def _check_plan(demand, catalog, budget, chosen) -> str | None:
    by_key = {(o["supplier"], o["sku"]): o for o in catalog}
    filled = {sku: 0 for sku in demand}
    used = set()
    for (supplier, sku), qty in chosen.items():
        if qty < 0:
            return "negative quantity"
        offer = by_key.get((supplier, sku))
        if offer is None:
            return "unknown offer in plan"
        if qty == 0:
            continue
        if sku not in demand:
            return "plan uses undemanded sku"
        if qty < _min_order(offer) or qty > offer["capacity"]:
            return "plan violates MOQ or capacity"
        filled[sku] += qty
        used.add(supplier)
    for sku, qty in demand.items():
        if filled.get(sku, 0) != qty:
            return f"plan quantity mismatch for {sku}"
    cost = _plan_cost(chosen, catalog)
    if cost > budget:
        return "plan exceeds budget"
    return None


def _plan_from_previous(previous, demand, catalog, budget):
    allocations = previous.get("allocations")
    if not isinstance(allocations, list):
        return None
    chosen = {(o["supplier"], o["sku"]): 0 for o in catalog}
    for row in allocations:
        if not isinstance(row, dict):
            return None
        key = (row.get("supplier"), row.get("sku"))
        qty = row.get("quantity")
        if key not in chosen or not isinstance(qty, int) or isinstance(qty, bool):
            return None
        chosen[key] = qty
    if _check_plan(demand, catalog, budget, chosen) is not None:
        return None
    return chosen


def _finalize_plan(*, demand, catalog, budget, chosen, digest, elapsed, optimal, status, message):
    err = _check_plan(demand, catalog, budget, chosen)
    if err:
        return _result(
            feasible=False,
            optimal=False,
            status="invalid",
            digest=digest,
            elapsed=elapsed,
            message=f"internal plan check failed: {err}",
        )
    allocations = []
    goods = 0
    used = []
    seen_sup = set()
    by_key = {(o["supplier"], o["sku"]): o for o in catalog}
    for offer in catalog:
        qty = int(chosen.get((offer["supplier"], offer["sku"]), 0))
        if qty <= 0:
            continue
        line_cents = qty * offer["unit_cents"]
        goods += line_cents
        allocations.append(
            {
                "supplier": offer["supplier"],
                "sku": offer["sku"],
                "quantity": qty,
                "unit_cents": offer["unit_cents"],
                "line_cents": line_cents,
            }
        )
        if offer["supplier"] not in seen_sup:
            seen_sup.add(offer["supplier"])
            used.append(offer["supplier"])
    freight = 0
    freight_of = {o["supplier"]: o["freight_cents"] for o in catalog}
    for supplier in used:
        freight += freight_of[supplier]
    cost = goods + freight
    return {
        "feasible": True,
        "optimal": bool(optimal),
        "status": status,
        "cost_cents": cost,
        "goods_cents": goods,
        "freight_cents": freight,
        "budget_cents": budget,
        "allocations": allocations,
        "suppliers_used": used,
        "input_digest": digest,
        "elapsed_s": elapsed,
        "message": message,
    }


def _result(*, feasible, optimal, status, digest, elapsed, message):
    return {
        "feasible": feasible,
        "optimal": optimal,
        "status": status,
        "cost_cents": None,
        "goods_cents": None,
        "freight_cents": None,
        "budget_cents": None,
        "allocations": [],
        "suppliers_used": [],
        "input_digest": digest,
        "elapsed_s": elapsed,
        "message": message,
    }


def _cli(argv: list[str] | None = None) -> int:
    import argparse
    import sys
    from pathlib import Path

    parser = argparse.ArgumentParser(description="local freight-aware integer allocation")
    parser.add_argument("operation", choices=["allocate"])
    parser.add_argument("--input", required=True, help="JSON with lines, offers, and budget_cents")
    parser.add_argument("--time-limit-s", type=float, default=10.0)
    args = parser.parse_args(argv)
    try:
        payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
        result = allocate(
            payload.get("lines"),
            payload.get("offers"),
            payload.get("budget_cents"),
            time_limit_s=float(payload.get("time_limit_s") or args.time_limit_s),
        )
    except Exception:
        sys.stderr.write("The request was refused.\n")
        return 2
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0 if result.get("feasible") else 2


if __name__ == "__main__":
    raise SystemExit(_cli())
