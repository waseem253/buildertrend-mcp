"""In-memory sample dataset shaped like the Buildertrend domain model.

This stands in for a live Buildertrend account so the connector can be run,
demoed and tested end-to-end with zero credentials. The shape of every record
(field names, nesting, status vocabulary) mirrors Buildertrend's real entities
so that swapping ``mode="mock"`` for ``mode="live"`` in the client is the only
change required once real API access is granted.

Company: Cornerstone Residential — a residential builder / home-additions firm.
"""

from __future__ import annotations

import copy
from typing import Any

COMPANY = "Cornerstone Residential"

# --------------------------------------------------------------------------
# Jobs. Each job embeds the collections Buildertrend ties to a project.
# Money is in USD. Dates are ISO-8601.
# --------------------------------------------------------------------------

_JOBS: dict[str, dict[str, Any]] = {
    "BT-2041": {
        "id": "BT-2041",
        "name": "Hargrove — Kitchen Remodel & Master Suite Addition",
        "status": "In Progress",
        "address": "1184 Larkspur Lane, Bend, OR 97703",
        "project_manager": "Dana Reyes",
        "contract_value": 186_400.00,
        "start_date": "2026-02-09",
        "estimated_completion": "2026-07-31",
        "percent_complete": 54,
        "contacts": [
            {
                "role": "Homeowner",
                "name": "Marcus Hargrove",
                "email": "m.hargrove@example.com",
                "phone": "541-555-0147",
            },
            {
                "role": "Homeowner",
                "name": "Priya Hargrove",
                "email": "priya.h@example.com",
                "phone": "541-555-0148",
            },
            {
                "role": "Architect",
                "name": "Lindgren Design Studio",
                "email": "studio@example.com",
                "phone": "541-555-0190",
            },
        ],
        "schedule": [
            {"item": "Demolition", "start": "2026-02-09", "end": "2026-02-16", "status": "Complete"},
            {"item": "Foundation — suite addition", "start": "2026-02-17", "end": "2026-03-06", "status": "Complete"},
            {"item": "Framing", "start": "2026-03-09", "end": "2026-04-03", "status": "Complete"},
            {"item": "Rough-in (MEP)", "start": "2026-04-06", "end": "2026-05-08", "status": "Complete"},
            {"item": "Insulation & drywall", "start": "2026-05-11", "end": "2026-06-05", "status": "In Progress"},
            {"item": "Cabinetry & millwork", "start": "2026-06-08", "end": "2026-06-26", "status": "Not Started"},
            {"item": "Finishes & punch list", "start": "2026-06-29", "end": "2026-07-31", "status": "Not Started"},
        ],
        "budget": {
            "estimated_cost": 151_900.00,
            "committed_cost": 138_200.00,
            "actual_cost": 92_640.00,
            "projected_margin_pct": 18.5,
            "lines": [
                {"category": "Demolition", "estimated": 7_800.00, "actual": 7_640.00},
                {"category": "Concrete & foundation", "estimated": 19_400.00, "actual": 20_110.00},
                {"category": "Framing & lumber", "estimated": 31_200.00, "actual": 30_850.00},
                {"category": "Plumbing", "estimated": 16_500.00, "actual": 14_020.00},
                {"category": "Electrical", "estimated": 14_900.00, "actual": 9_980.00},
                {"category": "HVAC", "estimated": 12_300.00, "actual": 0.00},
                {"category": "Cabinetry & countertops", "estimated": 28_600.00, "actual": 0.00},
                {"category": "Finishes & fixtures", "estimated": 21_200.00, "actual": 0.00},
            ],
            "provisional_allowances": [
                {"item": "Countertop stone selection", "allowance": 9_500.00, "status": "Open"},
                {"item": "Plumbing fixtures", "allowance": 6_200.00, "status": "Open"},
                {"item": "Lighting package", "allowance": 4_800.00, "status": "Selected"},
            ],
        },
        "purchase_orders": [
            {"po": "PO-5512", "vendor": "Cascade Lumber Co.", "amount": 30_850.00, "status": "Billed", "date": "2026-03-11"},
            {"po": "PO-5540", "vendor": "Highline Plumbing Supply", "amount": 14_020.00, "status": "Billed", "date": "2026-04-14"},
            {"po": "PO-5571", "vendor": "Bend Electrical Wholesale", "amount": 9_980.00, "status": "Partially Billed", "date": "2026-04-22"},
            {"po": "PO-5604", "vendor": "Summit HVAC", "amount": 12_300.00, "status": "Issued", "date": "2026-05-15"},
        ],
        "change_orders": [
            {
                "co": "CO-014",
                "description": "Upgrade master bath to curbless walk-in shower with linear drain",
                "amount": 4_350.00,
                "status": "Approved",
                "date": "2026-04-18",
            },
            {
                "co": "CO-017",
                "description": "Add three recessed skylights to suite addition",
                "amount": 6_120.00,
                "status": "Pending Client Approval",
                "date": "2026-05-12",
            },
        ],
        "selections": [
            {"selection": "Kitchen cabinet finish", "choice": "Shaker — Alabaster White", "status": "Approved", "due": "2026-05-30"},
            {"selection": "Countertop stone", "choice": None, "status": "Awaiting Client", "due": "2026-05-26"},
            {"selection": "Flooring — main level", "choice": "White oak, matte 7.5in plank", "status": "Approved", "due": "2026-06-02"},
            {"selection": "Plumbing fixtures", "choice": None, "status": "Awaiting Client", "due": "2026-05-28"},
        ],
        "daily_logs": [
            {"date": "2026-05-18", "author": "Dana Reyes", "weather": "Clear, 71F",
             "notes": "Drywall hung in suite addition; bedroom and bath. Inspection booked for 5/22."},
            {"date": "2026-05-19", "author": "Dana Reyes", "weather": "Overcast, 64F",
             "notes": "Taping and first mud coat started. Countertop selection still outstanding — flagged to client."},
            {"date": "2026-05-20", "author": "Tom Beale", "weather": "Light rain, 58F",
             "notes": "Second mud coat. HVAC crew confirmed for 6/1. Skylight CO-017 still pending approval."},
        ],
        "todos": [
            {"id": "TD-301", "task": "Confirm countertop fabrication lead time", "assignee": "Dana Reyes",
             "due": "2026-05-26", "status": "Open"},
            {"id": "TD-302", "task": "Schedule drywall inspection", "assignee": "Tom Beale",
             "due": "2026-05-22", "status": "Open"},
        ],
    },
    "BT-2052": {
        "id": "BT-2052",
        "name": "Mitchell — Second-Storey Addition",
        "status": "In Progress",
        "address": "47 Foxglove Court, Bend, OR 97702",
        "project_manager": "Dana Reyes",
        "contract_value": 321_750.00,
        "start_date": "2026-03-23",
        "estimated_completion": "2026-11-13",
        "percent_complete": 22,
        "contacts": [
            {"role": "Homeowner", "name": "Erin Mitchell", "email": "erin.mitchell@example.com", "phone": "541-555-0212"},
            {"role": "Structural Engineer", "name": "Talbot Structural", "email": "info@example.com", "phone": "541-555-0233"},
        ],
        "schedule": [
            {"item": "Permits & engineering", "start": "2026-03-23", "end": "2026-04-17", "status": "Complete"},
            {"item": "Temporary roof & shoring", "start": "2026-04-20", "end": "2026-05-01", "status": "Complete"},
            {"item": "Second-floor framing", "start": "2026-05-04", "end": "2026-06-19", "status": "In Progress"},
            {"item": "Roof structure", "start": "2026-06-22", "end": "2026-07-17", "status": "Not Started"},
            {"item": "Rough-in (MEP)", "start": "2026-07-20", "end": "2026-08-28", "status": "Not Started"},
            {"item": "Drywall & finishes", "start": "2026-08-31", "end": "2026-10-23", "status": "Not Started"},
            {"item": "Punch list & handover", "start": "2026-10-26", "end": "2026-11-13", "status": "Not Started"},
        ],
        "budget": {
            "estimated_cost": 264_300.00,
            "committed_cost": 71_900.00,
            "actual_cost": 58_410.00,
            "projected_margin_pct": 17.9,
            "lines": [
                {"category": "Permits & engineering", "estimated": 14_200.00, "actual": 13_980.00},
                {"category": "Shoring & temp roof", "estimated": 11_600.00, "actual": 12_240.00},
                {"category": "Framing & lumber", "estimated": 78_400.00, "actual": 32_190.00},
                {"category": "Roofing", "estimated": 26_800.00, "actual": 0.00},
                {"category": "Plumbing", "estimated": 22_100.00, "actual": 0.00},
                {"category": "Electrical", "estimated": 24_500.00, "actual": 0.00},
                {"category": "Drywall & finishes", "estimated": 86_700.00, "actual": 0.00},
            ],
            "provisional_allowances": [
                {"item": "Window package", "allowance": 18_400.00, "status": "Selected"},
                {"item": "Stair railing system", "allowance": 7_900.00, "status": "Open"},
            ],
        },
        "purchase_orders": [
            {"po": "PO-5588", "vendor": "Talbot Structural", "amount": 13_980.00, "status": "Billed", "date": "2026-04-02"},
            {"po": "PO-5599", "vendor": "Cascade Lumber Co.", "amount": 44_300.00, "status": "Partially Billed", "date": "2026-05-04"},
        ],
        "change_orders": [
            {"co": "CO-006", "description": "Relocate stairwell 18in west to widen landing",
             "amount": 5_780.00, "status": "Approved", "date": "2026-04-29"},
        ],
        "selections": [
            {"selection": "Window package", "choice": "Triple-pane, black exterior", "status": "Approved", "due": "2026-05-15"},
            {"selection": "Exterior siding match", "choice": None, "status": "Awaiting Client", "due": "2026-06-10"},
        ],
        "daily_logs": [
            {"date": "2026-05-19", "author": "Dana Reyes", "weather": "Clear, 66F",
             "notes": "Floor system for second storey set. Lumber delivery PO-5599 partially received."},
            {"date": "2026-05-20", "author": "Dana Reyes", "weather": "Clear, 69F",
             "notes": "Exterior wall framing underway, north and east walls up. Crane booked 5/27 for roof trusses prep."},
        ],
        "todos": [
            {"id": "TD-310", "task": "Confirm crane availability for 5/27", "assignee": "Dana Reyes",
             "due": "2026-05-23", "status": "Open"},
        ],
    },
    "BT-2068": {
        "id": "BT-2068",
        "name": "Delgado — Garage Conversion + ADU",
        "status": "In Progress",
        "address": "905 Sagebrush Ave, Redmond, OR 97756",
        "project_manager": "Curtis Nwosu",
        "contract_value": 212_900.00,
        "start_date": "2026-04-13",
        "estimated_completion": "2026-09-25",
        "percent_complete": 31,
        "contacts": [
            {"role": "Homeowner", "name": "Sofia Delgado", "email": "sofia.delgado@example.com", "phone": "541-555-0301"},
        ],
        "schedule": [
            {"item": "Demolition & site prep", "start": "2026-04-13", "end": "2026-04-24", "status": "Complete"},
            {"item": "Foundation modifications", "start": "2026-04-27", "end": "2026-05-15", "status": "Complete"},
            {"item": "Framing & openings", "start": "2026-05-18", "end": "2026-06-12", "status": "In Progress"},
            {"item": "Rough-in (MEP)", "start": "2026-06-15", "end": "2026-07-17", "status": "Not Started"},
            {"item": "Drywall & interior finishes", "start": "2026-07-20", "end": "2026-09-04", "status": "Not Started"},
            {"item": "Final & occupancy", "start": "2026-09-07", "end": "2026-09-25", "status": "Not Started"},
        ],
        "budget": {
            "estimated_cost": 173_600.00,
            "committed_cost": 64_200.00,
            "actual_cost": 51_330.00,
            "projected_margin_pct": 18.5,
            "lines": [
                {"category": "Demolition & site prep", "estimated": 9_900.00, "actual": 9_710.00},
                {"category": "Concrete & foundation", "estimated": 24_800.00, "actual": 26_440.00},
                {"category": "Framing & lumber", "estimated": 28_700.00, "actual": 15_180.00},
                {"category": "Plumbing", "estimated": 21_300.00, "actual": 0.00},
                {"category": "Electrical", "estimated": 19_600.00, "actual": 0.00},
                {"category": "Interior finishes", "estimated": 39_500.00, "actual": 0.00},
            ],
            "provisional_allowances": [
                {"item": "Kitchenette appliances", "allowance": 5_400.00, "status": "Open"},
            ],
        },
        "purchase_orders": [
            {"po": "PO-5610", "vendor": "Redmond Ready-Mix", "amount": 26_440.00, "status": "Billed", "date": "2026-05-02"},
            {"po": "PO-5631", "vendor": "Cascade Lumber Co.", "amount": 22_900.00, "status": "Issued", "date": "2026-05-16"},
        ],
        "change_orders": [
            {"co": "CO-003", "description": "Upsize ADU electrical panel to 125A for future EV charger",
             "amount": 2_240.00, "status": "Approved", "date": "2026-05-09"},
        ],
        "selections": [
            {"selection": "ADU flooring", "choice": "Luxury vinyl plank — warm oak", "status": "Approved", "due": "2026-06-20"},
            {"selection": "Kitchenette finish", "choice": None, "status": "Awaiting Client", "due": "2026-06-15"},
        ],
        "daily_logs": [
            {"date": "2026-05-20", "author": "Curtis Nwosu", "weather": "Windy, 62F",
             "notes": "Wall framing started on converted garage bay. Foundation inspection passed 5/15."},
        ],
        "todos": [
            {"id": "TD-320", "task": "Order kitchenette appliances once selection confirmed",
             "assignee": "Curtis Nwosu", "due": "2026-06-15", "status": "Open"},
        ],
    },
    "BT-2071": {
        "id": "BT-2071",
        "name": "Okafor — New Custom Build",
        "status": "Pre-Construction",
        "address": "Lot 12, Ironwood Estates, Sisters, OR 97759",
        "project_manager": "Curtis Nwosu",
        "contract_value": 894_200.00,
        "start_date": "2026-06-22",
        "estimated_completion": "2027-08-20",
        "percent_complete": 0,
        "contacts": [
            {"role": "Homeowner", "name": "Chidi Okafor", "email": "chidi.okafor@example.com", "phone": "541-555-0410"},
            {"role": "Homeowner", "name": "Amara Okafor", "email": "amara.okafor@example.com", "phone": "541-555-0411"},
            {"role": "Architect", "name": "Ironwood Architecture", "email": "design@example.com", "phone": "541-555-0422"},
        ],
        "schedule": [
            {"item": "Design finalization & permits", "start": "2026-04-01", "end": "2026-06-19", "status": "In Progress"},
            {"item": "Site work & excavation", "start": "2026-06-22", "end": "2026-07-24", "status": "Not Started"},
            {"item": "Foundation", "start": "2026-07-27", "end": "2026-08-28", "status": "Not Started"},
        ],
        "budget": {
            "estimated_cost": 731_000.00,
            "committed_cost": 18_500.00,
            "actual_cost": 18_500.00,
            "projected_margin_pct": 18.2,
            "lines": [
                {"category": "Design & permitting", "estimated": 38_000.00, "actual": 18_500.00},
                {"category": "Site work & excavation", "estimated": 64_000.00, "actual": 0.00},
                {"category": "Foundation", "estimated": 92_000.00, "actual": 0.00},
            ],
            "provisional_allowances": [
                {"item": "Interior finish package", "allowance": 145_000.00, "status": "Open"},
                {"item": "Landscape & hardscape", "allowance": 62_000.00, "status": "Open"},
            ],
        },
        "purchase_orders": [
            {"po": "PO-5577", "vendor": "Ironwood Architecture", "amount": 18_500.00, "status": "Billed", "date": "2026-04-20"},
        ],
        "change_orders": [],
        "selections": [
            {"selection": "Exterior cladding system", "choice": None, "status": "Awaiting Client", "due": "2026-06-12"},
        ],
        "daily_logs": [],
        "todos": [
            {"id": "TD-330", "task": "Submit final permit package to county", "assignee": "Curtis Nwosu",
             "due": "2026-06-05", "status": "Open"},
        ],
    },
    "BT-1998": {
        "id": "BT-1998",
        "name": "Whitfield — Bathroom Renovation",
        "status": "Completed",
        "address": "338 Juniper Ridge Dr, Bend, OR 97701",
        "project_manager": "Dana Reyes",
        "contract_value": 47_900.00,
        "start_date": "2026-01-12",
        "estimated_completion": "2026-03-06",
        "percent_complete": 100,
        "contacts": [
            {"role": "Homeowner", "name": "Greg Whitfield", "email": "g.whitfield@example.com", "phone": "541-555-0501"},
        ],
        "schedule": [
            {"item": "Demolition", "start": "2026-01-12", "end": "2026-01-16", "status": "Complete"},
            {"item": "Rough-in & tile", "start": "2026-01-19", "end": "2026-02-20", "status": "Complete"},
            {"item": "Fixtures & finishes", "start": "2026-02-23", "end": "2026-03-06", "status": "Complete"},
        ],
        "budget": {
            "estimated_cost": 38_400.00,
            "committed_cost": 39_120.00,
            "actual_cost": 39_120.00,
            "projected_margin_pct": 18.3,
            "lines": [
                {"category": "Demolition", "estimated": 2_600.00, "actual": 2_540.00},
                {"category": "Plumbing & tile", "estimated": 21_800.00, "actual": 22_310.00},
                {"category": "Fixtures & finishes", "estimated": 14_000.00, "actual": 14_270.00},
            ],
            "provisional_allowances": [],
        },
        "purchase_orders": [
            {"po": "PO-5401", "vendor": "Highline Plumbing Supply", "amount": 22_310.00, "status": "Billed", "date": "2026-01-22"},
        ],
        "change_orders": [],
        "selections": [
            {"selection": "Tile package", "choice": "Porcelain — Carrara look", "status": "Approved", "due": "2026-01-15"},
        ],
        "daily_logs": [],
        "todos": [],
    },
}

# Monotonic counter for ids minted by write tools at runtime.
_todo_counter = 400


def reset() -> None:
    """Restore the dataset to its original state (used by tests)."""
    global _JOBS, _todo_counter
    _JOBS = copy.deepcopy(_ORIGINAL)
    _todo_counter = 400


def all_jobs() -> list[dict[str, Any]]:
    """Return deep copies of every job so callers cannot mutate the store."""
    return [copy.deepcopy(job) for job in _JOBS.values()]


def get_job(job_id: str) -> dict[str, Any] | None:
    job = _JOBS.get(job_id)
    return copy.deepcopy(job) if job else None


def add_todo(job_id: str, task: str, assignee: str | None, due: str | None) -> dict[str, Any] | None:
    """Append a to-do to a job and return it. Returns None if the job is unknown."""
    global _todo_counter
    job = _JOBS.get(job_id)
    if job is None:
        return None
    _todo_counter += 1
    todo = {
        "id": f"TD-{_todo_counter}",
        "task": task,
        "assignee": assignee or "Unassigned",
        "due": due,
        "status": "Open",
    }
    job["todos"].append(todo)
    return copy.deepcopy(todo)


# Snapshot taken at import time so reset() can restore it.
_ORIGINAL = copy.deepcopy(_JOBS)
