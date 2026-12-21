import unittest

from text_utils import slugify


class SlugifyTests(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(slugify("Hello World"), "hello-world")

    def test_leading_punctuation(self):
        self.assertEqual(slugify("  ...Start"), "start")


if __name__ == "__main__":
    unittest.main()
