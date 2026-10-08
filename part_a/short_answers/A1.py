"""Run: python3 A1.py [--demo] [--data FILE]. Standard library only."""
import argparse
import copy
import json
from pathlib import Path


def default_state():
    return {
        "resources": [
            {"id": "R001", "name": "Laptop", "category": "Electronics", "total": 10, "available": 10},
            {"id": "R002", "name": "Keyboard", "category": "Accessories", "total": 5, "available": 5},
            {"id": "R003", "name": "Headset", "category": "Accessories", "total": 3, "available": 3}],
        "fellows": {"F001": "Ada", "F002": "John", "F003": "Grace"},
        "borrow_records": []}


def positive_int(value):
    text = str(value).strip()
    if type(value) not in (str, int) or not text.isascii() or not text.isdecimal():
        raise ValueError("Quantity must be a positive integer.")
    number = int(text)
    if number < 1:
        raise ValueError("Quantity must be a positive integer.")
    return number


def find_resource(state, resource_id):
    for resource in state["resources"]:
        if resource["id"] == resource_id.strip().upper():
            return resource
    raise ValueError("Unknown resource ID.")


def on_loan(state, fellow_id, resource_id):
    return sum((r["quantity"] if r["type"] == "BORROW" else -r["quantity"])
               for r in state["borrow_records"]
               if r["fellow_id"] == fellow_id and r["resource_id"] == resource_id)


def add_resource(state, resource_id, name, category, total):
    resource_id, name, category = resource_id.strip().upper(), name.strip(), category.strip()
    if not all((resource_id, name, category)):
        raise ValueError("ID, name and category cannot be empty.")
    if any(r["id"] == resource_id for r in state["resources"]):
        raise ValueError("Duplicate resource ID.")
    total = positive_int(total)
    state["resources"].append(dict(id=resource_id, name=name, category=category,
                                   total=total, available=total))
    return "Resource added."


def record_loan(state, kind, fellow_id, resource_id, quantity):
    fellow_id, resource_id = fellow_id.strip().upper(), resource_id.strip().upper()
    if fellow_id not in state["fellows"]:
        raise ValueError("Unknown fellow ID.")
    resource = find_resource(state, resource_id)
    quantity = positive_int(quantity)
    if kind == "BORROW" and quantity > resource["available"]:
        raise ValueError("Insufficient stock.")
    if kind == "RETURN" and quantity > on_loan(state, fellow_id, resource_id):
        raise ValueError("Return exceeds fellow's current loan.")
    state["borrow_records"].append(dict(type=kind, fellow_id=fellow_id,
                                       resource_id=resource_id, quantity=quantity))
    resource["available"] += -quantity if kind == "BORROW" else quantity
    action = "borrowed" if kind == "BORROW" else "returned"
    return f"{fellow_id} {action} {quantity} {resource['name']}; available={resource['available']}"


def borrow(state, fellow_id, resource_id, quantity):
    return record_loan(state, "BORROW", fellow_id, resource_id, quantity)


def return_resource(state, fellow_id, resource_id, quantity):
    return record_loan(state, "RETURN", fellow_id, resource_id, quantity)


def search_by_name(state, term):
    return [r for r in state["resources"] if term.strip().casefold() in r["name"].casefold()]


def filter_by_category(state, category):
    return [r for r in state["resources"] if r["category"].casefold() == category.strip().casefold()]


def print_resources(resources):
    print("ID Name Category Total Available")
    for r in resources:
        print(r["id"], r["name"], r["category"], r["total"], r["available"])
    if not resources:
        print("No matches.")


def print_report(state):
    resources = state["resources"]
    total = sum(r["total"] for r in resources)
    available = sum(r["available"] for r in resources)
    most = max((r["total"] - r["available"] for r in resources), default=0)
    low = [f"{r['name']} ({r['available']})" for r in resources if r["available"] < 3]
    leaders = [r["name"] for r in resources if most > 0 and r["total"] - r["available"] == most]
    print(f"Total: {total}; Available: {available}; Borrowed: {total - available}")
    print("Low stock:", ", ".join(low) or "None")
    print("Most borrowed:", ", ".join(leaders) or "None", f"({most} units each)")


def save_state(state, path):
    path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def load_state(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default_state()


def run_demo():
    state = default_state()
    steps = [(borrow, "F001", "R001", "2"), (borrow, "F002", "R002", "3"),
             (return_resource, "F001", "R001", "1"), (borrow, "F003", "R003", "4"),
             (return_resource, "F002", "R002", "4")]
    for number, (action, fellow, resource, quantity) in enumerate(steps, 1):
        before = copy.deepcopy(state)
        try:
            message = action(state, fellow, resource, quantity)
            assert number < 4
            print(f"{number}. {message}")
        except ValueError as error:
            assert number >= 4 and state == before
            print(f"{number}. {fellow}, {resource}, quantity {quantity}: {error} State unchanged.")
    print("6. Search LAPtop:")
    print_resources(search_by_name(state, "LAPtop"))
    print("7. Report:")
    print_report(state)
    assert [r["available"] for r in state["resources"]] == [9, 2, 3]
    before = copy.deepcopy(state)
    try:
        borrow(state, "F001", "R001", "abc")
        raise AssertionError("Invalid quantity was accepted.")
    except ValueError as error:
        assert state == before
        print(f"Extra test, quantity abc: {error} State unchanged.")


def menu(state, path):
    while True:
        print("1.List 2.Add 3.Borrow 4.Return 5.Search 6.Category 7.Report 8.Exit")
        try:
            choice = input("Option: ").strip()
            if choice == "8":
                save_state(state, path)
                print("Saved. Goodbye!")
                return
            if choice == "1":
                print_resources(state["resources"])
            elif choice == "2":
                print(add_resource(state, input("Resource ID: "), input("Name: "),
                                   input("Category: "), input("Total: ")))
                save_state(state, path)
            elif choice in ("3", "4"):
                action = borrow if choice == "3" else return_resource
                print(action(state, input("Fellow ID: "), input("Resource ID: "), input("Quantity: ")))
                save_state(state, path)
            elif choice == "5":
                print_resources(search_by_name(state, input("Name: ")))
            elif choice == "6":
                print_resources(filter_by_category(state, input("Category: ")))
            elif choice == "7":
                print_report(state)
            else:
                print("Choose 1 to 8.")
        except (ValueError, OSError) as error:
            print("Error:", error)
        except (EOFError, KeyboardInterrupt):
            print("Input closed. Exiting.")
            return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--data", default=str(Path(__file__).with_name("learn2earn_data.json")))
    args = parser.parse_args()
    if args.demo:
        run_demo()
        return 0
    path = Path(args.data)
    try:
        state = load_state(path)
        print("Loaded saved inventory and loans." if path.exists() else "Starting inventory.")
        menu(state, path)
    except (ValueError, OSError) as error:
        print("Could not load data:", error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
