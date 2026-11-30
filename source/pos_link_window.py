"""
pos_link_window.py — Settings → Link to the POS… (U-029, U-030).

Pairs this PC with the main register once (its address, and the 8-digit code
its screen shows for ten minutes), says whether the link is working, and can
remove it.  The rules are all in pos_link.py; this file is only the window.

Pairing takes two steps, with a person in between (U-030):
  1. Pair: this PC asks who is at the address.  Nothing made from the code is
     sent.  The window shows how the certificate that answered begins.
  2. The person compares that with the main register's own screen.  "They are
     the same": only now is the proof of the code sent, and only to the PC that
     shows that very certificate.  "They are different": pairing stops there.
"Pair again" goes the same way, every time.

Pairing is the one moment a person waits for the POS (a few seconds at most).
Printing never does.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

import pos_link

WRAP = 470
REFRESH_MS = 2000

HOW_TO = ("To pair: at the main register open Menu > Settings > Phones and devices > "
          "Pair the label PC. It shows its address and an 8-digit code for ten minutes. "
          "Type both here. At the top, that screen also says how the register's "
          "certificate begins (four groups of letters and digits). Note that too: this PC "
          "asks you to compare it before it pairs.")
ASKING = "Asking the main register…"
COMPARE_SEEN = "The PC that answered at {address} shows a certificate that begins:"
COMPARE_WHERE = ("Look at the main register: Menu > Settings > Phones and devices. "
                 "At the top it says “Its certificate begins” and then four groups like "
                 "these.")
COMPARE_QUESTION = "Are these the same?"
SAME = "They are the same"
DIFFERENT = "They are different"
NOT_SENT_YET = "Nothing has been sent yet. If they are different, do not go on."
STOPPED = ("Pairing was stopped. Nothing was sent. The address may be wrong, or something "
           "other than the main register answered. Check the address and try again.")
PAIRED = ("This PC is now linked to the POS.\n\n"
          "• Every label printed from now on is reported to the POS, which counts the "
          "dishes made. Labels printed before this moment are not sent.\n"
          "• For a product the POS knows, the POS's price is the one printed.\n"
          "• If the POS is off or cannot be reached, printing goes on as always and "
          "the prints are sent later.")
UNLINK_QUESTION = ("Remove the link to the POS?\n\n"
                   "Labels will no longer be reported to the POS, prices will be this "
                   "program's own again, and prints still waiting to be sent will not be "
                   "sent later.\n\nPrinting itself is not affected.")


class PosLinkDialog(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self._refresh_job = None
        self._looked = None             # (what answered, the code typed) while a person compares
        self.title("Link to the POS")
        self.resizable(False, False)
        self.transient(app.root)

        outer = ttk.Frame(self, padding=14)
        outer.pack(fill=tk.BOTH, expand=True)
        ttk.Label(outer, text="Link to the POS", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        self._status_var = tk.StringVar()
        ttk.Label(outer, textvariable=self._status_var, wraplength=WRAP,
                  justify=tk.LEFT).pack(anchor=tk.W, pady=(4, 10))

        # Step 1: the address and the code.
        self._form = ttk.Frame(outer)
        self._form.pack(fill=tk.X)
        ttk.Label(self._form, text=HOW_TO, foreground="gray", wraplength=WRAP,
                  justify=tk.LEFT).pack(anchor=tk.W)
        form = ttk.Frame(self._form)
        form.pack(fill=tk.X, pady=8)
        ttk.Label(form, text="Main register's address:").grid(row=0, column=0, sticky=tk.W, pady=3)
        self._address_var = tk.StringVar(value=app.pos.address)
        self._address_entry = ttk.Entry(form, textvariable=self._address_var, width=32)
        self._address_entry.grid(row=0, column=1, sticky=tk.W, padx=8, pady=3)
        ttk.Label(form, text="8-digit code:").grid(row=1, column=0, sticky=tk.W, pady=3)
        self._code_var = tk.StringVar()
        code_entry = ttk.Entry(form, textvariable=self._code_var, width=14)
        code_entry.grid(row=1, column=1, sticky=tk.W, padx=8, pady=3)
        for entry in (self._address_entry, code_entry):
            entry.bind("<Return>", lambda _e: self._pair())

        # Step 2, in place of step 1 while a person compares: how the certificate
        # that answered begins, and the two answers.  Neither button is the
        # default: Enter must never answer for the person.
        self._compare = ttk.Frame(outer)
        self._seen_var = tk.StringVar()
        ttk.Label(self._compare, textvariable=self._seen_var, wraplength=WRAP,
                  justify=tk.LEFT).pack(anchor=tk.W)
        self._digits_var = tk.StringVar()
        ttk.Label(self._compare, textvariable=self._digits_var,
                  font=("Consolas", 20, "bold")).pack(anchor=tk.W, pady=8)
        ttk.Label(self._compare, text=COMPARE_WHERE, wraplength=WRAP,
                  justify=tk.LEFT).pack(anchor=tk.W)
        ttk.Label(self._compare, text=COMPARE_QUESTION,
                  font=("Arial", 11, "bold")).pack(anchor=tk.W, pady=(10, 6))
        answers = ttk.Frame(self._compare)
        answers.pack(anchor=tk.W)
        self._same_btn = ttk.Button(answers, text=SAME, command=self._same)
        self._same_btn.pack(side=tk.LEFT)
        self._different_btn = ttk.Button(answers, text=DIFFERENT, command=self._different)
        self._different_btn.pack(side=tk.LEFT, padx=8)
        ttk.Label(self._compare, text=NOT_SENT_YET, foreground="gray", wraplength=WRAP,
                  justify=tk.LEFT).pack(anchor=tk.W, pady=(8, 0))

        self._message_var = tk.StringVar()
        self._message_label = ttk.Label(outer, textvariable=self._message_var,
                                        foreground="#b42318", wraplength=WRAP,
                                        justify=tk.LEFT)
        self._message_label.pack(anchor=tk.W)

        buttons = ttk.Frame(outer)
        buttons.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(buttons, text="Close", command=self.destroy).pack(side=tk.RIGHT)
        self._pair_btn = ttk.Button(buttons, text="Pair", style="Accent.TButton",
                                    command=self._pair)
        self._pair_btn.pack(side=tk.RIGHT, padx=6)
        self._unlink_btn = ttk.Button(buttons, text="Remove the link…", command=self._unlink)
        self._unlink_btn.pack(side=tk.LEFT)

        self.bind("<Escape>", lambda _e: self.destroy())
        self.refresh()
        self._refresh_job = self.after(REFRESH_MS, self._keep_fresh)
        self._address_entry.focus_set()

    def refresh(self):
        """Show the link as it is now (the background work changes it)."""
        try:
            paired = self.app.pos.paired
            self._status_var.set("\n".join(self.app.pos.status_lines()))
        except Exception as e:              # the window must open whatever the link's state
            paired = False
            self._status_var.set(f"The link's state could not be read ({e}).")
        self._pair_btn.config(text="Pair again" if paired else "Pair")
        self._unlink_btn.state(["!disabled"] if paired else ["disabled"])

    def _keep_fresh(self):
        self._refresh_job = None
        if not self.winfo_exists():
            return
        self.refresh()
        self._refresh_job = self.after(REFRESH_MS, self._keep_fresh)

    def destroy(self):
        try:
            if self._refresh_job is not None:
                self.after_cancel(self._refresh_job)
                self._refresh_job = None
        except Exception:
            pass
        super().destroy()

    # ── pairing: look, a person compares, and only then the proof ────────────

    def _pair(self):
        """Step 1.  Ask who is at the address and show how its certificate
        begins.  Nothing made from the code is sent: the link's look() is not
        even given the code."""
        if self._looked is not None:        # a question is open: only its two answers go on
            return
        self._message_var.set(ASKING)
        self.update_idletasks()
        try:
            address = pos_link.checked_address(self._address_var.get())
            code = pos_link.checked_code(self._code_var.get())
            seen = self.app.pos.look(address)
        except pos_link.PosLinkError as e:
            self._message_var.set(str(e))
            self.refresh()
            return
        except Exception as e:
            self._message_var.set(f"Pairing did not work: {e}")
            self.refresh()
            return
        self._looked = (seen, code)
        self._seen_var.set(COMPARE_SEEN.format(address=seen.address))
        self._digits_var.set(seen.shown)
        self._message_var.set("")
        self._form.pack_forget()
        self._compare.pack(fill=tk.X, before=self._message_label)
        self._pair_btn.state(["disabled"])
        self.focus_set()                    # off the boxes and off both answers
        self.refresh()

    def _end_compare(self):
        """Back to the address and the code; what was looked at is forgotten."""
        looked, self._looked = self._looked, None
        self._compare.pack_forget()
        self._form.pack(fill=tk.X, before=self._message_label)
        self._pair_btn.state(["!disabled"])
        return looked

    def _different(self):
        """The person says the digits are different: stop.  Nothing is sent."""
        if self._looked is None:
            return
        self._end_compare()
        self._message_var.set(STOPPED)
        self.refresh()

    def _same(self):
        """Step 2.  The person says the digits are the same: the proof is sent,
        and only to the PC that shows the very certificate that was compared."""
        if self._looked is None:
            return
        seen, code = self._end_compare()
        self._message_var.set(ASKING)
        self.update_idletasks()
        try:
            self.app.pos_pair(seen.address, code, seen.fingerprint)
        except pos_link.PosLinkError as e:
            self._message_var.set(str(e))
            self.refresh()
            return
        except Exception as e:
            self._message_var.set(f"Pairing did not work: {e}")
            self.refresh()
            return
        self._code_var.set("")
        self._message_var.set("")
        self._address_var.set(self.app.pos.address)
        self.refresh()
        messagebox.showinfo("Link to the POS", PAIRED, parent=self)

    def _unlink(self):
        if not self.app.pos.paired:
            return
        if not messagebox.askyesno("Link to the POS", UNLINK_QUESTION, icon="warning",
                                   default=messagebox.NO, parent=self):
            return
        try:
            self.app.pos_unlink()
            self._message_var.set("The link was removed.")
        except Exception as e:
            self._message_var.set(str(e))
        self.refresh()
