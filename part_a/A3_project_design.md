# A3 — Project design explanation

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
