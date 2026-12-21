import unittest
from decimal import Decimal

from cart import line_total


class CartTests(unittest.TestCase):
    def test_no_discount(self):
        self.assertEqual(line_total(Decimal("2.50"), 4), Decimal("10.00"))

    def test_bulk_discount(self):
        # The docstring promises 10% off at 10 or more units.
        self.assertEqual(line_total(Decimal("2.00"), 10), Decimal("18.00"))


if __name__ == "__main__":
    unittest.main()
