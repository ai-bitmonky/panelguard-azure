"""pytest setup for the concept cards.

Every card folder has a file named test_steps.py. Card folders are not Python packages, so pytest would see
two files with the same name. This hook imports each test_steps.py under its own name (card folder + file name).
"""
import importlib.util
import sys

import pytest

# Retired cards are kept in concepts/_archive/. They are not collected.
collect_ignore = ["_archive"]


class CardTests(pytest.Module):
    def _getobj(self):
        name = "card_tests_" + self.path.parent.name
        spec = importlib.util.spec_from_file_location(name, self.path)
        tests = importlib.util.module_from_spec(spec)
        sys.modules[name] = tests
        spec.loader.exec_module(tests)
        return tests


def pytest_pycollect_makemodule(module_path, parent):
    if module_path.name == "test_steps.py":
        return CardTests.from_parent(parent, path=module_path)
    return None
