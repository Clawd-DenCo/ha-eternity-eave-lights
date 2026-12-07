"""Guard against UTF-8 punctuation misdecoded by legacy frontend clients."""
import pathlib
import unittest


class FrontendEncodingTests(unittest.TestCase):
    def test_card_transport_is_ascii_safe(self):
        card = pathlib.Path(__file__).resolve().parents[1] / "dashboard" / "eternity-card.js"
        self.assertTrue(card.read_bytes().isascii(),
                        "Use JS Unicode escapes for typography, not raw non-ASCII script bytes")
