"""The link to the POS in the real window (U-029).

The main register is played by tests/pos_fake.py, put in place of the one
function that touches the network.  Skipped when AAOJEE_SKIP_GUI_TESTS=1.
"""

import json
import os
import unittest

import helpers
import pos_link
from pos_fake import ADDRESS, FINGERPRINT, KEY, FakeRegister, dish, item

GUJRATI_DAL = "03150009"         # 8-digit scan of 315000; this program's own price is 3.99
ALOO_MATTAR = "03143009"         # 314300; own price 4.99
CHANNA_DAL_COOKED = "03108006"   # 310800; not an item in the stand-in POS


@unittest.skipUnless(helpers.GUI_ENABLED, "window tests skipped (--quick)")
class PosGuiTestCase(helpers.TempDirTestCase):
    paired = True

    def setUp(self):
        super().setUp()
        self.register = FakeRegister()
        self.register.items = {"315000": item("GUJRATI DAL", 449),
                               "314300": item("ALOO MATTAR", 529)}
        self.register.dishes = [dish("315000", "GUJRATI DAL", left=7, take_out=3)]
        self.addCleanup(setattr, pos_link, "https_request", pos_link.https_request)
        pos_link.https_request = self.register
        if self.paired:                 # as left by a pairing on an earlier day
            self.register.pairing_code = None
            with open(self.link_file(), "w", encoding="utf-8") as f:
                json.dump({"address": ADDRESS, "fingerprint": FINGERPRINT, "key": KEY,
                           "name": "Kitchen label PC", "device": 3,
                           "paired_at": "2026-11-29 08:00:00", "send_after_id": 0}, f)
        self.h = helpers.GuiHarness(self.tmp)
        self.app = self.h.app
        self.settle()

    def tearDown(self):
        try:
            if self.app.pos is not None:
                self.app.pos.stop(wait=5)
        finally:
            self.h.close()
            super().tearDown()

    def link_file(self) -> str:
        return os.path.join(self.tmp, pos_link.LINK_FILE)

    def settle(self):
        """Let the background work finish, then let the window show it."""
        self.assertTrue(self.app.pos.wait_idle(15))
        self.app._pos_show_news()
        self.h.pump(300)                # the card is redrawn 200 ms after a change

    def newest(self) -> dict:
        return self.app.db.get_print_history()[0]


class TestWindowNotPaired(PosGuiTestCase):
    paired = False

    def test_nothing_of_the_link_shows_or_runs(self):
        app = self.app
        self.assertFalse(app.pos.paired)
        self.assertIsNone(app.pos._thread)
        self.assertIsNone(app._pos_look_job)
        self.assertEqual(app._reprint_check.winfo_manager(), "")       # the choice is not there
        self.h.open_barcode(GUJRATI_DAL)
        app._update_preview()
        self.assertIn("$3.99", app._card_details_var.get())
        self.assertNotIn("POS", app._card_details_var.get())
        self.assertNotIn("fridge", app._card_date_var.get())
        self.assertFalse(app._price_entry.instate(["readonly"]))
        self.assertEqual(app._pos_price_note.winfo_manager(), "")
        app._reprint_var.set(True)                                     # even if it were ticked
        app._print_label_type("Barcode")
        self.assertEqual(len(self.h.printed), 1)
        row = self.newest()
        self.assertEqual((row["price"], row["reprint"], row["sent_at"]), (3.99, 0, None))
        self.h.pump(300)
        self.assertEqual(self.register.calls, [])                      # not one request
        self.assertFalse(os.path.exists(self.link_file()))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, pos_link.CACHE_FILE)))

    def test_pairing_and_removing_the_link_in_the_window(self):
        app = self.app
        self.h.open_barcode(GUJRATI_DAL)
        app._print_label_type("Barcode")                               # printed before pairing
        app._open_pos_link()
        self.h.pump()
        window = app._pos_link_window
        self.assertIn("not linked", window._status_var.get())
        window._address_var.set("192.0.2.10")
        window._code_var.set("0000 0000")                              # not the code on the register
        window._pair()
        self.assertEqual(window._digits_var.get(), "0123 4567 89ab cdef")
        window._same_btn.invoke()                                      # "They are the same"
        self.assertFalse(app.pos.paired)
        self.assertIn("code is not right", window._message_var.get())
        self.assertEqual(app._reprint_check.winfo_manager(), "")
        window._code_var.set("1234 5678")
        window._pair()
        self.assertFalse(app.pos.paired)                               # not before the answer
        window._same_btn.invoke()
        self.assertTrue(app.pos.paired)
        self.assertEqual(self.h.messages[-1][:2], ("showinfo", "Link to the POS"))
        self.assertIn("Linked to the main register at https://192.0.2.10:8443",
                      window._status_var.get())
        self.settle()
        self.assertEqual(app._reprint_check.winfo_manager(), "pack")
        self.assertEqual(app._price_var.get(), "4.49")                 # the open product: the POS's price
        self.assertTrue(app._price_entry.instate(["readonly"]))
        self.assertEqual(self.register.prints, [])                     # the earlier print is not sent
        app._print_label_type("Barcode")
        self.settle()
        self.assertEqual([p["id"] for p in self.register.prints], [self.newest()["id"]])

        self.h.answers[:] = [False]                                    # "Remove the link?"  No
        window._unlink()
        self.assertTrue(app.pos.paired)
        self.h.answers[:] = [True]
        window._unlink()
        self.h.pump(300)
        self.assertFalse(app.pos.paired)
        self.assertFalse(os.path.exists(self.link_file()))
        self.assertEqual(app._price_var.get(), "3.99")                 # its own price again
        self.assertFalse(app._price_entry.instate(["readonly"]))
        self.assertFalse(app._is_dirty())
        self.assertEqual(app._reprint_check.winfo_manager(), "")
        asked = len(self.register.calls)
        app._print_label_type("Barcode")
        self.h.pump(300)
        self.assertEqual(len(self.register.calls), asked)              # silent again
        window.destroy()

    # ── U-030: a person compares the certificate before the proof is sent ────

    def open_link_window(self):
        self.app._open_pos_link()
        self.h.pump()
        return self.app._pos_link_window

    def test_they_are_different_stops_pairing_and_nothing_is_sent(self):
        app = self.app
        window = self.open_link_window()
        self.assertEqual(window._compare.winfo_manager(), "")          # nothing to compare yet
        self.assertEqual(window._form.winfo_manager(), "pack")
        window._address_var.set("192.0.2.10")
        window._code_var.set("1234 5678")
        window._pair()
        self.h.pump()
        # The question is on the screen, written as the register's own screen writes it ...
        self.assertEqual(window._compare.winfo_manager(), "pack")
        self.assertEqual(window._form.winfo_manager(), "")
        self.assertEqual(window._digits_var.get(), "0123 4567 89ab cdef")
        self.assertEqual(self.register.screen_says(),
                         "Its certificate begins " + window._digits_var.get() + ".")
        self.assertIn("https://192.0.2.10:8443", window._seen_var.get())
        self.assertEqual(window._same_btn.cget("text"), "They are the same")
        self.assertEqual(window._different_btn.cget("text"), "They are different")
        self.assertTrue(window._pair_btn.instate(["disabled"]))
        self.assertEqual(window._message_var.get(), "")
        # ... and all that has left this PC is the first question.
        self.assertEqual(self.register.calls, [("GET", "/v1/hello", None, None, None)])
        window._pair()                                                 # Enter again answers nothing
        self.assertEqual(len(self.register.calls), 1)
        self.assertEqual(window._compare.winfo_manager(), "pack")

        window._different_btn.invoke()                                 # "They are different"
        self.h.pump()
        self.assertEqual(self.register.calls, [("GET", "/v1/hello", None, None, None)])
        self.assertEqual(self.register.pairing_code, "12345678")       # the code was never tried
        self.assertFalse(app.pos.paired)
        self.assertFalse(os.path.exists(self.link_file()))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, pos_link.CACHE_FILE)))
        self.assertIn("Pairing was stopped", window._message_var.get())
        self.assertIn("Nothing was sent", window._message_var.get())
        self.assertIn("Check the address and try again", window._message_var.get())
        self.assertIn("not linked", window._status_var.get())
        self.assertEqual(window._compare.winfo_manager(), "")          # back to the address and the code
        self.assertEqual(window._form.winfo_manager(), "pack")
        self.assertFalse(window._pair_btn.instate(["disabled"]))
        self.assertEqual(window._pair_btn.cget("text"), "Pair")
        self.assertEqual(app._reprint_check.winfo_manager(), "")
        self.assertEqual(self.h.messages, [])                          # nobody was told "linked"
        window._same_btn.invoke()                                      # the question is over:
        window._different_btn.invoke()                                 # a late click does nothing
        self.assertEqual(len(self.register.calls), 1)
        self.assertFalse(app.pos.paired)
        window.destroy()

    def test_they_are_the_same_sends_the_proof_only_then(self):
        app = self.app
        window = self.open_link_window()
        window._address_var.set("192.0.2.10")
        window._code_var.set("1234 5678")
        window._pair()
        self.h.pump()
        self.assertEqual(self.register.paths(), ["/v1/hello"])
        self.assertFalse(app.pos.paired)
        self.assertFalse(os.path.exists(self.link_file()))
        window._same_btn.invoke()                                      # "They are the same"
        self.assertTrue(app.pos.paired)
        pair = self.register.calls[1]
        self.assertEqual(pair[:2], ("POST", "/v1/pair"))
        self.assertEqual(pair[3:], (None, FINGERPRINT))                # only to that certificate
        with open(self.link_file(), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["fingerprint"], FINGERPRINT)
        self.assertEqual(self.h.messages[-1][:2], ("showinfo", "Link to the POS"))
        self.assertEqual(window._compare.winfo_manager(), "")
        self.assertEqual(window._form.winfo_manager(), "pack")
        self.assertEqual(window._code_var.get(), "")
        self.assertEqual(window._message_var.get(), "")
        self.assertEqual(window._pair_btn.cget("text"), "Pair again")
        self.assertFalse(window._pair_btn.instate(["disabled"]))
        self.settle()
        window.destroy()

    def test_another_certificate_after_the_answer_gets_no_proof(self):
        app = self.app
        window = self.open_link_window()
        window._address_var.set("192.0.2.10")
        window._code_var.set("1234 5678")
        window._pair()
        self.h.pump()
        self.register.fingerprint = "ff" * 32                          # another PC answers now
        window._same_btn.invoke()
        self.assertIn("did not show the certificate you compared", window._message_var.get())
        self.assertIn("Nothing was sent", window._message_var.get())
        self.assertEqual(self.register.paths(), ["/v1/hello"])         # no proof reached it
        self.assertEqual(self.register.pairing_code, "12345678")
        self.assertFalse(app.pos.paired)
        self.assertFalse(os.path.exists(self.link_file()))
        self.assertEqual(self.h.messages, [])
        self.assertEqual(window._form.winfo_manager(), "pack")         # ready to try again
        window.destroy()

    def test_bad_typing_or_nobody_there_asks_no_question(self):
        window = self.open_link_window()
        window._address_var.set("192.0.2.10")
        window._code_var.set("1234")                                   # not eight digits
        window._pair()
        self.assertIn("8-digit code", window._message_var.get())
        self.assertEqual(self.register.calls, [])                      # refused before anyone is asked
        self.assertEqual(window._compare.winfo_manager(), "")
        window._code_var.set("1234 5678")
        self.register.down = True
        window._pair()
        self.assertIn("No main register answered", window._message_var.get())
        self.assertEqual(window._compare.winfo_manager(), "")
        self.assertEqual(window._form.winfo_manager(), "pack")
        self.assertFalse(window._pair_btn.instate(["disabled"]))
        self.assertFalse(self.app.pos.paired)
        window.destroy()


class TestWindowPaired(PosGuiTestCase):
    def test_pair_again_asks_the_same_question(self):
        app = self.app
        with open(self.link_file(), "rb") as f:
            kept = f.read()
        app._open_pos_link()
        self.h.pump()
        window = app._pos_link_window
        self.assertEqual(window._pair_btn.cget("text"), "Pair again")
        self.assertEqual(window._address_var.get(), ADDRESS)
        self.register.pairing_code = "22223333"                        # pairing was started at the register
        window._code_var.set("2222 3333")
        window._pair()
        self.h.pump()
        # the certificate is the one kept from the earlier pairing: it is compared all the same
        self.assertEqual(window._compare.winfo_manager(), "pack")
        self.assertEqual(window._digits_var.get(), "0123 4567 89ab cdef")
        self.assertNotIn("/v1/pair", [call[1] for call in self.register.calls])
        self.assertIn(("GET", "/v1/hello", None, None, None), self.register.calls)   # asked without the key
        window._different_btn.invoke()
        self.h.pump()
        self.assertNotIn("/v1/pair", [call[1] for call in self.register.calls])
        with open(self.link_file(), "rb") as f:
            self.assertEqual(f.read(), kept)                           # the link is as it was
        self.assertTrue(app.pos.paired)
        self.assertEqual(self.register.pairing_code, "22223333")
        self.assertIn("Nothing was sent", window._message_var.get())
        self.assertEqual(window._pair_btn.cget("text"), "Pair again")
        window._pair()
        window._same_btn.invoke()
        pairs = [call for call in self.register.calls if call[1] == "/v1/pair"]
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0][3:], (None, FINGERPRINT))
        self.assertIsNone(self.register.pairing_code)                  # the register took the code
        self.assertTrue(app.pos.paired)
        self.assertEqual(self.h.messages[-1][:2], ("showinfo", "Link to the POS"))
        self.settle()
        window.destroy()

    def test_the_pos_price_is_shown_printed_and_recorded(self):
        app = self.app
        self.assertEqual(app._reprint_check.winfo_manager(), "pack")
        self.h.open_barcode(GUJRATI_DAL)
        self.settle()
        self.assertEqual(app._price_var.get(), "4.49")
        self.assertTrue(app._price_entry.instate(["readonly"]))
        self.assertIn("comes from the POS", app._pos_price_note_var.get())
        self.assertFalse(app._is_dirty())                              # not an unsaved change
        app._update_preview()
        self.assertIn("$4.49  (POS price)", app._card_details_var.get())
        shown = app._tree.item(app._tree.selection()[0], "values")
        self.assertEqual(float(shown[3]), 4.49)                        # the list shows it too
        app._qty_var.set("12")
        app._print_label_type("Barcode")
        self.assertEqual(self.h.printed[-1][3], 12)
        row = self.newest()
        self.assertEqual((row["price"], row["reprint"]), (4.49, 0))
        self.settle()
        sent = self.register.prints[-1]
        self.assertEqual((sent["id"], sent["code"], sent["name"], sent["copies"],
                          sent["labelType"], sent["source"], sent["reprint"]),
                         (row["id"], "315000", "GUJRATI DAL", 12, "Barcode", "Print", False))
        self.assertTrue(sent["dateLine"].startswith("Best By : "))
        self.assertEqual(sent["printDate"], app.print_date_text())
        self.assertIsNotNone(self.newest()["sent_at"])
        # the product's own price was never touched
        self.assertEqual(app.db.get_barcode_conflict("315000")["price"], 3.99)

    def test_a_product_the_pos_does_not_know_is_as_before(self):
        app = self.app
        self.h.open_barcode(CHANNA_DAL_COOKED)
        self.settle()
        self.assertEqual(app.db.get_barcode_conflict("310800")["price"], 3.99)
        self.assertEqual(app._price_var.get(), "3.99")
        self.assertFalse(app._price_entry.instate(["readonly"]))
        app._update_preview()
        self.assertNotIn("POS", app._card_details_var.get())

    def test_another_product_at_the_code_keeps_its_own_price(self):
        # U-031: at GUJRATI DAL's code the POS has another product altogether
        app = self.app
        self.register.items["315000"] = item("DEEP TANDOORI NAAN", 4800, size="")
        app.pos.run_jobs({"prices"})
        app._pos_show_news()
        self.h.open_barcode(GUJRATI_DAL)
        self.settle()
        self.assertEqual(app._price_var.get(), "3.99")                 # its own price
        self.assertFalse(app._price_entry.instate(["readonly"]))
        self.assertEqual(app._pos_price_note.winfo_manager(), "pack")
        self.assertIn("The POS has another product at this code: DEEP TANDOORI NAAN, 48.00.",
                      app._pos_price_note_var.get())
        self.assertIn("own price is printed", app._pos_price_note_var.get())
        self.assertFalse(app._is_dirty())
        app._update_preview()
        self.assertIn("$3.99  (own price: the POS has another product at this code)",
                      app._card_details_var.get())
        shown = app._tree.item(app._tree.selection()[0], "values")
        self.assertEqual(float(shown[3]), 3.99)                        # the list shows its own too
        app._print_label_type("Barcode")
        self.assertEqual(self.newest()["price"], 3.99)
        self.assertEqual(app._price_var.get(), "3.99")
        self.settle()                                                  # the print has gone to the POS

        # put right at the POS (the item there is GUJRATI DAL again): its price is taken
        self.register.items["315000"] = item("GUJRATI DAL", 449)
        app.pos.run_jobs({"prices"})
        app._pos_show_news()
        self.assertEqual(app._price_var.get(), "4.49")
        self.assertTrue(app._price_entry.instate(["readonly"]))
        self.assertIn("comes from the POS", app._pos_price_note_var.get())
        self.assertFalse(app._is_dirty())

        # and when the POS's item becomes another product while this one is open
        self.register.items["315000"] = item("GUJRATI DAL", 1599, size="5 LB")
        app.pos.run_jobs({"prices"})
        app._pos_show_news()
        self.assertEqual(app._price_var.get(), "15.99")                # no size here to compare: the same product
        self.register.items["315000"] = item("PAKORA", 1090, size="")
        app.pos.run_jobs({"prices"})
        app._pos_show_news()
        self.assertEqual(app._price_var.get(), "3.99")                 # back to its own
        self.assertFalse(app._price_entry.instate(["readonly"]))
        self.assertIn("PAKORA, 10.90", app._pos_price_note_var.get())
        self.assertFalse(app._is_dirty())

    def test_a_price_changed_at_the_pos_reaches_the_open_product(self):
        app = self.app
        self.h.open_barcode(GUJRATI_DAL)
        self.settle()
        self.register.items["315000"] = item("GUJRATI DAL", 479)
        app.pos.run_jobs({"prices"})                                   # the next round with the POS
        app._pos_show_news()
        self.assertEqual(app._price_var.get(), "4.79")
        self.assertFalse(app._is_dirty())
        app._print_label_type("Barcode")
        self.assertEqual(self.newest()["price"], 4.79)

    def test_pos_out_of_reach_printing_goes_on_with_the_last_price(self):
        app = self.app
        self.h.open_barcode(GUJRATI_DAL)
        self.settle()
        app._update_preview()
        self.assertIn("In the fridge: 7 left · take out today: 3", app._card_date_var.get())
        self.assertTrue(app._card_date_var.get().startswith("Best By : "))

        self.register.down = True                                      # the POS is switched off
        app.pos.run_jobs({"dishes"})
        app._pos_show_news()
        app._update_preview()
        self.assertNotIn("fridge", app._card_date_var.get())           # nothing shown
        self.assertIn("last POS price", app._card_details_var.get())   # and it says so
        self.assertIn("cannot be reached", app._pos_price_note_var.get())
        self.assertEqual(app._price_var.get(), "4.49")
        app._qty_var.set("5")
        app._print_label_type("Barcode")                               # printing goes on
        self.assertEqual(self.h.printed[-1][3], 5)
        self.assertEqual(self.h.messages, [])                          # and says nothing about the POS
        self.settle()
        row = self.newest()
        self.assertEqual((row["price"], row["sent_at"]), (4.49, None)) # waiting

        self.register.down = False                                     # back again
        app.pos.run_jobs({"prints"})
        self.assertIsNotNone(self.newest()["sent_at"])
        self.assertEqual(self.register.prints[-1]["copies"], 5)

    def test_print_again_is_recorded_and_never_left_on(self):
        app = self.app
        self.h.open_barcode(GUJRATI_DAL)
        self.settle()
        app._reprint_var.set(True)
        app._print_label_type("Barcode")
        self.assertFalse(app._reprint_var.get())                       # for one print only
        self.assertIn("Printed again", app._status_var.get())
        self.assertEqual(self.newest()["reprint"], 1)
        app._print_label_type("Barcode")
        self.assertEqual(self.newest()["reprint"], 0)
        self.settle()
        self.assertEqual([p["reprint"] for p in self.register.prints], [True, False])
        self.assertEqual(len(self.register.taken), 1)                  # only the second one counts
        app._reprint_var.set(True)
        self.h.open_barcode(ALOO_MATTAR)                               # another product opened
        self.assertFalse(app._reprint_var.get())

    def test_queue_prints_the_pos_price_and_is_never_a_reprint(self):
        app = self.app
        self.h.open_barcode(GUJRATI_DAL)
        self.settle()
        app._reprint_var.set(True)
        app.print_queue.add(app._current_id, "Barcode", 2)
        app._open_print_queue()
        self.h.pump()
        self.h.answers[:] = [True]                                     # "Print 2 labels?"
        app._queue_window._print_all()
        row = self.newest()
        self.assertEqual((row["source"], row["price"], row["copies"], row["reprint"]),
                         ("Queue", 4.49, 2, 0))
        self.settle()
        self.assertIsNotNone(self.newest()["sent_at"])

    def test_saving_keeps_the_products_own_price(self):
        app = self.app
        self.h.open_barcode(ALOO_MATTAR)
        self.settle()
        self.assertEqual(app._price_var.get(), "5.29")
        self.assertTrue(app._set_mode("edit"))
        app._notes_var.set("checked")
        self.assertTrue(app._on_save())
        saved = app.db.get_barcode_conflict("314300")
        self.assertEqual((saved["notes"], saved["price"]), ("checked", 4.99))
        self.assertEqual(app._price_var.get(), "5.29")                 # still the POS's price shown
        self.assertTrue(app._price_entry.instate(["readonly"]))
        self.assertFalse(app._is_dirty())
        app._on_new()                                                  # a new product: its own price box
        self.assertFalse(app._price_entry.instate(["readonly"]))


if __name__ == "__main__":
    unittest.main()
