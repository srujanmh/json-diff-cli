import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

from jsondiff import MISSING, diff, main, summary


class DiffTests(unittest.TestCase):
    def test_identical(self):
        self.assertEqual(diff({"a": [1, 2]}, {"a": [1, 2]}), [])

    def test_changed_value(self):
        self.assertEqual(diff({"a": 1}, {"a": 2}), [("changed", "$.a", 1, 2)])

    def test_type_change_counts(self):
        self.assertEqual(diff({"a": 1}, {"a": True}), [("changed", "$.a", 1, True)])

    def test_added_and_removed_keys(self):
        out = diff({"a": 1, "b": 2}, {"b": 2, "c": 3})
        self.assertEqual(out, [("removed", "$.a", 1, MISSING), ("added", "$.c", MISSING, 3)])

    def test_nested_and_array_paths(self):
        a = {"users": [{"name": "Ann"}, {"name": "Bo"}]}
        b = {"users": [{"name": "Ann"}, {"name": "Bob"}, {"name": "Cy"}]}
        self.assertEqual(diff(a, b), [
            ("changed", "$.users[1].name", "Bo", "Bob"),
            ("added", "$.users[2]", MISSING, {"name": "Cy"}),
        ])

    def test_odd_key_is_quoted(self):
        self.assertEqual(diff({"a b": 1}, {"a b": 2})[0][1], '$["a b"]')

    def test_ignore_order(self):
        self.assertEqual(diff([1, 2, 3], [3, 2, 1], ignore_order=True), [])
        self.assertEqual(diff([1, 2], [2, 4], ignore_order=True),
                         [("removed", "$[0]", 1, MISSING), ("added", "$[1]", MISSING, 4)])

    def test_summary(self):
        self.assertEqual(summary(diff({"a": 1}, {"a": 2, "b": 1})), "1 added, 0 removed, 1 changed")


class CliTests(unittest.TestCase):
    def _write(self, data):
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w") as fh:
            json.dump(data, fh)
        self.addCleanup(os.remove, path)
        return path

    def test_exit_codes_and_output(self):
        a, b = self._write({"x": 1}), self._write({"x": 2})
        buf = StringIO()
        with redirect_stdout(buf):
            self.assertEqual(main([a, b]), 1)
        self.assertIn("~ $.x: 1 -> 2", buf.getvalue())
        with redirect_stdout(StringIO()):
            self.assertEqual(main([a, a]), 0)

    def test_json_output(self):
        a, b = self._write({"x": 1}), self._write({})
        buf = StringIO()
        with redirect_stdout(buf):
            main([a, b, "--json"])
        self.assertEqual(json.loads(buf.getvalue()), [{"op": "removed", "path": "$.x", "old": 1}])


if __name__ == "__main__":
    unittest.main()
