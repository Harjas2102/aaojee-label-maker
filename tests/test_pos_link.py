"""The link to the POS (U-029): pairing, sending prints, prices, the fridge.

Pairing is two steps with a person in between (U-030): look() asks who is at
the address, the person compares how its certificate begins with the main
register's screen, and only then pair() sends the proof of the code - to that
very certificate and no other.

No network: the main register is played by tests/pos_fake.py.  The last class
is the exception - it talks real HTTPS to a server on this PC, to check that a
certificate with the wrong fingerprint is refused before anything is sent.
"""

import hashlib
import http.server
import json
import os
import shutil
import socket
import sqlite3
import ssl
import subprocess
import tempfile
import threading
import time
import unittest

import helpers
import pos_link
from barcode_engine import scanned_code_to_data6
from database import Database
from pos_fake import ADDRESS, CODE, FINGERPRINT, KEY, FakeRegister, dish, item

# HMAC-SHA256(key = the code as text, message = the fingerprint as text), hex.
# Computed outside this program (Node's crypto) for FINGERPRINT above.
PROOF_12345678 = "43eb1cb2b5785830c378079c8d0607f7904eb4aa76e4933d5e0167ae691834af"
PROOF_00000042 = "d4660aadedd393af9e1f3665a670b1f1e61c7af28bbd0c0b1a596b6810190c5b"
SHA256_OF_BYTES_0_TO_31 = "630dcd2966c4336691125448bbb25b4ff412a49c732db2c8abc1b8581bd710dd"


# ── is the POS's item at a code another product? (U-031) ─────────────────────

class TestOtherProduct(unittest.TestCase):
    """Pairs as the two programs really spell them.  (this program's name, its
    size, the POS's name, the POS's size)"""

    SAME = [
        ("PAPRIKA", "200 GM", "PEPRIKA 200G", ""),
        ("SOYA PILAU", "", "SOY PILAF", ""),
        ("MANGO MOUSSE", "", "MANGO  MOOSE  BIG", ""),
        ("STAR ANISE", "400 GM", "STARANISE 400GM", ""),
        ("CROWN CORIANDER SEEDS", "200 GM", "CORRIANDER SEED 200 GMS", ""),
        ("BASMATI RICE(PARBOILED)", "2 LB", "BASMATI PAR BOLIED", ""),
        ("MATER SOYA WADI", "", "MATTAR SOYA WADI", ""),
        ("AAOJEE GULAB JAMUN (SM)", "", "AAOJEE GULABJAMUN SMALL", ""),
        ("MIX VEG", "", "MIX VEGETABLE", ""),
        ("KALA CHANNA", "", "KALA CHANNA COOKED", ""),
        ("ROCK SUGAR", "350 GM", "THREE RIVERS ROCK SUGAR 350 GM", ""),
        ("BLACK PEPPER PWDR", "14 OZ", "BLACK PEPPER 14oz", ""),
        ("MASHROOM & PANEER", "", "MASHROOM", ""),
        ("KADHAI MUSHROOM", "", "KADAHI MUSHROO", ""),
        ("GOLDEN RAISINS", "1 LB", "GOLDEN RAISINS JUMBO", "1 LB"),
        ("ASSAM TEA", "450 GM", "ASSAM TEA 1 LB", ""),               # 450 g is a pound
        ("CINAMMON STICKS", "14 OZ", "CINAMMON STICKS", "1 LB"),     # 14 oz is sold as "a pound"
        ("GREEN CARDAMOM", "14 OZ (400 GM)", "GREEN  CARDAMOM 400 GM", ""),
        ("PHOOL MAKHANA", "0.36 LB", "PHOOL MAKHAN .36LB", ""),
        ("MATTAR PANEER", "", "MATTAR PANEER", "16 OZ"),             # no size here: nothing to compare
        ("TOASTED CORN", "14 OZ", "TOASTED CORN 14 0Z", ""),         # a size that cannot be read
        ("GOBHI MUTTAR", "", "GOBHI MATTAR", ""),
        ("URAD DAL", "2 LB", "URD DAL 2LB", ""),
        ("", "", "ANYTHING AT ALL", "5 LB"),                         # no name here: nothing to compare
        ("SOMETHING", "1 LB", "", ""),
    ]
    OTHER_NAME = [
        ("AAOJEE SANDWICH", "", "DEEP TANDOORI NAAN", ""),
        ("FURFUR", "14 OZ", "GREEN CARDAMOM 2LB", ""),
        ("AAOJEE GULAB JAMUN", "", "PAKORA", ""),
        ("KALA JEERA", "100 GM", "KALA JAMUN 14 OZ", ""),
        ("KALA JEERA", "7 OZ", "KALI JEERA RICE 2 LB", ""),
        ("TILDA BASMATI RICE", "2 LB", "TIL GUR 7OZ", ""),
        ("PLAIN PALAK", "", "PALAK ALOO", ""),
        ("MANGO CHUTNEY", "", "MANGO MOOSE", ""),
        ("KAJU PISTA BURFI", "7 OZ", "KAJU BADAM  BURFI 7 oz", ""),
        ("SPICEY CASHEW", "1 LB", "SPLIT CASHEWS 3 LB", ""),
        ("TAMRIND PASTE", "7 OZ", "TAMARIND SAUCE 7OZ", ""),
        ("VEG LO-MEIN", "", "VEG FRIED RICE", ""),
        ("SAFFRON RICE", "", "SAFFRON PEAS PILAF", ""),
        ("GUJRATI TOOR RINGER", "", "GUJRATI KADHI", ""),
    ]
    OTHER_SIZE = [
        ("PISTACHIO", "4 LB", "PISTACHIO KERNEL 100 GM", ""),
        ("ALMOND", "1 LB", "ALMOND", "3 LB"),
        ("ALMOND", "4 LB", "ALMONDS 3LB", ""),
        ("CUMIN SEED", "28 OZ (800 GM)", "CUMIN SEED 4 LB", ""),
        ("CINAMON STICK", "3.5 OZ", "CINMON  STICK 1.5LB", ""),
        ("COCONUT SLICES", "200 GM", "COCONUT 1 LB", ""),
        ("PEANUT", "1 LB", "PEANUT 1.5 LB", ""),
        ("BLACK PEPPER WHOLE", "7 OZ (200 GM)", "BLACK PEPPER WHOLE 800GM", ""),
    ]

    def test_names_and_sizes_as_the_two_programs_spell_them(self):
        for expected, pairs in (("", self.SAME), ("name", self.OTHER_NAME),
                                ("size", self.OTHER_SIZE)):
            for pair in pairs:
                with self.subTest(pair=pair):
                    self.assertEqual(pos_link.other_product(*pair), expected)

    def test_nothing_given_says_nothing(self):
        self.assertEqual(pos_link.other_product(None, None, None, None), "")
        self.assertEqual(pos_link.other_product("DAL", "", "X", ""), "")      # no word of three letters
        self.assertEqual(pos_link._weights("14 OZ (400 GM), 2LB, .5 kg, 0 OZ, 5 PCS"),
                         [14 * 28.3495, 400.0, 2 * 453.592, 500.0])


# ── the small pure pieces ────────────────────────────────────────────────────

class TestPieces(unittest.TestCase):
    def test_proof_matches_a_known_vector(self):
        self.assertEqual(pos_link.pairing_proof("12345678", FINGERPRINT), PROOF_12345678)
        self.assertEqual(pos_link.pairing_proof("00000042", FINGERPRINT), PROOF_00000042)
        # the POS writes the fingerprint in lower case before it checks
        self.assertEqual(pos_link.pairing_proof("12345678", FINGERPRINT.upper()), PROOF_12345678)

    def test_fingerprint_is_the_sha256_of_the_certificate_in_lower_case_hex(self):
        self.assertEqual(pos_link.fingerprint_of(bytes(range(32))), SHA256_OF_BYTES_0_TO_31)

    def test_address_as_typed(self):
        clean = pos_link.clean_address
        for typed, expected in [
                ("192.0.2.10", "https://192.0.2.10:8443"),
                ("  192.0.2.10:8443/ ", "https://192.0.2.10:8443"),
                ("https://192.0.2.10:8443", "https://192.0.2.10:8443"),
                ("HTTPS://192.0.2.10", "https://192.0.2.10:8443"),
                ("http://192.0.2.10:9000", "https://192.0.2.10:9000"),
                ("https://192.0.2.10:8443/phone", "https://192.0.2.10:8443"),
                ("register-pc", "https://register-pc:8443"),
                ("", ""), ("   ", ""), ("192.0.2.10:port", ""), ("two words", "")]:
            self.assertEqual(clean(typed), expected, typed)

    def test_code_as_typed(self):
        self.assertEqual(pos_link.clean_code(" 1234 5678 "), "12345678")
        self.assertEqual(pos_link.clean_code("1234-56"), "123456")

    def test_bad_typing_is_told_apart_from_good(self):
        self.assertEqual(pos_link.checked_address(" 192.0.2.10 "), ADDRESS)
        self.assertEqual(pos_link.checked_code("1234 5678"), "12345678")
        for typed in ("", "two words"):
            with self.assertRaises(pos_link.PosLinkError) as refused:
                pos_link.checked_address(typed)
            self.assertIn("address", str(refused.exception))
        for typed in ("", "1234", "123456789", "abcdefgh"):
            with self.assertRaises(pos_link.PosLinkError) as refused:
                pos_link.checked_code(typed)
            self.assertIn("8-digit code", str(refused.exception))

    def test_the_digits_shown_are_written_as_the_register_writes_them(self):
        # The POS (Host.cs, ServiceView; counter.js) writes "Its certificate begins
        # 0123 4567 89ab cdef.": the first sixteen digits of the lower-case
        # fingerprint, in fours, one space between.  A person compares the two by eye.
        shown = pos_link.fingerprint_shown
        self.assertEqual(shown(FINGERPRINT), "0123 4567 89ab cdef")
        self.assertEqual(shown(SHA256_OF_BYTES_0_TO_31), "630d cd29 66c4 3366")
        self.assertEqual(shown("fedcba9876543210" + "0" * 48), "fedc ba98 7654 3210")
        self.assertEqual(shown(FINGERPRINT.upper()), "0123 4567 89ab cdef")   # never capitals
        self.assertEqual(shown("  " + FINGERPRINT + "\n"), "0123 4567 89ab cdef")
        self.assertEqual(pos_link.Seen(ADDRESS, FINGERPRINT).shown, "0123 4567 89ab cdef")
        for fingerprint in (FINGERPRINT, SHA256_OF_BYTES_0_TO_31, "ff" * 32):
            self.assertRegex(shown(fingerprint), r"^[0-9a-f]{4} [0-9a-f]{4} [0-9a-f]{4} [0-9a-f]{4}$")
            register = FakeRegister()
            register.fingerprint = fingerprint
            self.assertEqual(register.screen_says(),
                             "Its certificate begins " + shown(fingerprint) + ".")
        # like the register, whole groups only, and nothing at all of nothing
        self.assertEqual(shown("0123456789"), "0123 4567")
        self.assertEqual(shown(""), "")
        self.assertEqual(shown(None), "")

    def test_a_print_is_sent_with_exactly_these_names(self):
        row = {"id": 1041, "printed_at": "2026-11-29 09:12:44", "product_id": 7,
               "product_name": "MATTAR PANEER", "size": "16 OZ", "barcode_number": "313200",
               "price": 6.99, "label_type": "Barcode", "label_size": "2.25x1.25", "copies": 12,
               "print_date": "11/29/2026", "date_line": "Best By : 12/9/2026",
               "printer": "Test Printer", "source": "Print", "sent_at": None, "reprint": 0}
        expected = {"id": 1041, "printedAt": "2026-11-29 09:12:44", "code": "313200",
                    "name": "MATTAR PANEER", "copies": 12, "labelType": "Barcode",
                    "source": "Print", "printDate": "11/29/2026",
                    "dateLine": "Best By : 12/9/2026", "reprint": False}
        sent = json.loads(json.dumps(pos_link.print_payload(row)))
        self.assertEqual(sent, expected)
        self.assertIs(sent["reprint"], False)                  # JSON false, not 0
        self.assertIs(pos_link.print_payload(dict(row, reprint=1))["reprint"], True)


# ── a database, a stand-in register and a link ───────────────────────────────

class LinkTestCase(helpers.TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.db = helpers.make_database(self.tmp, products=[])
        self.register = FakeRegister()
        self.register.items = {"313200": item("MATTAR PANEER", 699),
                               "312200": item("HAKKA NOODLES", 599)}
        self.link = self.new_link()

    def tearDown(self):
        self.link.stop(wait=5)
        super().tearDown()

    def new_link(self, **kwargs):
        return pos_link.PosLink(self.tmp, self.db.db_path, transport=self.register,
                                code_forms=scanned_code_to_data6, **kwargs)

    def pair(self, code=CODE):
        """Both steps of pairing, with a person who says the digits are the same."""
        seen = self.link.look("192.0.2.10")
        self.link.pair(seen.address, code, seen.fingerprint)

    def others(self) -> list[str]:
        """Every file in the program's folder that is not the products database."""
        return sorted(f for f in os.listdir(self.tmp) if not f.startswith("products.db"))

    def log(self, **entry):
        """One print, recorded the way the window records it."""
        row = {"product_id": 1, "product_name": "MATTAR PANEER", "size": "16 OZ",
               "barcode_number": "313200", "price": 6.99, "label_type": "Barcode",
               "label_size": "2.25x1.25", "copies": 12, "print_date": "11/29/2026",
               "date_line": "Best By : 12/9/2026", "printer": "Test Printer", "source": "Print"}
        row.update(entry)
        self.db.log_print(row)

    def rows(self) -> list[dict]:
        conn = sqlite3.connect(self.db.db_path)
        conn.row_factory = sqlite3.Row
        try:
            return [dict(r) for r in conn.execute("SELECT * FROM print_history ORDER BY id")]
        finally:
            conn.close()

    def sent_flags(self) -> list[bool]:
        return [r["sent_at"] is not None for r in self.rows()]

    def link_file(self) -> str:
        return os.path.join(self.tmp, pos_link.LINK_FILE)


# ── 6. off unless paired ─────────────────────────────────────────────────────

class TestNotPaired(LinkTestCase):
    def test_nothing_is_attempted(self):
        link = self.link
        self.log()
        self.assertFalse(link.paired)
        self.assertEqual(link.send_prints(), 0)
        self.assertFalse(link.refresh_prices(["313200"]))
        self.assertFalse(link.refresh_dishes())
        link.run_jobs()
        link.protect_print_ids()
        link.start()
        link.poke("prints", "prices", "dishes", codes=["313200"])
        time.sleep(0.2)
        self.assertEqual(self.register.calls, [])               # not one request
        self.assertIsNone(link._thread)                         # no background work
        self.assertEqual(link.pending_prints(), [])
        self.assertEqual(link.waiting_count(), 0)
        self.assertIsNone(link.price_for("313200"))
        self.assertFalse(link.fridge_known())
        self.assertIsNone(link.dish_for("313200"))
        self.assertEqual(self.sent_flags(), [False])
        self.assertEqual([f for f in os.listdir(self.tmp) if not f.startswith("products.db")],
                         [])                                    # no file written
        self.assertIn("not linked", link.status_lines()[0])

    def test_half_a_link_file_is_not_a_pairing(self):
        # Without the id counting started after, old history could be sent as new.
        with open(self.link_file(), "w", encoding="utf-8") as f:
            json.dump({"address": ADDRESS, "key": KEY, "fingerprint": FINGERPRINT}, f)
        self.log()
        link = self.new_link()
        self.assertFalse(link.paired)
        self.assertEqual(link.send_prints(), 0)
        self.assertEqual(self.register.calls, [])
        with open(self.link_file(), "w", encoding="utf-8") as f:
            f.write("not json at all")
        self.assertFalse(self.new_link().paired)


# ── 1. pairing ───────────────────────────────────────────────────────────────

class TestPairing(LinkTestCase):
    def test_pairing_keeps_the_key_and_the_fingerprint(self):
        self.pair("1234 5678")
        self.assertTrue(self.link.paired)
        with open(self.link_file(), encoding="utf-8") as f:
            kept = json.load(f)
        self.assertEqual((kept["address"], kept["key"], kept["fingerprint"], kept["send_after_id"]),
                         (ADDRESS, KEY, FINGERPRINT, 0))
        hello, pair = self.register.calls
        self.assertEqual(hello, ("GET", "/v1/hello", None, None, None))
        self.assertEqual(pair[:2], ("POST", "/v1/pair"))
        self.assertEqual(pair[2], {"name": "Kitchen label PC", "kind": "labels",
                                   "proof": PROOF_12345678})
        self.assertEqual(pair[3:], (None, FINGERPRINT))         # no key yet; only to that certificate
        bodies = json.dumps([body for _m, _p, body, _k, _f in self.register.calls])
        self.assertNotIn("12345678", bodies)                    # the code itself is never sent
        # a program started later is still paired, and asks with the key
        later = self.new_link()
        self.assertTrue(later.paired)
        self.assertTrue(later.refresh_dishes())
        self.assertEqual(self.register.calls[-1], ("GET", "/v1/dishes", None, KEY, FINGERPRINT))

    def test_a_wrong_code_changes_nothing(self):
        with self.assertRaises(pos_link.PosLinkError) as refused:
            self.pair("87654321")
        self.assertIn("code is not right", str(refused.exception))
        self.assertFalse(self.link.paired)
        self.assertFalse(os.path.exists(self.link_file()))
        self.register.pairing_code = None                       # the ten minutes are over
        with self.assertRaises(pos_link.PosLinkError) as refused:
            self.pair()
        self.assertIn("No device is being paired", str(refused.exception))

    def test_bad_typing_is_refused_before_anything_is_sent(self):
        for address in ("", "two words"):
            with self.assertRaises(pos_link.PosLinkError):
                self.link.look(address)
        for address, code in [("", CODE), ("two words", CODE), ("192.0.2.10", "1234"),
                              ("192.0.2.10", "123456789")]:
            with self.assertRaises(pos_link.PosLinkError):
                self.link.pair(address, code, FINGERPRINT)
        self.assertEqual(self.register.calls, [])

    # ── U-030: a person compares the certificate before the proof is sent ────

    def test_the_first_look_sends_nothing_made_from_the_code(self):
        seen = self.link.look(" 192.0.2.10 ")
        self.assertEqual(seen, (ADDRESS, FINGERPRINT))
        # what the window shows is what the register's own screen says
        self.assertEqual(seen.shown, "0123 4567 89ab cdef")
        self.assertEqual(self.register.screen_says(), "Its certificate begins 0123 4567 89ab cdef.")
        # one question, of whoever answers: no body, no key, and the code was never given
        self.assertEqual(self.register.calls, [("GET", "/v1/hello", None, None, None)])
        self.assertFalse(self.link.paired)
        self.assertEqual(self.others(), [])                     # no file written

    def test_they_are_different_no_proof_is_sent_and_nothing_is_kept(self):
        self.log()
        seen = self.link.look("192.0.2.10")
        self.register.fingerprint = "ff" * 32                   # the real register's screen says this
        self.assertNotEqual(self.register.screen_says(),
                            "Its certificate begins " + seen.shown + ".")
        # The person says "They are different": pairing stops there, and pair() is
        # never called.  All that ever left this PC is the first question.
        self.assertEqual(self.register.calls, [("GET", "/v1/hello", None, None, None)])
        sent = json.dumps(self.register.calls)
        self.assertNotIn("proof", sent)
        self.assertNotIn(PROOF_12345678, sent)
        self.assertNotIn(CODE, sent)
        self.assertEqual(self.register.pairing_code, CODE)      # the register's code was never tried
        self.assertFalse(self.link.paired)
        self.assertFalse(os.path.exists(self.link_file()))      # nothing in pos_link.json
        self.assertEqual(self.others(), [])                     # nor in any other file
        self.assertIn("not linked", self.link.status_lines()[0])
        self.assertEqual(self.link.send_prints(), 0)            # and nothing happens afterwards
        self.assertEqual(len(self.register.calls), 1)
        self.assertFalse(self.new_link().paired)                # nor after a restart

    def test_a_certificate_that_changed_after_the_look_gets_no_proof(self):
        seen = self.link.look("192.0.2.10")
        self.register.fingerprint = "ff" * 32                   # another PC answers now
        with self.assertRaises(pos_link.WrongCertificate) as refused:
            self.link.pair(seen.address, CODE, seen.fingerprint)
        self.assertIn("did not show the certificate you compared", str(refused.exception))
        self.assertIn("Nothing was sent", str(refused.exception))
        self.assertEqual(self.register.paths(), ["/v1/hello"])  # no proof reached it
        tried = self.register.calls[-1]
        self.assertEqual((tried[0], tried[1], tried[4]), ("POST", "/v1/pair", FINGERPRINT))
        self.assertEqual(self.register.pairing_code, CODE)
        self.assertFalse(self.link.paired)
        self.assertFalse(os.path.exists(self.link_file()))
        self.assertEqual(self.others(), [])
        # the same when it is the transport that sees another certificate at the second connection
        shows = iter([FINGERPRINT, "ee" * 32])

        def changing(address, method, path, body=None, key=None, fingerprint=None, timeout=None):
            self.register.fingerprint = next(shows)
            return self.register(address, method, path, body, key, fingerprint, timeout)

        self.register.calls.clear()
        self.register.received.clear()
        self.link._transport = changing
        seen = self.link.look("192.0.2.10")
        self.assertEqual(seen.fingerprint, FINGERPRINT)
        with self.assertRaises(pos_link.WrongCertificate):
            self.link.pair(seen.address, CODE, seen.fingerprint)
        self.assertEqual(self.register.paths(), ["/v1/hello"])
        self.assertFalse(self.link.paired)
        self.assertFalse(os.path.exists(self.link_file()))

    def test_the_proof_goes_only_to_the_certificate_that_was_compared(self):
        # Whatever answers now, the proof is made for the compared certificate and
        # sent pinned to it: never to "whoever answers".
        for not_a_fingerprint in (None, "", "0123 4567 89ab cdef", FINGERPRINT[:-1],
                                  FINGERPRINT + "0", "zz" * 32, 12345678):
            with self.assertRaises(pos_link.PosLinkError) as refused:
                self.link.pair("192.0.2.10", CODE, not_a_fingerprint)
            self.assertIn("has not been compared", str(refused.exception))
        with self.assertRaises(TypeError):
            self.link.pair("192.0.2.10", CODE)                  # pairing without comparing is gone
        self.assertEqual(self.register.calls, [])
        self.assertEqual(self.others(), [])
        self.link.pair("192.0.2.10", CODE, FINGERPRINT.upper()) # as a person might copy it
        self.assertEqual(self.register.calls, [("POST", "/v1/pair",
                                                {"name": "Kitchen label PC", "kind": "labels",
                                                 "proof": PROOF_12345678}, None, FINGERPRINT)])
        with open(self.link_file(), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["fingerprint"], FINGERPRINT)

    def test_pairing_again_is_compared_like_the_first_time(self):
        self.pair()
        self.assertTrue(self.link.refresh_prices(["313200"]))
        with open(self.link_file(), "rb") as f:
            kept = f.read()
        asked = len(self.register.calls)
        self.register.pairing_code = "22223333"
        seen = self.link.look("192.0.2.10")                     # "Pair again"
        # the same question as the first time: of whoever answers, and without the key
        self.assertEqual(self.register.calls[asked:], [("GET", "/v1/hello", None, None, None)])
        self.assertEqual(seen.fingerprint, FINGERPRINT)         # the one kept, and still nothing is sent
        # "They are different": the link is exactly as it was
        with open(self.link_file(), "rb") as f:
            self.assertEqual(f.read(), kept)
        self.assertTrue(self.link.paired)
        self.assertEqual(self.link.price_for("313200").cents, 699)
        self.assertEqual(self.register.pairing_code, "22223333")
        # "They are the same": paired again, and the prices of the same register are kept
        self.link.pair(seen.address, "22223333", seen.fingerprint)
        self.assertTrue(self.link.paired)
        self.assertEqual(self.link.price_for("313200").cents, 699)
        self.assertEqual(self.register.calls[-1][4], FINGERPRINT)

    def test_nobody_or_somebody_else_at_that_address(self):
        self.register.down = True
        with self.assertRaises(pos_link.PosLinkError) as refused:
            self.pair()
        self.assertIn("No main register answered at https://192.0.2.10:8443", str(refused.exception))
        self.link._transport = lambda *a, **k: (200, "<html>a router's page</html>", "ab" * 32)
        with self.assertRaises(pos_link.PosLinkError) as refused:
            self.pair()
        self.assertIn("not the main register", str(refused.exception))
        self.assertFalse(self.link.paired)

    def test_history_from_before_pairing_is_never_sent(self):
        for _ in range(3):
            self.log()
        self.pair()
        self.assertEqual(self.link.waiting_count(), 0)
        self.log(copies=5)
        self.log(copies=6)
        self.assertEqual(self.link.send_prints(), 2)
        self.assertEqual([p["id"] for p in self.register.prints], [4, 5])
        self.assertEqual(self.sent_flags(), [False, False, False, True, True])

    def test_pairing_again_sends_what_waited_meanwhile(self):
        self.pair()
        self.register.key = "the register made a new one"       # this PC was switched off there
        self.log()
        self.assertEqual(self.link.send_prints(), 0)
        self.assertTrue(self.link.needs_pairing)
        self.assertIn("Pair again", "\n".join(self.link.status_lines()))
        self.assertEqual(self.sent_flags(), [False])
        self.register.pairing_code = "22223333"
        self.pair("22223333")
        self.assertFalse(self.link.needs_pairing)
        self.assertEqual(self.link.send_prints(), 1)            # the print made in between counts
        self.assertEqual(self.sent_flags(), [True])

    def test_removing_the_link_stops_everything(self):
        self.pair()
        self.assertTrue(self.link.refresh_prices(["313200"]))
        self.log()
        self.link.unpair()
        self.assertFalse(self.link.paired)
        self.assertFalse(os.path.exists(self.link_file()))
        self.assertIsNone(self.link.price_for("313200"))
        before = len(self.register.calls)
        self.assertEqual(self.link.send_prints(), 0)
        self.assertEqual(len(self.register.calls), before)
        # paired again later: counting starts at that moment, the old print is not sent
        self.register.pairing_code = "22223333"
        self.pair("22223333")
        self.log(copies=2)
        self.assertEqual(self.link.send_prints(), 1)
        self.assertEqual(self.sent_flags(), [False, True])


# ── 2. after every print: send what has not been sent ────────────────────────

class TestPrints(LinkTestCase):
    def setUp(self):
        super().setUp()
        self.pair()

    def test_rows_are_marked_sent_only_when_the_pos_answered(self):
        for copies in (12, 3, 1):
            self.log(copies=copies)
        self.register.down = True
        self.assertEqual(self.link.send_prints(), 0)
        self.assertEqual(self.sent_flags(), [False, False, False])     # all still waiting
        self.assertIs(self.link.online, False)
        self.assertEqual(self.link.waiting_count(), 3)
        self.assertIn("3 prints are waiting", "\n".join(self.link.status_lines()))
        self.register.down = False
        self.assertEqual(self.link.send_prints(), 3)
        self.assertEqual(self.sent_flags(), [True, True, True])
        self.assertIs(self.link.online, True)
        self.assertEqual([(p["id"], p["copies"]) for p in self.register.prints],
                         [(1, 12), (2, 3), (3, 1)])
        asked = len(self.register.calls)
        self.assertEqual(self.link.send_prints(), 0)                   # nothing left: no request
        self.assertEqual(len(self.register.calls), asked)
        self.assertIn("Every print has been sent", "\n".join(self.link.status_lines()))

    def test_an_answer_that_is_not_the_answer_leaves_rows_unsent(self):
        self.log()
        for wrong in [(500, {"error": "The main register could not do that. Nothing was changed."}),
                      (400, {"error": "The request could not be read."}),
                      (200, "<html>not the POS</html>"),
                      (200, {"something": "else"}),
                      (200, [1, 2, 3])]:
            self.register.prints_answer = wrong
            self.assertEqual(self.link.send_prints(), 0, wrong)
            self.assertEqual(self.sent_flags(), [False], wrong)
        self.register.prints_answer = None
        self.assertEqual(self.link.send_prints(), 1)
        self.assertEqual(self.sent_flags(), [True])

    def test_every_row_is_sent_as_it_is_and_the_pos_decides(self):
        self.log()                                                     # a dish: 12 containers
        self.log(label_type="Ingredient", date_line="")                # second label on the same container
        self.log(source="Test Print", copies=1)
        self.log(reprint=True)                                         # the label tore
        self.log(date_line="Packed : 11/29/2026", barcode_number="100009", product_name="LOBIA")
        self.log(barcode_number="999999", product_name="NEW DISH", copies=4)
        self.log(label_type="Combined", barcode_number="312200", product_name="HAKKA NOODLES")
        self.assertEqual(self.link.send_prints(), 7)
        self.assertEqual(len(self.register.calls[-1][2]["prints"]), 7)  # one request, all seven
        self.assertEqual(sorted(self.register.taken), [1, 6, 7])
        self.assertEqual(self.link.no_item, ["999999"])
        self.assertIn("999999", "\n".join(self.link.status_lines()))
        self.assertEqual([p["reprint"] for p in self.register.prints],
                         [False, False, False, True, False, False, False])
        # marked sent whatever became of them
        self.assertEqual(self.sent_flags(), [True] * 7)
        self.assertRegex(self.rows()[0]["sent_at"], r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$")

    def test_five_hundred_rows_at_a_time(self):
        conn = sqlite3.connect(self.db.db_path)
        with conn:
            conn.executemany(
                "INSERT INTO print_history (printed_at, product_name, barcode_number, label_type, "
                "copies, print_date, date_line, source) VALUES (?, 'MATTAR PANEER', '313200', "
                "'Barcode', 1, '11/29/2026', 'Best By : 12/9/2026', 'Print')",
                [("2026-11-29 09:00:00",)] * 1203)
        conn.close()
        self.assertEqual(self.link.send_prints(), 1203)
        sizes = [len(body["prints"]) for _m, path, body, _k, _f in self.register.calls
                 if path == "/v1/labels/prints"]
        self.assertEqual(sizes, [500, 500, 203])
        self.assertEqual(self.link.waiting_count(), 0)
        self.assertEqual(len(self.register.taken), 1203)

    def test_a_row_sent_twice_is_taken_once(self):
        self.log()
        self.assertEqual(self.link.send_prints(), 1)
        conn = sqlite3.connect(self.db.db_path)
        with conn:                                                     # as if the mark had been lost
            conn.execute("UPDATE print_history SET sent_at = NULL")
        conn.close()
        self.assertEqual(self.link.send_prints(), 1)
        self.assertEqual(len(self.register.prints), 2)
        self.assertEqual(self.register.taken, {1})
        self.assertEqual(self.sent_flags(), [True])

    def test_another_certificate_gets_nothing(self):
        self.log()
        self.register.fingerprint = "ff" * 32                          # not the register we paired with
        received = len(self.register.received)
        self.assertEqual(self.link.send_prints(), 0)
        self.assertFalse(self.link.refresh_prices(["313200"]))
        self.assertFalse(self.link.refresh_dishes())
        self.assertEqual(len(self.register.received), received)        # nothing reached it
        self.assertEqual(self.sent_flags(), [False])
        self.assertTrue(self.link.needs_pairing)
        self.assertIs(self.link.online, False)
        self.assertIn("different certificate", "\n".join(self.link.status_lines()))
        self.register.fingerprint = FINGERPRINT                        # the real register is back
        self.assertEqual(self.link.send_prints(), 1)
        self.assertFalse(self.link.needs_pairing)

    def test_a_backup_put_back_never_repeats_an_id_the_pos_has(self):
        self.log()
        self.assertEqual(self.link.send_prints(), 1)                   # id 1
        backup = os.path.join(self.tmp, "older.db")
        self.db.export_to(backup)
        self.log(copies=2)
        self.log(copies=3)
        self.assertEqual(self.link.send_prints(), 2)                   # ids 2 and 3
        self.db.restore_from(backup)                                   # history is back to id 1
        self.assertEqual([r["id"] for r in self.rows()], [1])
        self.link.protect_print_ids()
        self.log(copies=4)
        self.assertEqual([r["id"] for r in self.rows()], [1, 4])       # not 2: the POS has seen 2
        self.assertEqual(self.link.send_prints(), 1)
        self.assertEqual(self.register.prints[-1]["copies"], 4)
        self.assertIn(4, self.register.taken)
        # the same holds for a program started after the database was replaced
        os.remove(os.path.join(self.tmp, pos_link.CACHE_FILE))
        self.db.restore_from(backup)
        self.new_link().protect_print_ids()                            # nothing kept: no harm done
        self.assertEqual([r["id"] for r in self.rows()], [1])


# ── 3. the price lives in the POS ────────────────────────────────────────────

class TestPrices(LinkTestCase):
    def setUp(self):
        super().setUp()
        for name, code in (("MATTAR PANEER", "313200"), ("HAKKA NOODLES", "312200"),
                           ("NOT IN THE POS", "999999")):
            self.db.save_product({"name": name, "barcode_number": code, "price": 1.00})
        self.db.save_product({"name": "NO BARCODE"})
        self.pair()

    def test_prices_are_asked_kept_and_used_when_the_pos_cannot_be_reached(self):
        self.assertIsNone(self.link.price_for("313200"))               # nothing known yet
        self.assertTrue(self.link.refresh_prices())                    # every product's code
        self.assertEqual(self.register.calls[-1][:3],
                         ("POST", "/v1/labels/prices", {"codes": ["312200", "313200", "999999"]}))
        price = self.link.price_for("313200")
        self.assertEqual((price.cents, price.dollars, price.name, price.still_sold),
                         (699, 6.99, "MATTAR PANEER", True))
        self.assertEqual(self.link.price_for("312200").cents, 599)
        self.assertIsNone(self.link.price_for("999999"))               # the POS does not know it
        self.assertIsNone(self.link.price_for(""))

        self.register.down = True
        self.register.items["313200"] = item("MATTAR PANEER", 749)     # changed, but out of reach
        self.assertFalse(self.link.refresh_prices())
        self.assertIs(self.link.online, False)                         # so the screen can say so
        self.assertEqual(self.link.price_for("313200").cents, 699)     # the last price given
        restarted = self.new_link()                                    # the program was closed and opened
        self.assertEqual(restarted.price_for("313200").cents, 699)
        self.assertIsNone(restarted.online)

        self.register.down = False
        self.assertTrue(restarted.refresh_prices(["313200"]))
        self.assertEqual(restarted.price_for("313200").cents, 749)
        self.assertEqual(restarted.price_for("312200").cents, 599)     # not asked: kept

    def test_versions_move_only_when_a_price_changes(self):
        self.link.refresh_prices()
        seen = self.link.prices_version
        self.link.refresh_prices()
        self.assertEqual(self.link.prices_version, seen)
        self.register.items["312200"] = item("HAKKA NOODLES", 649)
        self.link.refresh_prices()
        self.assertEqual(self.link.prices_version, seen + 1)

    def test_a_code_the_pos_no_longer_knows_is_forgotten(self):
        self.link.refresh_prices()
        del self.register.items["312200"]
        self.assertTrue(self.link.refresh_prices())
        self.assertIsNone(self.link.price_for("312200"))
        self.assertIsNone(self.new_link().price_for("312200"))
        self.assertEqual(self.link.price_for("313200").cents, 699)

    def test_by_weight_and_unpriced_items_keep_their_own_price(self):
        self.register.items["313200"] = item("MATTAR PANEER", 699, by_weight=True)   # 6.99 a pound
        self.register.items["312200"] = item("HAKKA NOODLES", 0)
        self.link.refresh_prices()
        self.assertIsNone(self.link.price_for("313200"))
        self.assertIsNone(self.link.price_for("312200"))
        self.register.items["312200"] = item("HAKKA NOODLES", 599, still_sold=False)
        self.link.refresh_prices()
        self.assertEqual(self.link.price_for("312200"), (599, "HAKKA NOODLES", "16 OZ", False))

    def test_another_product_at_the_code_keeps_its_own_price(self):
        # U-031: where this program has MATTAR PANEER the POS has another product
        self.register.items["313200"] = item("DEEP TANDOORI NAAN", 4800, size="")
        self.link.refresh_prices()
        self.assertEqual(self.link.price_for("313200").cents, 4800)    # asked by the code alone: as before
        self.assertIsNone(self.link.price_for("313200", "MATTAR PANEER", ""))
        other = self.link.other_at("313200", "MATTAR PANEER", "")
        self.assertEqual((other.cents, other.name), (4800, "DEEP TANDOORI NAAN"))
        self.assertEqual(self.link.price_for("312200", "HAKKA NOODLES", "").cents, 599)
        self.assertIsNone(self.link.other_at("312200", "HAKKA NOODLES", ""))
        self.assertIsNone(self.link.other_at("999999", "NOT IN THE POS"))     # the POS does not know it
        self.assertEqual(self.link.others_count(), 1)
        self.assertIn("1 product keeps its own price: the POS has another product at its code.",
                      self.link.status_lines())

        # the same name in another size is another product too
        self.register.items["313200"] = item("MATTAR PANEER", 1599, size="3 LB")
        self.link.refresh_prices()
        self.assertIsNone(self.link.price_for("313200", "MATTAR PANEER", "1 LB"))
        self.assertEqual(self.link.other_at("313200", "MATTAR PANEER", "1 LB").cents, 1599)
        self.assertEqual(self.link.price_for("313200", "MATTAR PANEER", "").cents, 1599)   # no size here to compare
        self.assertEqual(self.link.others_count(), 0)                  # the product as saved has no size
        self.assertFalse(any("own price" in line for line in self.link.status_lines()))

    def test_two_thousand_codes_at_a_time(self):
        codes = [f"{n:06d}" for n in range(100000, 104100)]
        self.assertTrue(self.link.refresh_prices(codes))
        sizes = [len(body["codes"]) for _m, path, body, _k, _f in self.register.calls
                 if path == "/v1/labels/prices"]
        self.assertEqual(sizes, [2000, 2000, 100])


# ── 4. what the cook sees ────────────────────────────────────────────────────

class TestFridge(LinkTestCase):
    def setUp(self):
        super().setUp()
        self.now = [1000.0]
        self.link = self.new_link(clock=lambda: self.now[0])
        self.pair()
        self.register.dishes = [dish("313200", "MATTAR PANEER", left=7, take_out=3, made=12, sold=5),
                                dish("03143009", "ALOO MATTAR", left=2)]

    def test_shown_while_the_pos_answers_and_not_when_it_cannot_be_reached(self):
        self.assertFalse(self.link.fridge_known())                     # not asked yet
        self.assertTrue(self.link.refresh_dishes())
        self.assertTrue(self.link.fridge_known())
        found = self.link.dish_for("313200")
        self.assertEqual((found["left"], found["takeOutToday"], found["madeToday"], found["soldToday"]),
                         (7, 3, 12, 5))
        self.assertIsNone(self.link.dish_for("312200"))                # not in the fridge
        self.assertEqual(self.link.fridge_day, "2026-11-29")
        self.register.down = True
        self.assertFalse(self.link.refresh_dishes())
        self.assertFalse(self.link.fridge_known())
        self.assertIsNone(self.link.dish_for("313200"))

    def test_any_failed_request_hides_the_fridge(self):
        self.link.refresh_dishes()
        self.register.down = True
        self.log()
        self.link.send_prints()                                        # the POS is found to be out of reach
        self.assertFalse(self.link.fridge_known())
        self.assertIsNone(self.link.dish_for("313200"))

    def test_an_old_answer_is_not_shown(self):
        self.link.refresh_dishes()
        self.now[0] += pos_link.FRIDGE_FRESH_SECONDS + 1
        self.assertFalse(self.link.fridge_known())
        self.link.refresh_dishes()
        self.assertTrue(self.link.fridge_known())

    def test_a_dish_filed_under_its_whole_barcode_is_found_by_its_six_digits(self):
        self.link.refresh_dishes()
        self.assertEqual(self.link.dish_for("314300")["left"], 2)      # 03143009 is 314300 as scanned


# ── the background worker: printing never waits ─────────────────────────────

class TestWorker(LinkTestCase):
    def setUp(self):
        super().setUp()
        self.pair()

    def test_a_poke_sends_in_the_background(self):
        self.link.start()
        self.log()
        self.link.poke("prints")
        self.assertTrue(self.link.wait_idle(10))
        self.assertEqual(self.sent_flags(), [True])
        self.assertIn("/v1/dishes", self.register.paths())             # the fridge changed: asked again
        thread = self.link._thread
        self.link.stop(wait=5)
        self.assertFalse(thread.is_alive())

    def test_a_slow_pos_never_holds_up_a_print(self):
        arrived, release = threading.Event(), threading.Event()

        def slow(*args, **kwargs):
            arrived.set()
            release.wait(20)
            return self.register(*args, **kwargs)

        self.link._transport = slow
        self.link.start()
        self.log()
        self.link.poke("prints")
        self.assertTrue(arrived.wait(10))               # the worker is now waiting for the POS
        started = time.monotonic()
        self.log(copies=3)                              # the next print is recorded ...
        self.link.poke("prints")                        # ... and its poke comes straight back
        self.assertLess(time.monotonic() - started, 2.0)
        self.assertEqual(self.sent_flags(), [False, False])
        release.set()
        self.assertTrue(self.link.wait_idle(20))
        self.assertEqual(self.sent_flags(), [True, True])

    def test_unsent_rows_are_tried_again_by_themselves(self):
        self.link.retry_seconds = 0.2                   # "every few minutes", made short
        self.register.down = True
        self.link.start()
        self.log()
        self.link.poke("prints")
        self.assertTrue(self.link.wait_idle(10))
        self.assertEqual(self.sent_flags(), [False])
        self.register.down = False                      # the POS is back; nobody prints
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and self.sent_flags() != [True]:
            time.sleep(0.05)
        self.assertEqual(self.sent_flags(), [True])
        self.assertIn("/v1/labels/prints", self.register.paths())

    def test_a_fault_in_one_step_does_not_stop_the_worker(self):
        def broken(*args, **kwargs):
            raise RuntimeError("something nobody expected")

        self.link._transport = broken
        self.link.start()
        self.log()
        self.link.poke("prints", "prices", "dishes")
        self.assertTrue(self.link.wait_idle(10))
        self.assertEqual(self.sent_flags(), [False])
        self.assertIs(self.link.online, False)
        self.link._transport = self.register
        self.link.poke("prints")
        self.assertTrue(self.link.wait_idle(10))
        self.assertEqual(self.sent_flags(), [True])


# ── the database: two new columns, added without touching anything else ─────

class TestHistoryColumns(helpers.TempDirTestCase):
    def _database_from_before(self) -> str:
        """A database as the U-028 program left it: print_history without the new columns."""
        path = os.path.join(self.tmp, "products.db")
        Database(path)
        conn = sqlite3.connect(path)
        conn.executescript("""
            DROP TABLE print_history;
            CREATE TABLE print_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT, printed_at TEXT NOT NULL, product_id INTEGER,
                product_name TEXT NOT NULL DEFAULT '', size TEXT NOT NULL DEFAULT '',
                barcode_number TEXT NOT NULL DEFAULT '', price REAL,
                label_type TEXT NOT NULL DEFAULT '', label_size TEXT NOT NULL DEFAULT '',
                copies INTEGER NOT NULL DEFAULT 1, print_date TEXT NOT NULL DEFAULT '',
                date_line TEXT NOT NULL DEFAULT '', printer TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT '');
            INSERT INTO products (name, barcode_number, price) VALUES ('MATTAR PANEER', '313200', 6.99);
            INSERT INTO print_history (printed_at, product_name, barcode_number, label_type, copies,
                                       print_date, date_line, source)
                VALUES ('2026-11-17 09:00:00', 'MATTAR PANEER', '313200', 'Barcode', 12,
                        '11/17/2026', 'Best By : 11/27/2026', 'Print');
            PRAGMA user_version = 2;
        """)
        conn.commit()
        conn.close()
        return path

    def test_columns_are_added_once_with_a_copy_saved_first(self):
        path = self._database_from_before()
        backups = os.path.join(self.tmp, "backups")
        db = Database(path, backup_dir=backups)
        conn = sqlite3.connect(path)
        columns = {r[1] for r in conn.execute("PRAGMA table_info(print_history)")}
        self.assertTrue({"sent_at", "reprint"} <= columns)
        self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 3)
        old = conn.execute("SELECT product_name, copies, date_line, sent_at, reprint "
                           "FROM print_history").fetchall()
        conn.close()
        self.assertEqual(old, [("MATTAR PANEER", 12, "Best By : 11/27/2026", None, 0)])
        saved = [f for f in os.listdir(backups) if f.startswith("premigration_v3_")]
        self.assertEqual(len(saved), 1)
        before = sqlite3.connect(os.path.join(backups, saved[0]))
        self.assertNotIn("sent_at", {r[1] for r in before.execute("PRAGMA table_info(print_history)")})
        before.close()
        Database(path, backup_dir=backups)                             # the next start: nothing to do
        self.assertEqual(len(os.listdir(backups)), 1)
        self.assertEqual(len(db.get_print_history()), 1)

    def test_a_print_is_recorded_as_counted_unless_said_otherwise(self):
        db = helpers.make_database(self.tmp, products=[])
        db.log_print({"product_name": "A", "copies": 2})
        db.log_print({"product_name": "B", "reprint": True})
        rows = {r["product_name"]: r for r in db.get_print_history()}
        self.assertEqual((rows["A"]["reprint"], rows["A"]["sent_at"]), (0, None))
        self.assertEqual((rows["B"]["reprint"], rows["B"]["sent_at"]), (1, None))

    def test_a_restored_older_backup_gets_the_columns_too(self):
        old = self._database_from_before()
        kept = os.path.join(self.tmp, "kept.db")
        shutil.copyfile(old, kept)
        os.remove(old)
        db = helpers.make_database(self.tmp, products=[])
        db.restore_from(kept)
        db.log_print({"product_name": "AFTER", "reprint": True})
        self.assertEqual(sorted((r["product_name"], r["reprint"]) for r in db.get_print_history()),
                         [("AFTER", 1), ("MATTAR PANEER", 0)])


# ── real HTTPS on this PC: the certificate is checked before anything is sent ─

def _openssl() -> str | None:
    found = shutil.which("openssl")
    if found:
        return found
    for path in (r"C:\Program Files\Git\mingw64\bin\openssl.exe",
                 r"C:\Program Files\Git\usr\bin\openssl.exe",
                 r"C:\Program Files\OpenSSL\bin\openssl.exe",
                 r"C:\Program Files\OpenSSL-Win64\bin\openssl.exe"):
        if os.path.exists(path):
            return path
    return None


def _make_certificate(folder: str) -> tuple[str, str] | None:
    """A throw-away self-signed certificate, made new for every run in a temp
    folder.  Nothing of it is kept or is in Git."""
    exe = _openssl()
    if not exe:
        return None
    config = os.path.join(folder, "req.cnf")
    with open(config, "w", encoding="ascii") as f:
        f.write("[req]\ndistinguished_name = dn\nprompt = no\n[dn]\nCN = Label link test\n")
    for n, key_kind in enumerate((["-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1"],
                                  ["-newkey", "rsa:2048"])):
        key, cert = os.path.join(folder, f"key{n}.pem"), os.path.join(folder, f"cert{n}.pem")
        try:
            done = subprocess.run([exe, "req", "-x509", *key_kind, "-nodes", "-keyout", key,
                                   "-out", cert, "-days", "2", "-config", config],
                                  capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0 and os.path.exists(cert) and os.path.exists(key):
            return cert, key
    return None


class _RegisterOverHttps(http.server.BaseHTTPRequestHandler):
    """Carries each request to the stand-in register, as the POS's window does."""
    protocol_version = "HTTP/1.1"

    def _answer(self):
        length = int(self.headers.get("Content-Length") or 0)
        text = self.rfile.read(length).decode("utf-8") if length else ""
        authorization = self.headers.get("Authorization") or ""
        key = authorization[7:].strip() if authorization.lower().startswith("bearer ") else None
        self.server.arrived.append({"method": self.command, "path": self.path, "key": key,
                                    "content_type": self.headers.get("Content-Type"),
                                    "body": text})
        try:
            body = json.loads(text) if text else {}
        except ValueError:
            body = {}
        status, data = self.server.register.route(self.command, self.path,
                                                  body if isinstance(body, dict) else {}, key)
        payload = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = _answer
    do_POST = _answer

    def log_message(self, *args):
        pass


class TestRealHttps(helpers.TempDirTestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp(prefix="aaojee_cert_")
        made = _make_certificate(cls.folder)
        if made is None:
            shutil.rmtree(cls.folder, ignore_errors=True)
            raise unittest.SkipTest("no openssl on this PC to make a test certificate")
        cert, key = made
        with open(cert, encoding="ascii") as f:
            cls.fingerprint = hashlib.sha256(ssl.PEM_cert_to_DER_cert(f.read())).hexdigest()
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _RegisterOverHttps)
        cls.server.daemon_threads = True
        cls.server.handle_error = lambda *args: None        # a client that hangs up is expected
        cls.server.arrived = []
        cls.server.register = FakeRegister()
        cls.server.register.fingerprint = cls.fingerprint
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        cls.server.socket = context.wrap_socket(cls.server.socket, server_side=True)
        cls.address = f"https://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.folder, ignore_errors=True)

    def setUp(self):
        super().setUp()
        self.register = self.server.register
        self.register.pairing_code = CODE
        self.register.items = {"313200": item("MATTAR PANEER", 699)}
        self.register.dishes = [dish("313200", "MATTAR PANEER", left=7)]

    def arrived(self) -> list[dict]:
        return list(self.server.arrived)

    def test_the_fingerprint_seen_is_the_certificates(self):
        status, text, seen = pos_link.https_request(self.address, "GET", "/v1/hello", timeout=20)
        self.assertEqual((status, seen), (200, self.fingerprint))
        self.assertEqual(json.loads(text)["store"], "TEST STORE")

    def test_the_right_certificate_gets_the_key_and_the_request(self):
        status, text, _seen = pos_link.https_request(
            self.address, "POST", "/v1/labels/prices", {"codes": ["313200"]}, KEY,
            self.fingerprint, 20)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(text)["items"][0]["priceCents"], 699)
        got = self.arrived()[-1]
        self.assertEqual((got["method"], got["path"], got["key"], got["content_type"]),
                         ("POST", "/v1/labels/prices", KEY, "application/json"))
        self.assertEqual(json.loads(got["body"]), {"codes": ["313200"]})
        # upper case, as a person might copy it, is the same fingerprint
        status, _text, _seen = pos_link.https_request(
            self.address, "GET", "/v1/dishes", None, KEY, self.fingerprint.upper(), 20)
        self.assertEqual(status, 200)

    def test_a_wrong_certificate_is_refused_before_anything_is_sent(self):
        before = len(self.arrived())
        with self.assertRaises(pos_link.WrongCertificate):
            pos_link.https_request(self.address, "POST", "/v1/labels/prints", {"prints": []},
                                   KEY, "00" * 32, 20)
        time.sleep(0.5)
        self.assertEqual(len(self.arrived()), before)       # no request, so no key, reached it

    def test_nobody_there(self):
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        with self.assertRaises(pos_link.NotReached):
            pos_link.https_request(f"https://127.0.0.1:{port}", "GET", "/v1/hello", timeout=5)
        with self.assertRaises(pos_link.NotReached):
            pos_link.https_request("not an address", "GET", "/v1/hello", timeout=5)

    def test_another_certificate_than_the_one_compared_gets_no_proof(self):
        # U-030: between the look and the proof another PC takes the register's
        # place.  From here that is a server whose certificate is not the one the
        # person compared, which is what this is.
        db = helpers.make_database(self.tmp, products=[])
        link = pos_link.PosLink(self.tmp, db.db_path)       # the real https_request
        seen = link.look(self.address)
        compared = ("1" if seen.fingerprint[0] == "0" else "0") + seen.fingerprint[1:]
        before = len(self.arrived())
        with self.assertRaises(pos_link.WrongCertificate) as refused:
            link.pair(self.address, CODE, compared)
        self.assertIn("Nothing was sent", str(refused.exception))
        time.sleep(0.5)
        self.assertEqual(len(self.arrived()), before)       # no request, so no proof, reached it
        self.assertEqual(self.register.pairing_code, CODE)
        self.assertFalse(link.paired)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, pos_link.LINK_FILE)))

    def test_pairing_and_a_print_over_real_https(self):
        db = helpers.make_database(self.tmp, products=[])
        link = pos_link.PosLink(self.tmp, db.db_path)       # the real https_request
        before = len(self.arrived())
        seen = link.look(self.address)
        self.assertEqual((seen.address, seen.fingerprint), (self.address, self.fingerprint))
        self.assertEqual(seen.shown, " ".join(self.fingerprint[i:i + 4] for i in (0, 4, 8, 12)))
        self.assertEqual(self.register.screen_says(), "Its certificate begins " + seen.shown + ".")
        looked = self.arrived()[before:]                    # all that the look sent
        self.assertEqual([(got["method"], got["path"], got["key"], got["body"]) for got in looked],
                         [("GET", "/v1/hello", None, "")])
        with self.assertRaises(pos_link.PosLinkError):
            link.pair(self.address, "00000000", seen.fingerprint)     # a wrong code
        self.assertFalse(link.paired)
        link.pair(self.address, CODE, seen.fingerprint)
        self.assertTrue(link.paired)
        with open(os.path.join(self.tmp, pos_link.LINK_FILE), encoding="utf-8") as f:
            kept = json.load(f)
        self.assertEqual((kept["fingerprint"], kept["key"]), (self.fingerprint, KEY))
        db.log_print({"product_name": "MATTAR PANEER", "barcode_number": "313200",
                      "label_type": "Barcode", "copies": 12, "print_date": "11/29/2026",
                      "date_line": "Best By : 12/9/2026", "source": "Print"})
        self.assertEqual(link.send_prints(), 1)
        self.assertEqual(self.register.prints[-1]["copies"], 12)
        self.assertEqual(link.waiting_count(), 0)
        self.assertTrue(link.refresh_prices(["313200"]))
        self.assertEqual(link.price_for("313200").cents, 699)
        self.assertTrue(link.refresh_dishes())
        self.assertEqual(link.dish_for("313200")["left"], 7)
        # the register gets a new certificate: nothing more is sent to it
        kept["fingerprint"] = "11" * 32
        with open(os.path.join(self.tmp, pos_link.LINK_FILE), "w", encoding="utf-8") as f:
            json.dump(kept, f)
        db.log_print({"product_name": "MATTAR PANEER", "barcode_number": "313200"})
        other = pos_link.PosLink(self.tmp, db.db_path)
        seen = len(self.arrived())
        self.assertEqual(other.send_prints(), 0)
        time.sleep(0.5)
        self.assertEqual(len(self.arrived()), seen)
        self.assertTrue(other.needs_pairing)
        self.assertEqual(other.waiting_count(), 1)


if __name__ == "__main__":
    unittest.main()
