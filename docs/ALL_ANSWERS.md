# Assessment submission guide

Copy the contents of each block into the matching A1, A2 or A3 form field.

## A1. Source code

```python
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
```

## A2. Actual demonstration output and test evidence

```text
Command: python3 src/A1_source_code.py --demo

Campus Resource Management System
=== REQUIRED DEMONSTRATION ===

1. F001 borrows 2 laptops
OK: Ada (F001) borrowed 2 Laptop(s). Available now: 8.
Available R001: 8

2. F002 borrows 3 keyboards
OK: John (F002) borrowed 3 Keyboard(s). Available now: 2.
Available R002: 2

3. F001 returns 1 laptop
OK: Ada (F001) returned 1 Laptop(s). Available now: 9.
Available R001: 9

4. F003 requests 4 headsets
ERROR: Rejected: only 3 Headset unit(s) available, 4 requested.
Available R003: 3
Verified: inventory and loan records unchanged.

5. F002 tries to return 4 keyboards
ERROR: Rejected: John only has 3 Keyboard(s) on loan, cannot return 4.
Available R002: 2
Verified: inventory and loan records unchanged.

6. Search for LAPtop
ID      Name            Category        Total Available
R001    Laptop          Electronics        10         9

7. Generate the report
=== REPORT ===
Total units: 18
Available units: 14
Borrowed units: 4
Low stock (fewer than 3 available):
  Keyboard (R002): 2 available
Most borrowed: Keyboard (R002) (3 unit(s) each)

Additional invalid-input test: F001 requests 'abc' laptops
ERROR: Rejected: quantity must be a positive integer.
Verified: inventory and loan records unchanged.

Final inventory:
ID      Name            Category        Total Available
R001    Laptop          Electronics        10         9
R002    Keyboard        Accessories         5         2
R003    Headset         Accessories         3         3

Command: python3 -m unittest discover -s tests -v

test_add_and_list_resource (test_campus_resource_management.CampusResourceTests.test_add_and_list_resource) ... ok
test_borrow_all_available_stock (test_campus_resource_management.CampusResourceTests.test_borrow_all_available_stock) ... ok
test_case_insensitive_search_and_category (test_campus_resource_management.CampusResourceTests.test_case_insensitive_search_and_category) ... ok
test_demonstration_is_independent_of_other_sessions (test_campus_resource_management.CampusResourceTests.test_demonstration_is_independent_of_other_sessions) ... ok
test_duplicate_ids_rejected (test_campus_resource_management.CampusResourceTests.test_duplicate_ids_rejected) ... ok
test_excessive_and_other_fellow_returns_rejected (test_campus_resource_management.CampusResourceTests.test_excessive_and_other_fellow_returns_rejected) ... ok
test_failed_save_can_be_retried_on_exit (test_campus_resource_management.CampusResourceTests.test_failed_save_can_be_retried_on_exit) ... ok
test_insufficient_stock_rejected (test_campus_resource_management.CampusResourceTests.test_insufficient_stock_rejected) ... ok
test_invalid_new_resource_rejected (test_campus_resource_management.CampusResourceTests.test_invalid_new_resource_rejected) ... ok
test_invalid_saved_data_is_rejected_and_preserved (test_campus_resource_management.CampusResourceTests.test_invalid_saved_data_is_rejected_and_preserved) ... ok
test_json_round_trip_and_missing_file (test_campus_resource_management.CampusResourceTests.test_json_round_trip_and_missing_file) ... ok
test_menu_autosaves_before_interrupted_exit (test_campus_resource_management.CampusResourceTests.test_menu_autosaves_before_interrupted_exit) ... ok
test_menu_handles_interrupts_at_main_and_quantity_prompts (test_campus_resource_management.CampusResourceTests.test_menu_handles_interrupts_at_main_and_quantity_prompts) ... ok
test_menu_handles_invalid_input_and_loops_until_exit (test_campus_resource_management.CampusResourceTests.test_menu_handles_invalid_input_and_loops_until_exit) ... ok
test_partial_and_full_returns_preserve_history (test_campus_resource_management.CampusResourceTests.test_partial_and_full_returns_preserve_history) ... ok
test_positive_integer_validation (test_campus_resource_management.CampusResourceTests.test_positive_integer_validation) ... ok
test_rejected_requests_do_not_change_saved_data (test_campus_resource_management.CampusResourceTests.test_rejected_requests_do_not_change_saved_data) ... ok
test_report_identifies_all_tied_leaders (test_campus_resource_management.CampusResourceTests.test_report_identifies_all_tied_leaders) ... ok
test_report_uses_current_loans_rather_than_historical_borrowings (test_campus_resource_management.CampusResourceTests.test_report_uses_current_loans_rather_than_historical_borrowings) ... ok
test_report_with_no_loans_or_empty_inventory (test_campus_resource_management.CampusResourceTests.test_report_with_no_loans_or_empty_inventory) ... ok
test_required_demonstration (test_campus_resource_management.CampusResourceTests.test_required_demonstration) ... ok
test_starting_states_are_independent (test_campus_resource_management.CampusResourceTests.test_starting_states_are_independent) ... ok
test_unknown_fellow_and_resource_rejected (test_campus_resource_management.CampusResourceTests.test_unknown_fellow_and_resource_rejected) ... ok

----------------------------------------------------------------------
Ran 23 tests in 0.018s

OK

JSON persistence evidence: two separate processes using a temporary file.

First session input: 3, F001, R001, 2, 8
Command: python3 /home/student/resource/src/A1_source_code.py --data persistence_check.json

Campus Resource Management System
Starting with assessment inventory.
Data file: persistence_check.json

===== Learn2Earn Resource Manager =====
1. List resources
2. Add resource
3. Borrow
4. Return
5. Search by name
6. Filter by category
7. Report
8. Exit

Choose an option (1-8): Fellow ID: Resource ID: Quantity: Ada (F001) borrowed 2 Laptop(s). Available now: 8.
Saved data to persistence_check.json.

===== Learn2Earn Resource Manager =====
1. List resources
2. Add resource
3. Borrow
4. Return
5. Search by name
6. Filter by category
7. Report
8. Exit

Choose an option (1-8): Saved data to persistence_check.json.
Goodbye!

Second session input: 1, 8
Command: python3 /home/student/resource/src/A1_source_code.py --data persistence_check.json

Campus Resource Management System
Loaded saved inventory and loans.
Data file: persistence_check.json

===== Learn2Earn Resource Manager =====
1. List resources
2. Add resource
3. Borrow
4. Return
5. Search by name
6. Filter by category
7. Report
8. Exit

Choose an option (1-8): ID      Name            Category        Total Available
R001    Laptop          Electronics        10         8
R002    Keyboard        Accessories         5         5
R003    Headset         Accessories         3         3

===== Learn2Earn Resource Manager =====
1. List resources
2. Add resource
3. Borrow
4. Return
5. Search by name
6. Filter by category
7. Report
8. Exit

Choose an option (1-8): Saved data to persistence_check.json.
Goodbye!
```

## A3. Project design explanation

```text
The application uses Python standard-library functions and stores its data in a state dictionary.

Functions:
- default_state() creates the required starting resources, fellows and empty borrowing history.
- add_resource() validates details, rejects duplicate resource IDs and adds new inventory.
- borrow() validates fellow ID, resource ID, positive integer quantity and available stock, then records the borrowing and reduces availability.
- return_resource() checks the fellow's outstanding loan, records the return and increases availability.
- on_loan() calculates a fellow's current holdings by subtracting returns from borrowings.
- search_by_name() performs case-insensitive name searches; filter_by_category() filters resources by category.
- build_report() calculates inventory totals, units currently borrowed, resources with fewer than three available units and all tied most-borrowed resources.
- menu() repeatedly displays options until exit and provides helpful validation messages.
- save_state() and load_state() save and restore resources, fellows and borrowing history using JSON.

Inventory representation: state["resources"] is a list of dictionaries. Each resource has a unique id, name, category, total and available. state["fellows"] maps fellow IDs to names: F001 to Ada, F002 to John and F003 to Grace.

Loan representation: state["borrow_records"] is a list of transaction dictionaries containing type (BORROW or RETURN), fellow_id, resource_id and quantity. Current loans are successful borrowings minus returns for each fellow and resource. A return adds a RETURN transaction and restores stock. Rejected borrowings and returns leave inventory and borrowing records unchanged.

Design limitation: the JSON file is intended for one local operator. Simultaneous processes could overwrite one another's changes because the application does not lock the file.

Optional JSON bonus: inventory and loans are saved after each successful change and on exit, then reloaded on startup. Invalid saved data is rejected without overwriting it. The demonstration uses fresh in-memory starting data and leaves the saved inventory unchanged.
```

## Terminal commands

Open the project folder:

```sh
cd part_a
```

Run the interactive menu (option 8 exits):

```sh
python3 src/A1_source_code.py
```

Run the required assessment demonstration from the supplied starting data:

```sh
python3 src/A1_source_code.py --demo
```

Run the automated tests:

```sh
python3 -m unittest discover -s tests -v
```

Display the exact A1, A2 and A3 answers:

```sh
cat src/A1_source_code.py
cat A2_demonstration_output.txt
cat A3_project_design.md
```

The normal menu reloads your saved inventory, which already contains previous changes. Use --demo for the required assessment totals. No extra packages are needed.


# Part B — B1 to B6

```text
PART B — One-hour technical assessment (30 marks)
Six questions, 5 marks each.

B1. Trace the code and explain the output

The output is:
[4, 12]

For item = 2, the condition is false, so 2 * 2 = 4 is appended.
For item = 4, item % 4 == 0 is true, so continue skips the append.
For item = 6, the condition is false, so 6 * 2 = 12 is appended.
Therefore, result contains [4, 12].

B2. Diagnose and repair a borrowing bug

The function reduces stock before checking whether enough stock exists. A rejected request still changes inventory and can leave availability negative. For example, requesting 4 when only 3 are available leaves -1.

The corrected function validates the request before changing stock:

def borrow(resource, quantity):
    if type(quantity) is not int or quantity <= 0:
        return "Quantity must be a positive integer"

    if quantity > resource["available"]:
        return "Not enough stock"

    resource["available"] -= quantity
    return "Success"

Rejected requests leave stock unchanged. Checking that quantity is a positive integer also prevents negative quantities from increasing stock.

B3. Aggregate transaction data

def totals_per_fellow(transactions):
    totals = {}

    for transaction in transactions:
        fellow = transaction["fellow"]
        quantity = transaction["quantity"]
        totals[fellow] = totals.get(fellow, 0) + quantity

    return totals

print(totals_per_fellow(transactions))

Output:
{'Ada': 5, 'John': 6, 'Grace': 1}

The function loops through all transactions and adds each quantity to the corresponding fellow's total. totals.get(fellow, 0) provides zero when a fellow first appears. No results are hardcoded.

B4. Mutating a list during iteration

No, the code does not always remove every unavailable resource. Removing an element shifts the remaining elements while the loop continues to the next index.

After Laptop is removed, Mouse shifts to index 0. The loop advances to index 1, which now contains Keyboard, so Mouse is skipped.

The original output is:
[{'name': 'Mouse', 'available': 0}, {'name': 'Keyboard', 'available': 3}]

A reliable correction is:

resources[:] = [
    resource
    for resource in resources
    if resource["available"] != 0
]
print(resources)

The corrected output is:
[{'name': 'Keyboard', 'available': 3}]

The comprehension builds a filtered list before replacing the original list's contents, so no elements are skipped.

B5. Reason about simultaneous requests

Separate stock checks and updates can cause a race condition. Both requests may read five available laptops and each approve four before either updates stock. This could issue eight laptops even though only five exist.

Use a shared lock around the stock check, stock update and loan recording. Only one request can perform these operations at a time. The first request receives four laptops and leaves one. The second then sees only one available and is rejected.

For multiple application processes, use a database transaction with appropriate locking or an atomic conditional update to prevent overselling.

B6. Defend your own implementation

Draft based on the implementation and its tests. Check that (a) reflects your experience. For (b), describe a bug you actually encountered; the example below is a tested bug scenario, not a verified account of development history.

(a) The most challenging feature was tracking each fellow's outstanding loans while keeping inventory accurate. I solved it by recording successful BORROW and RETURN transactions. The on_loan() function subtracts returns from borrowings for the selected fellow and resource. Before accepting a return, the system checks this balance to prevent fellows from returning more than they borrowed.

(b) A bug scenario I tested was counting historical borrowings without subtracting returns, which would overstate current loans. I checked this by borrowing items, returning some and verifying the reported balance. The implementation subtracts return quantities from borrow quantities, and a regression test checks that the report uses current loans.

(c) My first improvement would be replacing JSON storage with a transactional database. The current JSON file has no locking, so simultaneous processes can overwrite each other's changes. Database transactions would keep stock updates and loan records consistent when 500 fellows use the system.

```
