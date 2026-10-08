"""Learn2Earn Campus Resource Management System (Python standard library only).

Run the menu: python3 src/A1_source_code.py
Run the demonstration: python3 src/A1_source_code.py --demo
"""

import argparse
import copy
import json
from pathlib import Path

SOURCE_DIR = Path(__file__).resolve().parent
DATA_DIR = SOURCE_DIR.parent / "data" if SOURCE_DIR.name == "src" else SOURCE_DIR
DATA_FILE = DATA_DIR / "learn2earn_data.json"
LOW_STOCK_LIMIT = 3


def default_state():
    """Return independent starting inventory, fellows, and an empty ledger."""
    return {
        "resources": [
            {"id": "R001", "name": "Laptop", "category": "Electronics", "total": 10, "available": 10},
            {"id": "R002", "name": "Keyboard", "category": "Accessories", "total": 5, "available": 5},
            {"id": "R003", "name": "Headset", "category": "Accessories", "total": 3, "available": 3},
        ],
        "fellows": {"F001": "Ada", "F002": "John", "F003": "Grace"},
        # Append-only history: type, fellow_id, resource_id, quantity.
        "borrow_records": [],
    }


def parse_positive_int(value):
    """Accept positive integers or ASCII integer text; reject other values."""
    if type(value) is int:
        return value if value > 0 else None
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or not text.isascii() or not text.isdecimal():
        return None
    try:
        number = int(text)
    except ValueError:
        return None
    return number if number > 0 else None


def find_resource(state, resource_id):
    resource_id = resource_id.strip().upper()
    return next((r for r in state["resources"] if r["id"] == resource_id), None)


def on_loan(state, fellow_id, resource_id):
    """Current holdings = successful borrowings minus successful returns."""
    return sum(
        record["quantity"] if record["type"] == "BORROW" else -record["quantity"]
        for record in state["borrow_records"]
        if record["fellow_id"] == fellow_id and record["resource_id"] == resource_id
    )


def loaned_by_resource(state):
    totals = {r["id"]: 0 for r in state["resources"]}
    for record in state["borrow_records"]:
        delta = record["quantity"] if record["type"] == "BORROW" else -record["quantity"]
        totals[record["resource_id"]] += delta
    return totals


def add_resource(state, resource_id, name, category, total):
    resource_id, name, category = resource_id.strip().upper(), name.strip(), category.strip()
    if not resource_id or not name or not category:
        return False, "ID, name and category cannot be empty."
    if find_resource(state, resource_id):
        return False, f"Rejected: resource ID {resource_id} already exists."
    units = parse_positive_int(total)
    if units is None:
        return False, "Total units must be a positive integer."
    state["resources"].append({
        "id": resource_id, "name": name, "category": category,
        "total": units, "available": units,
    })
    return True, f"Added {name} ({resource_id}) with {units} units."


def borrow(state, fellow_id, resource_id, quantity):
    fellow_id, resource_id = fellow_id.strip().upper(), resource_id.strip().upper()
    if fellow_id not in state["fellows"]:
        return False, f"Rejected: unknown fellow ID {fellow_id}."
    resource = find_resource(state, resource_id)
    if resource is None:
        return False, f"Rejected: unknown resource ID {resource_id}."
    amount = parse_positive_int(quantity)
    if amount is None:
        return False, "Rejected: quantity must be a positive integer."
    if amount > resource["available"]:
        return False, (
            f"Rejected: only {resource['available']} {resource['name']} unit(s) "
            f"available, {amount} requested."
        )
    # Validate everything before changing inventory or the ledger.
    resource["available"] -= amount
    state["borrow_records"].append({
        "type": "BORROW", "fellow_id": fellow_id,
        "resource_id": resource_id, "quantity": amount,
    })
    return True, (
        f"{state['fellows'][fellow_id]} ({fellow_id}) borrowed {amount} "
        f"{resource['name']}(s). Available now: {resource['available']}."
    )


def return_resource(state, fellow_id, resource_id, quantity):
    fellow_id, resource_id = fellow_id.strip().upper(), resource_id.strip().upper()
    if fellow_id not in state["fellows"]:
        return False, f"Rejected: unknown fellow ID {fellow_id}."
    resource = find_resource(state, resource_id)
    if resource is None:
        return False, f"Rejected: unknown resource ID {resource_id}."
    amount = parse_positive_int(quantity)
    if amount is None:
        return False, "Rejected: quantity must be a positive integer."
    held = on_loan(state, fellow_id, resource_id)
    if amount > held:
        return False, (
            f"Rejected: {state['fellows'][fellow_id]} only has {held} "
            f"{resource['name']}(s) on loan, cannot return {amount}."
        )
    resource["available"] += amount
    state["borrow_records"].append({
        "type": "RETURN", "fellow_id": fellow_id,
        "resource_id": resource_id, "quantity": amount,
    })
    return True, (
        f"{state['fellows'][fellow_id]} ({fellow_id}) returned {amount} "
        f"{resource['name']}(s). Available now: {resource['available']}."
    )


def search_by_name(state, term):
    term = term.strip().casefold()
    return [r for r in state["resources"] if term and term in r["name"].casefold()]


def filter_by_category(state, category):
    category = category.strip().casefold()
    return [r for r in state["resources"] if r["category"].casefold() == category]


def build_report(state):
    """Calculate reports from current loans, keeping calculation separate from display."""
    resources = state["resources"]
    loaned = loaned_by_resource(state)
    top = max(loaned.values(), default=0)
    return {
        "total_units": sum(r["total"] for r in resources),
        "available_units": sum(r["available"] for r in resources),
        "borrowed_units": sum(loaned.values()),
        "low_stock": [r for r in resources if r["available"] < LOW_STOCK_LIMIT],
        "top_borrowed": top,
        "leaders": [r for r in resources if top > 0 and loaned[r["id"]] == top],
    }


def print_resources(resources):
    if not resources:
        print("No matching resources.")
        return
    print(f"{'ID':<7} {'Name':<15} {'Category':<15} {'Total':>5} {'Available':>9}")
    for r in resources:
        print(f"{r['id']:<7} {r['name']:<15} {r['category']:<15} {r['total']:>5} {r['available']:>9}")


def print_report(state):
    report = build_report(state)
    print("=== REPORT ===")
    print(f"Total units: {report['total_units']}")
    print(f"Available units: {report['available_units']}")
    print(f"Borrowed units: {report['borrowed_units']}")
    print(f"Low stock (fewer than {LOW_STOCK_LIMIT} available):")
    if not report["low_stock"]:
        print("  None")
    for resource in report["low_stock"]:
        print(f"  {resource['name']} ({resource['id']}): {resource['available']} available")
    if report["leaders"]:
        names = ", ".join(f"{r['name']} ({r['id']})" for r in report["leaders"])
        label = "Most borrowed (tie)" if len(report["leaders"]) > 1 else "Most borrowed"
        print(f"{label}: {names} ({report['top_borrowed']} unit(s) each)")
    else:
        print("Most borrowed: None")


def validate_state(state):
    """Reject malformed data and histories inconsistent with inventory."""
    try:
        resources = state["resources"]
        fellows = state["fellows"]
        records = state["borrow_records"]
        if not isinstance(resources, list) or not isinstance(records, list):
            raise ValueError
        if not isinstance(fellows, dict):
            raise ValueError
        for fellow_id, name in fellows.items():
            if not isinstance(fellow_id, str) or not fellow_id:
                raise ValueError
            if fellow_id != fellow_id.strip().upper():
                raise ValueError
            if not isinstance(name, str) or not name.strip():
                raise ValueError
        available = {}
        for resource in resources:
            for field in ("id", "name", "category"):
                if not isinstance(resource[field], str) or not resource[field].strip():
                    raise ValueError
            resource_id = resource["id"]
            if resource_id != resource_id.strip().upper() or resource_id in available:
                raise ValueError
            if type(resource["total"]) is not int or resource["total"] <= 0:
                raise ValueError
            if type(resource["available"]) is not int:
                raise ValueError
            if not 0 <= resource["available"] <= resource["total"]:
                raise ValueError
            available[resource_id] = resource["total"]
        holdings = {}
        for record in records:
            fellow_id, resource_id = record["fellow_id"], record["resource_id"]
            amount = record["quantity"]
            if fellow_id not in fellows or resource_id not in available:
                raise ValueError
            if type(amount) is not int or amount <= 0:
                raise ValueError
            pair = (fellow_id, resource_id)
            held = holdings.get(pair, 0)
            if record["type"] == "BORROW":
                if amount > available[resource_id]:
                    raise ValueError
                available[resource_id] -= amount
                holdings[pair] = held + amount
            elif record["type"] == "RETURN":
                if amount > held:
                    raise ValueError
                available[resource_id] += amount
                holdings[pair] = held - amount
            else:
                raise ValueError
        if any(available[r["id"]] != r["available"] for r in resources):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("Invalid saved data: inventory and loan history must be consistent.") from None


def save_state(state, path=DATA_FILE):
    """Write to a temporary file, then replace the saved file."""
    validate_state(state)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def load_state(path=DATA_FILE):
    """Use defaults if missing; reject corrupt files without overwriting them."""
    path = Path(path)
    if not path.exists():
        return default_state()
    state = json.loads(path.read_text(encoding="utf-8"))
    validate_state(state)
    return state



def run_demo():
    """Run the assessment steps on a fresh state from the required starting data."""
    state = default_state()
    print("=== REQUIRED DEMONSTRATION ===")

    def step(number, label, action, expected_ok, resource_id, expected_available):
        print(f"\n{number}. {label}")
        before = copy.deepcopy(state)
        ok, message = action()
        print(("OK: " if ok else "ERROR: ") + message)
        assert ok == expected_ok
        available = find_resource(state, resource_id)["available"]
        assert available == expected_available
        print(f"Available {resource_id}: {available}")
        if not ok:
            assert state == before
            print("Verified: inventory and loan records unchanged.")

    step(1, "F001 borrows 2 laptops",
         lambda: borrow(state, "F001", "R001", 2), True, "R001", 8)
    step(2, "F002 borrows 3 keyboards",
         lambda: borrow(state, "F002", "R002", 3), True, "R002", 2)
    step(3, "F001 returns 1 laptop",
         lambda: return_resource(state, "F001", "R001", 1), True, "R001", 9)
    step(4, "F003 requests 4 headsets",
         lambda: borrow(state, "F003", "R003", 4), False, "R003", 3)
    step(5, "F002 tries to return 4 keyboards",
         lambda: return_resource(state, "F002", "R002", 4), False, "R002", 2)

    print("\n6. Search for LAPtop")
    matches = search_by_name(state, "LAPtop")
    assert [r["id"] for r in matches] == ["R001"]
    print_resources(matches)

    print("\n7. Generate the report")
    print_report(state)
    report = build_report(state)
    assert (report["total_units"], report["available_units"], report["borrowed_units"]) == (18, 14, 4)
    assert [r["id"] for r in report["low_stock"]] == ["R002"]
    assert [r["id"] for r in report["leaders"]] == ["R002"]
    assert report["top_borrowed"] == 3

    print("\nAdditional invalid-input test: F001 requests 'abc' laptops")
    before = copy.deepcopy(state)
    ok, message = borrow(state, "F001", "R001", "abc")
    assert not ok and state == before
    print(f"ERROR: {message}")
    print("Verified: inventory and loan records unchanged.")
    print("\nFinal inventory:")
    print_resources(state["resources"])
    return state


MENU = """
===== Learn2Earn Resource Manager =====
1. List resources
2. Add resource
3. Borrow
4. Return
5. Search by name
6. Filter by category
7. Report
8. Exit
"""


def menu(state, data_file=None):
    while True:
        print(MENU)
        try:
            choice = input("Choose an option (1-8): ").strip()
            ok = False
            if choice == "1":
                print_resources(state["resources"])
            elif choice == "2":
                ok, message = add_resource(state, input("Resource ID: "), input("Name: "),
                                           input("Category: "), input("Total units: "))
                print(message)
            elif choice in ("3", "4"):
                action = borrow if choice == "3" else return_resource
                ok, message = action(state, input("Fellow ID: "), input("Resource ID: "),
                                     input("Quantity: "))
                print(message)
            elif choice == "5":
                print_resources(search_by_name(state, input("Name contains: ")))
            elif choice == "6":
                print_resources(filter_by_category(state, input("Category: ")))
            elif choice == "7":
                print_report(state)
            elif choice == "8":
                if data_file:
                    save_state(state, data_file)
                    print(f"Saved data to {Path(data_file).name}.")
                print("Goodbye!")
                break
            else:
                print("Invalid option. Choose 1 to 8.")
            if ok and data_file:
                save_state(state, data_file)
                print(f"Saved data to {Path(data_file).name}.")
        except (EOFError, KeyboardInterrupt):
            print("\nInput closed. Exiting.")
            break
        except (OSError, ValueError) as error:
            print(f"ERROR: could not save data: {error}")
            print("Changes remain in memory. Choose 8 to retry saving before exit.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="run the fresh assessment demonstration")
    parser.add_argument("--data", metavar="FILE", default=DATA_FILE,
                        help="JSON file for saving and reloading menu sessions")
    args = parser.parse_args()
    print("Campus Resource Management System")
    if args.demo:
        run_demo()
    else:
        try:
            path = Path(args.data)
            existed = path.exists()
            state = load_state(path)
        except (OSError, ValueError) as error:
            print(f"ERROR: could not load data: {error}")
            return 1
        print("Loaded saved inventory and loans." if existed else "Starting with assessment inventory.")
        print(f"Data file: {path.name}")
        menu(state, path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
