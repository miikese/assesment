"""Standard-library regression tests for assessment behavior."""

import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src import A1_source_code as campus


class CampusResourceTests(unittest.TestCase):
    def setUp(self):
        self.state = campus.default_state()
        self.output = io.StringIO()
        self.redirect = contextlib.redirect_stdout(self.output)
        self.redirect.__enter__()
        self.addCleanup(self.redirect.__exit__, None, None, None)

    def assert_rejected_without_change(self, action):
        before = copy.deepcopy(self.state)
        ok, message = action()
        self.assertFalse(ok)
        self.assertTrue(message)
        self.assertEqual(self.state, before)

    def test_required_demonstration(self):
        state = campus.run_demo()
        self.assertEqual([r["available"] for r in state["resources"]], [9, 2, 3])
        self.assertEqual(campus.on_loan(state, "F001", "R001"), 1)
        self.assertEqual(campus.on_loan(state, "F002", "R002"), 3)
        report = campus.build_report(state)
        self.assertEqual((report["total_units"], report["available_units"], report["borrowed_units"]),
                         (18, 14, 4))
        self.assertEqual([r["id"] for r in report["low_stock"]], ["R002"])
        self.assertEqual([r["id"] for r in report["leaders"]], ["R002"])
        self.assertEqual(report["top_borrowed"], 3)

    def test_demonstration_is_independent_of_other_sessions(self):
        campus.borrow(self.state, "F003", "R003", 1)
        before = copy.deepcopy(self.state)
        result = campus.run_demo()
        self.assertEqual(self.state, before)
        self.assertEqual(campus.find_resource(result, "R003")["available"], 3)

    def test_starting_states_are_independent(self):
        campus.borrow(self.state, "F001", "R001", 1)
        fresh = campus.default_state()
        self.assertEqual(campus.find_resource(fresh, "R001")["available"], 10)
        self.assertEqual(fresh["borrow_records"], [])

    def test_add_and_list_resource(self):
        ok, _ = campus.add_resource(self.state, " r004 ", " Projector ", " Electronics ", "2")
        self.assertTrue(ok)
        self.assertEqual(campus.find_resource(self.state, "R004"), {
            "id": "R004", "name": "Projector", "category": "Electronics",
            "total": 2, "available": 2})
        campus.print_resources(self.state["resources"])
        self.assertIn("Projector", self.output.getvalue())

    def test_duplicate_ids_rejected(self):
        self.assert_rejected_without_change(
            lambda: campus.add_resource(self.state, " r001 ", "Other", "Electronics", 5))

    def test_invalid_new_resource_rejected(self):
        for args in (("", "Item", "Category", 1), ("R004", "", "Category", 1),
                     ("R004", "Item", "", 1), ("R004", "Item", "Category", 0)):
            with self.subTest(args=args):
                self.assert_rejected_without_change(lambda: campus.add_resource(self.state, *args))

    def test_positive_integer_validation(self):
        for value in (0, -1, "abc", "1.5", "", 1.5, 2.0, True, None, "²", "9" * 5000):
            with self.subTest(value=str(value)[:40]):
                self.assert_rejected_without_change(
                    lambda: campus.borrow(self.state, "F001", "R001", value))
        self.assertEqual(campus.parse_positive_int(" 2 "), 2)
        self.assertEqual(campus.parse_positive_int(2), 2)

    def test_unknown_fellow_and_resource_rejected(self):
        for action in (campus.borrow, campus.return_resource):
            for fellow_id, resource_id in (("F999", "R001"), ("F001", "R999")):
                with self.subTest(action=action.__name__, fellow_id=fellow_id, resource_id=resource_id):
                    self.assert_rejected_without_change(
                        lambda: action(self.state, fellow_id, resource_id, 1))

    def test_insufficient_stock_rejected(self):
        self.assert_rejected_without_change(lambda: campus.borrow(self.state, "F003", "R003", 4))

    def test_borrow_all_available_stock(self):
        ok, _ = campus.borrow(self.state, " f001 ", " r001 ", "10")
        self.assertTrue(ok)
        self.assertEqual(campus.find_resource(self.state, "R001")["available"], 0)
        self.assertEqual(campus.on_loan(self.state, "F001", "R001"), 10)
        self.assert_rejected_without_change(lambda: campus.borrow(self.state, "F002", "R001", 1))

    def test_excessive_and_other_fellow_returns_rejected(self):
        campus.borrow(self.state, "F002", "R002", 3)
        self.assert_rejected_without_change(lambda: campus.return_resource(self.state, "F002", "R002", 4))
        self.assert_rejected_without_change(lambda: campus.return_resource(self.state, "F001", "R002", 1))
        self.assert_rejected_without_change(lambda: campus.return_resource(self.state, "F002", "R002", "2.5"))

    def test_partial_and_full_returns_preserve_history(self):
        campus.borrow(self.state, "F001", "R001", 2)
        campus.borrow(self.state, "F001", "R001", 3)
        campus.borrow(self.state, "F002", "R001", 1)
        original = copy.deepcopy(self.state["borrow_records"])
        campus.return_resource(self.state, "F001", "R001", 4)
        self.assertEqual(campus.on_loan(self.state, "F001", "R001"), 1)
        campus.return_resource(self.state, "F001", "R001", 1)
        self.assertEqual(self.state["borrow_records"][:3], original)
        self.assertEqual([r["type"] for r in self.state["borrow_records"]],
                         ["BORROW", "BORROW", "BORROW", "RETURN", "RETURN"])
        self.assertEqual(campus.find_resource(self.state, "R001")["available"], 9)
        self.assertEqual(campus.on_loan(self.state, "F002", "R001"), 1)
        self.assertEqual(campus.on_loan(self.state, "F001", "R001"), 0)

    def test_case_insensitive_search_and_category(self):
        self.assertEqual([r["id"] for r in campus.search_by_name(self.state, "LAPtop")], ["R001"])
        self.assertEqual([r["id"] for r in campus.filter_by_category(self.state, " accessories ")],
                         ["R002", "R003"])
        self.assertEqual(campus.search_by_name(self.state, "missing"), [])
        self.assertEqual(campus.search_by_name(self.state, " "), [])

    def test_report_identifies_all_tied_leaders(self):
        campus.borrow(self.state, "F001", "R001", 2)
        campus.borrow(self.state, "F002", "R002", 2)
        report = campus.build_report(self.state)
        self.assertEqual([r["id"] for r in report["leaders"]], ["R001", "R002"])
        self.assertEqual(report["top_borrowed"], 2)
        campus.print_report(self.state)
        self.assertIn("Most borrowed (tie): Laptop (R001), Keyboard (R002)", self.output.getvalue())

    def test_report_uses_current_loans_rather_than_historical_borrowings(self):
        campus.borrow(self.state, "F001", "R001", 8)
        campus.return_resource(self.state, "F001", "R001", 7)
        campus.borrow(self.state, "F002", "R002", 2)
        report = campus.build_report(self.state)
        self.assertEqual(report["borrowed_units"], 3)
        self.assertEqual([r["id"] for r in report["leaders"]], ["R002"])

    def test_report_with_no_loans_or_empty_inventory(self):
        report = campus.build_report(self.state)
        self.assertEqual(report["leaders"], [])
        self.assertEqual(report["low_stock"], [])
        campus.print_report(self.state)
        self.assertIn("Most borrowed: None", self.output.getvalue())
        self.state["resources"].clear()
        self.assertEqual(campus.build_report(self.state)["total_units"], 0)

    def test_menu_handles_invalid_input_and_loops_until_exit(self):
        with patch("builtins.input", side_effect=["bad", "3", "F001", "R001", "abc", "1", "8"]):
            campus.menu(self.state)
        self.assertIn("Invalid option. Choose 1 to 8.", self.output.getvalue())
        self.assertIn("quantity must be a positive integer.", self.output.getvalue())
        self.assertIn("Goodbye!", self.output.getvalue())

    def test_menu_handles_interrupts_at_main_and_quantity_prompts(self):
        for inputs in ([EOFError], [KeyboardInterrupt], ["3", "F001", "R001", KeyboardInterrupt]):
            with self.subTest(inputs=inputs), patch("builtins.input", side_effect=inputs):
                before = copy.deepcopy(self.state)
                campus.menu(self.state)
                self.assertEqual(self.state, before)
        self.assertIn("Input closed. Exiting.", self.output.getvalue())



    def test_json_round_trip_and_missing_file(self):
        campus.add_resource(self.state, "R004", "Projector", "Electronics", 2)
        campus.borrow(self.state, "F001", "R001", 2)
        campus.return_resource(self.state, "F001", "R001", 1)
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "data.json"
            self.assertEqual(campus.load_state(filename), campus.default_state())
            campus.save_state(self.state, filename)
            reloaded = campus.load_state(filename)
            self.assertEqual(reloaded, self.state)
            self.assertEqual(campus.on_loan(reloaded, "F001", "R001"), 1)
            self.assertFalse(filename.with_name(filename.name + ".tmp").exists())

    def test_invalid_saved_data_is_rejected_and_preserved(self):
        inconsistent = copy.deepcopy(self.state)
        inconsistent["resources"][0]["available"] = 9
        duplicate = copy.deepcopy(self.state)
        duplicate["resources"].append(copy.deepcopy(duplicate["resources"][0]))
        bad_history = copy.deepcopy(self.state)
        bad_history["borrow_records"] = [
            {"type": "RETURN", "fellow_id": "F001", "resource_id": "R001", "quantity": 1},
            {"type": "BORROW", "fellow_id": "F001", "resource_id": "R001", "quantity": 1},
        ]
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "bad.json"
            for value in (None, {}, inconsistent, duplicate, bad_history):
                with self.subTest(value=value):
                    contents = json.dumps(value)
                    filename.write_text(contents, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        campus.load_state(filename)
                    self.assertEqual(filename.read_text(encoding="utf-8"), contents)
            filename.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ValueError):
                campus.load_state(filename)

    def test_menu_autosaves_before_interrupted_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "state.json"
            with patch("builtins.input", side_effect=["3", "F001", "R001", "2", EOFError]):
                campus.menu(self.state, filename)
            self.assertEqual(campus.load_state(filename), self.state)
            self.assertEqual(campus.find_resource(campus.load_state(filename), "R001")["available"], 8)

    def test_rejected_requests_do_not_change_saved_data(self):
        with tempfile.TemporaryDirectory() as directory:
            filename = Path(directory) / "state.json"
            campus.save_state(self.state, filename)
            before = filename.read_text(encoding="utf-8")
            with patch("builtins.input", side_effect=["3", "F003", "R003", "4", EOFError]):
                campus.menu(self.state, filename)
            self.assertEqual(filename.read_text(encoding="utf-8"), before)

    def test_failed_save_can_be_retried_on_exit(self):
        with patch("builtins.input", side_effect=["3", "F001", "R001", "1", "8"]), \
                patch.object(campus, "save_state", side_effect=[OSError("Disk full"), None]):
            campus.menu(self.state, "unused.json")
        self.assertIn("Disk full", self.output.getvalue())
        self.assertIn("Changes remain in memory", self.output.getvalue())
        self.assertIn("Goodbye!", self.output.getvalue())


if __name__ == "__main__":
    unittest.main()
