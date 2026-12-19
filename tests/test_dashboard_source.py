"""Smoke-check dashboard syntax without starting a Streamlit server."""
import ast
from pathlib import Path
import unittest


class DashboardSourceTests(unittest.TestCase):
    def test_dashboard_is_valid_python(self):
        source = Path(__file__).resolve().parents[1] / 'dashboard' / 'app.py'
        ast.parse(source.read_text(encoding='utf-8'), filename=str(source))


if __name__ == '__main__':
    unittest.main()
