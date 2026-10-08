"""Run the code examples for B1-B4 without changing the project inventory."""
import copy


print("B1")
items = [2, 4, 6]
result = []
for item in items:
    if item % 4 == 0:
        continue
    result.append(item * 2)
print(result)
assert result == [4, 12]


def borrow(resource, quantity):
    if type(quantity) is not int or quantity <= 0:
        return "Quantity must be a positive integer"
    if quantity > resource["available"]:
        return "Not enough stock"
    resource["available"] -= quantity
    return "Success"


print("\nB2")
resource = {"available": 3}
print("Request 4:", borrow(resource, 4))
print("Stock after rejection:", resource["available"])
assert resource["available"] == 3
print("Request 2:", borrow(resource, 2))
print("Stock after success:", resource["available"])
assert resource["available"] == 1
for quantity in (0, -1, 1.5, True, "2"):
    before = resource.copy()
    assert borrow(resource, quantity) == "Quantity must be a positive integer"
    assert resource == before
print("Invalid quantities rejected without changing stock.")


def totals_per_fellow(transactions):
    totals = {}
    for transaction in transactions:
        fellow = transaction["fellow"]
        totals[fellow] = totals.get(fellow, 0) + transaction["quantity"]
    return totals


print("\nB3")
transactions = [
    {"fellow": "Ada", "quantity": 2},
    {"fellow": "John", "quantity": 4},
    {"fellow": "Ada", "quantity": 3},
    {"fellow": "Grace", "quantity": 1},
    {"fellow": "John", "quantity": 2},
]
totals = totals_per_fellow(transactions)
print(totals)
assert totals == {"Ada": 5, "John": 6, "Grace": 1}
assert totals_per_fellow([]) == {}
assert totals_per_fellow([{"fellow": "Sam", "quantity": 7}]) == {"Sam": 7}


print("\nB4")
starting_resources = [
    {"name": "Laptop", "available": 0},
    {"name": "Mouse", "available": 0},
    {"name": "Keyboard", "available": 3},
]
resources = copy.deepcopy(starting_resources)
for resource in resources:
    if resource["available"] == 0:
        resources.remove(resource)
print("Original code:", resources)
assert any(resource["available"] == 0 for resource in resources)

resources = copy.deepcopy(starting_resources)
same_list = resources
resources[:] = [resource for resource in resources if resource["available"] != 0]
print("Corrected code:", resources)
assert resources == [{"name": "Keyboard", "available": 3}]
assert resources is same_list
print("\nAll checks passed.")
