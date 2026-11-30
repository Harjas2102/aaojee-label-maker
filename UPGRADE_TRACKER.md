# Aaojee Label Maker — Upgrade Tracker

A running log of every upgrade made to the program: what changed, where in the code, how it
was tested, and how to turn it off or undo it. If something misbehaves after an update, start
here.

**How to use this file**

- Every upgrade gets an ID (`U-001`, `U-002`, …). Add new ones at the bottom of the
  [Upgrade log](#upgrade-log) and add a row to the [Index](#index).
- **From U-014 on, the project is in Git** (see `DEVELOPING.md`). Each upgrade is one or more
  commits, and the commit IDs are listed with the entry. `git show <id>` shows exactly what
  changed, and `git revert <id>` undoes it.
- Before U-014, changes were protected by copying `source/` into `upgrade_snapshots/`.
  Those folders are kept on disk (not in Git).
- Code changes only reach the store after rebuilding with `build.bat` or
  `update_and_build.bat` (close the program first).

---

## Index

| ID    | Date       | Upgrade                                   | Status              | Turn off / undo |
|-------|------------|-------------------------------------------|---------------------|-----------------|
| U-001 | 2026-09-17 | Scan a label to find a product            | Done, not yet built | Restore snapshot |
| U-002 | 2026-09-17 | Print queue (batch printing)              | Done, not yet built | Don't use it; or restore snapshot |
| U-003 | 2026-09-17 | Manager PIN lock                          | Done, not yet built | Settings → Remove Manager PIN |
| U-004 | 2026-09-17 | Unsaved-changes warning                   | Done, not yet built | Restore snapshot |
| U-005 | 2026-09-17 | Sharper barcodes (print at printer's DPI) | Done, not yet built | Settings → untick "Print at the printer's own resolution" |
| U-006 | 2026-09-17 | Product data cleanup (6 parts)            | Ready: re-run on the store's database (U-020), live once installed | `cleanup.py --undo` (see U-006) |
| U-007 | 2026-09-17 | Allergens "Contains:" line                | Done, not yet built | Leave the Allergens field blank |
| U-008 | 2026-09-17 | Net weight line                           | Done, not yet built | Leave the Net Wt field blank |
| U-009 | 2026-09-17 | Print history                             | Done, not yet built | Restore snapshot (history is only recorded) |
| U-010 | 2026-09-17 | Duplicate as new size                     | Done, not yet built | Don't use it; or restore snapshot |
| U-011 | 2026-09-17 | Price tools (change many / export)        | Done, not yet built | "Undo Last Change"; or restore snapshot |
| U-012 | 2026-09-17 | Trash (undo delete)                       | Done, not yet built | Restore snapshot (see U-012 note) |
| U-013 | 2026-09-17 | Better product list (price, sort, categories) | Code: not yet built · Categories data: ready (U-020) | `assign_categories.py --undo`; or restore snapshot |
| —     | 2026-09-17 | Database schema v2 (for U-007–U-013)      | Ready (applied with U-013 data, U-020) | See [Schema v2](#schema-v2-2026-09-17) |
| U-014 | 2026-09-17 | Two screens: Print Labels / Edit Products | Done, not yet built | `git revert` the UI commit, or restore snapshot |
| U-015 | 2026-09-17 | Bigger, resizing preview                  | Done, not yet built | (part of the UI commit) |
| U-016 | 2026-09-17 | Windows 11 look (sv-ttk theme)            | Done, not yet built | Uninstall `sv-ttk` and rebuild: the program falls back to the old theme |
| U-017 | 2026-09-17 | Keyboard printing flow                    | Done, not yet built | (part of the UI commit) |
| U-018 | 2026-09-17 | Git version control + GitHub sync         | **Live** — private repo github.com/Harjas2102/aaojee-label-maker | — |
| U-019 | 2026-09-17 | Automated tests on every change           | **Live** (hook on; GitHub runs tests + builds the .exe on every push) | `git config --unset core.hooksPath` turns the hook off |
| U-020 | 2026-09-17 | U-006 / U-013 re-run on the store's database | Done: `september_store_copy/READY_FOR_STORE/products.db`, not yet installed | Put back the store's original file (see U-020) |
| U-021 | 2026-09-17 | Make Aaojee labels scan in Square         | Test passed (GTIN); update file built 2026-09-22, not yet imported | Re-import `square_export_before_U-021.xlsx` rows (see U-021) |
| U-022 | 2026-09-22 | Print Date always goes back to today      | Done, not yet built | `git revert` the U-022 commit |
| U-023 | 2026-11-11 | **Allergen law (NY AML § 199-g)**: CONTAINS line on every product with ingredients | **Live**: data in the store database 2026-11-11 13:40; code in the `.exe` installed 2026-11-11 14:42 (GitHub build of `f5a2119`) | Data: `apply_allergens.py --undo`; code: `git revert` (not advised: the law requires the line) |
| U-024 | 2026-11-11 | Owner's ingredient corrections (canola oil, hing with wheat shown, butter / ghee / egg noodles named, recipe fixes) | Data: **Live** (store database, 2026-11-11) | `apply_ingredient_fixes.py --undo` |
| U-025 | 2026-11-11 | Sauces / pani puri masala written out from their packages; Golgappa water; Sooji Halwa order; label spacing capped at 2.5 | **Live**: data 2026-11-11; spacing cap in the `.exe` installed 2026-11-11 14:42 | `apply_bought_in_ingredients.py --undo` |
| U-026 | 2026-11-11 | Barcode label: the date no longer runs into the barcode ("Best By :" over the date) | **Live**: `.exe` installed 2026-11-11 15:11 (GitHub build of `401bd8b`) | `git revert` the U-026 commit |
| U-027 | 2026-11-11 | Main label follows the label roll (3-inch roll → Enter / queue print Combined) | **Live**: `.exe` installed 2026-11-11 16:26 (GitHub build of `3443477`); the store's Settings were on the 2.25 × 3.00 roll by 2026-11-17 | Settings → Label roll → 2.25 × 1.25 |
| U-028 | 2026-11-17 | Sideways label for 16 oz containers: 3.00 wide × 2.25 tall on the same 3-inch roll | **Installed**: `.exe` installed 2026-11-17 (GitHub build of `59306f7`); Settings still on "upright", sideways not yet printed or scanned | Settings → Label roll → 2.25 × 3.00 roll, upright |
| U-029 | 2026-11-29 | Link to the store's own POS: prints reported, prices from the POS, the fridge on the card, "Print again (do not count)" | **Installed and paired**: `.exe` installed 2026-11-30 (GitHub build of `f22c81d`); paired by the owner that night, the first two prints were sent. Where a price differs the POS wins (decided 2026-11-29; 103 products). Still open: 40 dormant codes that mean another product in the POS (see "Installed" under U-030) | Never paired = off. Paired: Settings → Link to the POS… → Remove the link |
| —     | 2026-11-29 | Database schema v3 (for U-029)            | With U-029: the store's database is v3 since 2026-11-30 | See U-029, "Database" |
| U-030 | 2026-11-29 | Pairing with the POS: a person compares the register's certificate before anything made from the code is sent | With U-029: **installed** 2026-11-30; the owner paired through the new screen that night | `git revert` the U-030 commit (not advised: see U-030, "Why") |
| U-031 | 2026-11-30 | The POS's price is not used when the POS has plainly another product at the code (another name, or the same name in another size): the product keeps its own price and the screen says what the POS has | **Branch `other-product-guard` only**: not merged, not installed. Asked for by the owner on 2026-11-30 ("yes to the guard") | `git revert` the U-031 commit |

"Not yet built" means the source is changed but `AaojeeLabels.exe` hasn't been rebuilt with it.
Update the status to **Live** once the new build is in use at the store.

---

## Before this tracker (history)

Changes made earlier, all on 2026-09-17, are described in detail in
`Aaojee_Label_Maker_Handoff.md` §17 "Maintenance log". In short:

1. **Bug-fix sweep (no visible changes):**
   - Font sizes 6–8 crashed label rendering.
   - Search wiped unsaved edits.
   - A bad price silently erased the stored price.
   - The importer missed the real `barcodeNo` column.
   - Backups could miss changes still in the SQLite `-wal` file.
   - Restore accepted any file.
   - Settings are now saved atomically.
   - Printing was optimized.
2. **Approved follow-ups:**
   - Print Date rolls over at midnight.
   - Printing refuses an invalid date or barcode.
   - The Bold checkbox works.
   - A missing Arial Narrow now falls back to Arial instead of a tiny default font.
   - `USER_GUIDE.txt` was rewritten.
   - Clutter files were removed.
3. **`build.bat` fixed:**
   - It had Mac (LF) line endings, so Windows misread it and the window just closed. It is now
     CRLF.
   - It calls `python -m PyInstaller` because `pyinstaller` wasn't on PATH.
   - It deletes the old exe before building so a failed build can't report "SUCCESS".
   - **`build.bat` must keep CRLF line endings.**

---

## Upgrade log

### U-001 — Scan a label to find a product

**What it does.** With the cursor in the Search box, scanning any printed label (or typing a
barcode and pressing Enter) opens that product. The search text stays selected so the next scan
replaces it. Enter also opens the only match of a typed name. Esc clears Search, and Ctrl+F jumps
to it. Typing digits also filters the list by barcode number.

**Why.** Reprinting from an existing label no longer means reading the name and searching for it.

**How it works.**
- Scanners can send a UPC-E label in several forms. `scanned_code_to_data6()` accepts all of them
  and verifies check digits, so a mis-scan never matches:
  - 6 digits: `310800`
  - 7 digits: `0310800` or `3108006`
  - 8 digits: `03108006`
  - 12-digit UPC-A: `031000000806`
  - 13-digit EAN: `0031000000806`
- If the scanned product is hidden by the "Show:" filter, the filter switches to All Items.
- An unknown barcode beeps and shows "No product has barcode …" in the item count line.

**Files changed.**
| File | Change |
|------|--------|
| `source/barcode_engine.py` | New `scanned_code_to_data6()`, `_upca_to_upce_data()` |
| `source/database.py` | `search_products(query, barcodes)` also matches barcode numbers, exact matches first; new `get_products_by_barcode()` |
| `source/app_window.py` | Search box binds Return/KP_Enter/Escape; new `_on_search_enter()`, `_focus_search()`, `_select_product_in_tree()`; Ctrl+F binding; `_refresh_product_list()` passes decoded codes |

**Tested.**
- All 1,000,000 possible 6-digit numbers resolve correctly from all six scanner formats.
- Wrong check digits are rejected.
- Name search still returns the same results ("channa" → 11 items, as in the screenshot).
- GUI tests: 8-digit and 12-digit scans open the right product, a scan through a filter works,
  an unknown code is reported, and Enter opens a single name match.

**Not tested / limits.**
- No physical scanner was available. Most USB scanners type like a keyboard and press Enter.
  If a scanner doesn't send Enter, the list still filters to the product but it won't open by
  itself; click it, or turn on the scanner's "Enter suffix" setting.
- Scanning only works while the cursor is in the Search box. A scan while typing in another field
  types into that field.

**Undo.** Restore the three files above from the snapshot (see [Rolling back](#rolling-back)).

---

### U-002 — Print queue (batch printing)

**What it does.**
- **"+ Add to Print Queue"** (right column) adds the open product with the current Quantity.
  - Products with ingredients default to "Barcode + Ingredients"; others to "Barcode".
  - Adding the same product and label choice again adds to its quantity.
- **"Print Queue (N)"** opens a window where you can:
  - change a row's quantity or label choice (Barcode / Ingredients / Barcode + Ingredients, plus
    Combined when the Combined button is enabled in Settings);
  - remove a row, or Clear All;
  - **Print All**, which shows a confirmation with the total label count, printer and print date.
- The queue is saved in `print_queue.json` and kept until Clear All, so a daily batch can be
  reused. A "Last printed" time is recorded per row.

**Why.** The morning batch was search, set quantity and print, once per dish.

**Behavior details.**
- **What it prints:** products as saved in the database, with the Print Date and Show / Hide
  checkboxes from the main window at the moment you click Print All.
- **Unsaved edits:** adding a product with unsaved edits asks to save first. A never-saved new
  product can't be queued.
- **Checks before printing:** the same checks as single prints. An invalid Print Date or an
  invalid stored barcode blocks the whole batch.
- **Skipped labels:**
  - The ingredient label is skipped, with a note in the confirmation, for products with no
    ingredients.
  - Deleted products are skipped and marked "(deleted product — will be skipped)".
- **Printer errors:** if the printer fails partway, printing stops and a message lists what was
  already sent.

**Files changed.**
| File | Change |
|------|--------|
| `source/print_queue.py` | **New.** `PrintQueue` (load/save JSON), `PrintQueueWindow`, `LABEL_CHOICES`, `default_choice()` |
| `source/app_window.py` | Queue buttons in `_build_print_actions()`; `_on_add_to_queue()`, `_open_print_queue()`, `on_print_queue_changed()`, `print_queue_items()`, `print_date_text()`; printing refactored into `_resolve_printer()` + `_print_product()` (shared by single, test and queue prints) |

**New data file.** `print_queue.json` in the program folder, next to `products.db`. It is safe
to delete, which just empties the queue. It is included in the "moving to a new PC" list in
`USER_GUIDE.txt`.

**Tested (GUI, fake printer).**
- Default label choices and merging repeated adds.
- The count on the main button.
- Persisting to disk, including edits made in the window.
- Cancel at the confirmation prints nothing.
- The confirmation shows the right totals (72 labels / 2 products) and the skipped ingredient
  note.
- Print All sends the right label types, sizes and copies.
- Invalid date blocks the batch.
- Mid-batch printer failure reports progress.
- Deleted product is skipped.
- Clear All.

**Not tested.** A real multi-product batch on the Zebra/TSC. Try a small batch first (2 products,
qty 1).

**Undo.** Just don't use it. Nothing changes unless someone clicks the queue buttons. To remove it
completely, restore the snapshot.

---

### U-003 — Manager PIN lock

**What it does.** Off until a manager sets a PIN (Settings → Set / Change Manager PIN…, at least
4 characters).
- **Once set, these ask for the PIN:**
  - Settings… and Font Settings…
  - Reset to Default Layout
  - Spacing and Side Margin (greyed out while locked, with an "Unlock…" / "Lock" button)
  - Delete
  - Restore from Backup and Import
  - Changing or removing the PIN
- **These stay open to everyone:** printing, the print queue, searching, and adding or editing
  products.
- **Unlock timing:** a correct PIN unlocks for 5 minutes, extended by each protected action.
  Settings → Lock Now locks immediately.

**Why.** Prevents accidental changes like the Font Settings mistake on 2026-09-17, when the name
font size was changed to 35 by accident.

**Storage.** `settings.json` → `"manager_pin_hash"`: a salted PBKDF2-SHA256 hash, never the PIN
itself. `""` means no PIN.

**Forgot the PIN.**
1. Close the program.
2. Open `settings.json` in Notepad.
3. Delete the `"manager_pin_hash": "…",` line, or set it to `""`.
4. Save and restart.

**Files changed.**
| File | Change |
|------|--------|
| `source/manager_lock.py` | **New.** `hash_pin()`, `verify_pin()`, `ManagerLock` (`require()`, `set_pin_interactive()`, `remove_pin_interactive()`, `lock()`), constants `UNLOCK_MINUTES = 5`, `MIN_PIN_LENGTH = 4` |
| `source/app_window.py` | `self.lock`; PIN checks in `_open_settings()`, `_open_font_settings()`, `_reset_fonts()`, `_on_delete()`, `_on_restore()`, `_on_import_mdb()`; Settings-menu items; `_refresh_lock_ui()`, `_schedule_lock_refresh()` (every 5 s), `_on_layout_lock_btn()` |
| `source/settings_manager.py` | Default `"manager_pin_hash": ""` |

**Tested (GUI).**
- A short PIN is rejected.
- The PIN is stored only as a hash.
- The lock button appears only when a PIN is set.
- Lock Now greys out Spacing and Side Margin.
- Cancel and a wrong PIN both block Settings; the right PIN opens it and stays unlocked for the
  next action.
- Delete, Restore, Import and Reset Layout all ask for the PIN.
- The unlock expires.
- The PIN can be removed.

**Undo.** Settings → Remove Manager PIN… Everything then behaves exactly as before.

---

### U-004 — Unsaved-changes warning

**What it does.** If the form has changes that weren't saved, the program asks
"Save them before …?" when you:
- open another product (click, arrow keys or scan);
- double-click to reload the same product;
- click + New;
- restore a backup;
- close the program (the X button or File → Exit).

The answers are **Yes** = save first, **No** = discard, **Cancel** = stay on the edited product
(the list highlight goes back to it). If Yes fails validation (e.g. a bad price), you stay on the
product with the red message.

**Why.** Edits used to disappear silently when a cashier clicked another product before saving.

**How it works.**
- `_take_clean_snapshot()` records the form fields when a product is loaded, saved, or cleared,
  and after + New fills in its barcode.
- `_is_dirty()` compares the form against that snapshot, field by field, as typed with spaces
  trimmed.
- `_on_save()` now returns True/False so callers know whether saving worked.

**Files changed.**
| File | Change |
|------|--------|
| `source/app_window.py` | `_form_snapshot()`, `_take_clean_snapshot()`, `_is_dirty()`, `_confirm_unsaved()`, `_on_close()` (also `WM_DELETE_WINDOW` and File → Exit); checks in `_on_tree_select()`, `_on_new()`, `_on_restore()`; `_on_save()` returns bool |

**Tested (GUI).**
- A freshly loaded product is not dirty; an edit makes it dirty.
- Cancel keeps both the edits and the product.
- No discards the edits (the database is unchanged) and opens the next product.
- Yes saves, then opens the next product and highlights it.
- Yes with an invalid price stays on the product.
- + New after discarding gives a clean form with a new barcode.
- Closing with an unsaved product, then Cancel, keeps the window open.
- Double-click reload, then No, reverts the edits.

**Undo.** Restore `app_window.py` from the snapshot. Note that this also removes U-001, U-002,
U-003 and U-005's app-side code.

---

### U-005 — Sharper barcodes (print at the printer's own resolution)

**What it does.** Printed labels are now rendered at the printer's native DPI, read from the
Windows driver: 203 DPI for the Zebra TLP 3844-Z and TSC TTP-244CE. They are sent as pure
black/white. Every barcode bar is a whole number of printer dots, at least 3 dots (0.0148")
wide at 203 DPI.

**Why.** Labels used to be rendered at 600 DPI and shrunk by Windows to 203 DPI. That made each
13-mil bar about 2.7 dots, so the driver rounded bars unevenly (some 2 dots, some 3). Uneven bars
are a common cause of slow or failed scans.

**Visible difference.**
- Layout, fonts and positions are unchanged.
- The barcode is about 10% wider (3-dot modules instead of about 2.7).
- Text is crisp black/white instead of driver-dithered.
- The on-screen preview is unchanged (still rendered at 150 DPI).

**Safety nets.**
- If the driver's DPI can't be read, the old 600-DPI path is used automatically. This covers
  unequal X/Y DPI and DPI outside 150–1200.
- Settings → "Print at the printer's own resolution (sharper barcodes)" can be unticked to force
  the old path. It is stored as `print_at_printer_dpi` in `settings.json`, default `true`.
- The DPI is read once per printer per session; saving Settings clears it.

**Files changed.**
| File | Change |
|------|--------|
| `source/printer_manager.py` | New `get_printer_dpi()`, `to_monochrome()`; removed unused `RENDER_DPI` |
| `source/label_renderer.py` | `render_label(..., min_module_in=None)`; layouts take `module_px` to enforce a minimum bar width (None = unchanged) |
| `source/app_window.py` | `LEGACY_PRINT_DPI = 600`, `NATIVE_MIN_MODULE_IN = 0.013`; `_print_dpi()`; `_print_product()` renders at native DPI + monochrome; Settings dialog checkbox |
| `source/settings_manager.py` | Default `"print_at_printer_dpi": True` |

**Tested.**
- Every product with a barcode was rendered as Barcode 2.25×1.25, Barcode 2.25×3.00 and
  Combined, at both 203 and 300 DPI (1,299 labels per DPI). Each was decoded back from the image
  by an independent UPC-E reader: **all decode to the correct number and check digit**.
- All bars are whole dots of at least the minimum width, each image is exactly the label size in
  printer dots, and the output is pure black/white.
- The preview and 600-DPI renders are pixel-identical to before (4,721 comparisons).
- GUI: Print Barcode, Test Print and the queue send 457×254-dot 1-bit images at a fake 203 DPI;
  with the setting off, or an unreadable DPI, they fall back to 1350×750 RGB.

**Not tested.** A real print on the store printers. **After rebuilding:**
1. Test Print a known product.
2. Scan it at the POS.
3. Compare its size and position on the label with an old one.

If anything is off, untick the setting (no rebuild needed) and note it here.

**Known limit (existing, not caused by this).** On the 2.25×1.25 barcode label, a long date line
("Best By : 12/28/2026") can come within the barcode's left quiet zone (the blank margin
scanners need). This happened before this change too. **Fixed in U-026.**

---

### U-006 — Product data cleanup

**What it is.** A one-time correction of the product data in `products.db`. It changes data
only, not code.

> **Re-run on the store's database (U-020).** It was first applied to an old copy of the
> database on the development PC, while the cashiers kept working on the store PC. It was then
> re-run on the store's own database. The numbers and tables below are from the **first run**,
> which is kept in `first_run_on_old_copy/`. For the store's run, see U-020. `changes.csv` and
> `products_before_U-006.db` in this folder are now the store's.

**Where everything is.** `data_changes/2026-09-17_U-006_data_cleanup/`
| File | Purpose |
|------|---------|
| `cleanup.py` | The exact rules used. Run it with no arguments for a dry run, `--apply` to apply, `--undo` to reverse. |
| `changes.csv` | Every change: product id, name, field, **old value**, **new value**, reason. Opens in Excel. 183 rows. |
| `products_before_U-006.db` | A permanent full copy of the database from just before the cleanup. It is kept out of `backups/`, whose rotation would eventually delete it. |

**Result.** 433 → 439 products, with 177 field changes and 6 products added. All barcode numbers
and prices are unchanged, and the database integrity check is `ok`.

| # | Cleanup | What was done | Count |
|---|---------|---------------|-------|
| 1 | **Size spellings** | One format: number, space, unit, e.g. `2 LB`, `14 OZ (400 GM)`. Units are `LB` (from lb/Lb/LBS), `OZ`, `GM` (from G/GMS/GRAMS/gm), `ML`, `PCS` (from PIECES). Trailing zeros removed (`2.00 lb` → `2 LB`, `4.0LB` → `4 LB`). Typos fixed: `14 0Z` → `14 OZ`, `1IB.` → `1 LB`, `14 .1OZ` → `14.1 OZ`, `14 OZ.` → `14 OZ`. Anything not clearly a size was left alone. | 145 sizes; 95 spellings → 48 |
| 2 | **Stray spaces** | Double spaces removed from 7 names (e.g. `KAJU  PISTA BURFI`). Ingredient punctuation spacing fixed in 6 products: `Tomatoes,Cilantro` → `Tomatoes, Cilantro`; empty `Salt, , Oil` → `Salt, Oil`; `salt &oil` → `salt & oil`. `FD&C` was deliberately left as is. **Spelling in ingredients was not changed** (see follow-ups). | 13 |
| 3 | **Misspelled name** | `MANGO MOOSE` → `MANGO MOUSSE` (both rows, barcodes 313800 and 313900). | 2 |
| 4 | **Duplicates** | **Flagged, not deleted.** Only the POS knows which barcode of each pair is live, and deleting the wrong one would break reprints. Both rows in each pair got a Notes line starting `CHECK (data cleanup 2026-09-17)` naming the other barcode. After normalizing sizes, a 6th pair appeared: BASMATI RICE 4 LB. | 6 pairs |
| 5 | **Date modes** | MAKHANI SAUCE and POTATO POHA have ingredient labels but were set to Packed; changed to **Best By** (the handoff rule: ingredient label = cooked = Best By). GOBHI MUTTAR, SABUDANA KHICHDI and WASABI FRIED GREEN PEAS were **flagged** in Notes: they need ingredients typed in, and no source document exists (their `.docx` files are misfiled, empty, or just "29Month"). Ingredient text was not invented. | 2 changed, 3 flagged |
| 6 | **New products from unmatched `.docx`** | Added ALSI PINNI, ASSORTED NUTS (1.5 LB, Packed), LOBIA RASMISSA (BLACK EYE BEANS), MORIYO (SAMO), STRAWBERRY MOUSSE, URAD CHANA DAL (SPLIT MATPE BEANS & CHICKPEA LENTILS). Ingredients are copied from `import_source/ingredient_docs/` with spacing tidied and spelling kept as on the original labels. **Price and barcode left blank**: the POS barcode numbers aren't known, and a made-up barcode would print a label that doesn't scan. Each has a Notes line saying so. Cooked ones are Best By. | 6 |

**Needs a person to finish.** Find each product by typing its barcode in Search (U-001).
| Product | Barcode(s) | To do |
|---------|-----------|-------|
| BASMATI RICE 4 LB | 318900 / 502700 | Same price. Look both up in the POS; delete the one the POS doesn't use. |
| DEER BROWN MUSTARD- BIG 14 OZ | 562000 / 562100 | Same as above. |
| QUINOA SALAD | 607600 / 607700 | Same as above. |
| RASMALAI | 605100 / 605900 | Same as above. |
| MANGO CANDY | 565000 ($1.99) / 565500 ($2.99) | Different prices, probably different sizes. Add the size to both. |
| MANGO MOUSSE | 313800 ($3.99 in the store, has ingredients) / 313900 ($5.99, none) / 100006 ($5.99, added by a cashier) | 313900 and 100006 look like the same product; delete the one the POS doesn't use. Then add sizes. The $5.99 one probably needs the same ingredients and Best By. |
| GOBHI MUTTAR, SABUDANA KHICHDI, WASABI FRIED GREEN PEAS | 314200, 560500, 558900 | Type in ingredients and subtitle. |
| DAHI VADA | 405400 / 100002 (added by a cashier) | Same price. Delete the one the POS doesn't use (U-020). |
| GOLGAPPA PANI | 603800 / 100001 (added by a cashier) | Same price. Delete the one the POS doesn't use (U-020). |
| ALSI PINNI, ASSORTED NUTS, MORIYO, STRAWBERRY MOUSSE, URAD CHANA DAL | none yet | Enter price, and the barcode number from the POS (or create one with Auto and add it to the POS). LOBIA RASMISSA no longer needs this: in the store's run its details went into the cashier's product (U-020). |

After fixing an item, delete its `CHECK …` / `Added from …` line from Notes.

**Spelling left for a person to decide** (it prints on labels, so it wasn't changed automatically):
- **Ingredients:**
  - BHINDI ALOO: `tumeric`, `spieces`
  - LOBIA RASMISSA: `spieces`, and `salt tomatoes` (missing comma)
  - ALSI PINNI: `Flex Seed` (probably Flax Seed)
  - ALOO MATTAR: `Cilantro Salt` (missing comma)
  - ALOO SABZI: `Chillis`
- **Product names:**
  - `DEER BLACK CARDIMOM`
  - `FLAT CINAMMON STICK`, `CINAMMON STICKS`
  - `STAR ANIES`
  - `ROASTED PISTACHO`
  - `URAD WHITE SPLIT PEALED`
  - `TAMRIND PASTE`
  - `FLEX SEEDS`

**Tested.**
- Applied to a copy first: 439 rows, integrity ok, barcodes and prices unchanged, 0 names with
  double spaces, 48 distinct sizes.
- Running `--apply` a second time is refused.
- `--undo` restored the copy exactly.
- Then applied to the live database. Every product (all 439) renders as Barcode, Ingredient and
  Combined, in both preview and 203-DPI print, with no errors (2,634 renders).

**Undo.**
1. Close the program.
2. Run `python data_changes/2026-09-17_U-006_data_cleanup/cleanup.py --undo`. It puts back every
   old value that hasn't been edited since, and removes the added products if they still hold
   exactly what was added. (Giving them a category doesn't count as an edit; this check was
   fixed in U-020.) Hand edits made afterwards are kept and listed.
3. For a full reset instead, restore `products_before_U-006.db` with File → Restore from Backup.
   This loses any edits made after 2026-09-17.

---

### Schema v2 (2026-09-17)

U-007 to U-013 need new places to store data. `source/database.py` upgrades the database
automatically the first time a new build opens it, and saves
`backups/premigration_v2_<timestamp>.db` first. That name doesn't match the 30-backup rotation
pattern, so it is never deleted automatically.

- **New product columns:**
  - `allergens`, `net_weight`, `category` (text, default blank)
  - `deleted_at` (blank = not deleted)
- **New tables:**
  - `print_history` (U-009)
  - `price_history` (U-011)
- **Schema version:** `PRAGMA user_version = 2`.
- **Upgrade itself** changes no existing values. Tested on the real data: all 439 products
  identical before and after.

**Applied when the U-013 categories were assigned.** On the development copy, the backup is
`backups/premigration_v2_20260917_020953.db`. For the store's database, the copy from before the
upgrade (and before the U-006 cleanup) is
`data_changes/2026-09-17_store_update/store_original_products.db` (see U-020).

**Compatibility with the current (older) `.exe`.** It keeps working on the upgraded database;
this was tested by saving and reading with the previous `database.py`. Two things to know:
- It ignores allergens, net weight and categories.
- **It shows products that are in the Trash as normal products.** Once the new build is in use,
  don't go back to the old `.exe` without emptying the Trash first.

**Undo.** On the store PC, put back the store's original file (see U-020). The schema upgrade
itself never needs undoing: the older `.exe` works with it.

---

### U-007 — Allergens "Contains:" line

**What it does.** A new **Allergens** field on the product form, with a **Pick…** button that
ticks from the nine major US allergens (Milk, Eggs, Fish, Shellfish, Tree Nuts, Peanuts, Wheat,
Soybeans, Sesame). Anything else can be typed in, and typed extras are kept by the picker. When
filled in, ingredient and combined labels print a **bold** `Contains: Milk, Tree Nuts` line under
the ingredients. It also prints for a product with no ingredient list (e.g. ASSORTED NUTS →
size line + Contains line). The barcode label is not affected.

**Why.** Allergen declarations are a standard label requirement and a safety issue.

**Files.**
| File | Change |
|------|--------|
| `source/allergens.py` | **New.** `MAJOR_ALLERGENS`, `AllergenPicker` |
| `source/label_renderer.py` | New `info_lines()` / `_info_fonts()`; `_find_fitting_ingredients_size(..., extras)` and `_draw_ingredients_block(..., extras)` fit and draw the extra lines at the ingredients' size; layouts draw the block when there are ingredients **or** extra lines |
| `source/app_window.py` | Allergens row (form row 3), `_open_allergen_picker()`, load / clear / collect / unsaved-check include it |
| `source/database.py` | `allergens` column |

**Label fitting.** The Contains and Net Wt lines are fitted together with the ingredients, and
the text shrinks as needed.

On the combined label, the layout reserves a fixed height for price, barcode and date. At
Spacing 1.75 that reservation isn't quite enough once the extra lines make the block taller, so
the address could be pushed off the bottom. `render_label()` now measures that overflow and, only
for products with these lines, lays the label out again with less room for the ingredients.

Tested with all 134 products that have ingredients, with typical and worst-case allergen/net
weight text, at spacing 1.0 / 1.75 / 3.0 and 203 / 300 DPI:
- nothing runs off the label;
- no ingredient text is dropped;
- **all existing labels are still pixel-identical** (4,721 renders).

**Undo.** Clear the Allergens field on a product; its labels go back to exactly how they were.

> **Changed by U-023 (2026-11-11).** The line now prints as `CONTAINS: MILK, CASHEWS`, tree nuts
> must be named by kind (the "Tree Nuts" box is gone), and the field was filled in for every
> product with ingredients, as New York law now requires. See U-023.

---

### U-008 — Net weight line

**What it does.** A new **Net Wt** field (row 5, stored uppercase, e.g. `16 OZ`). When filled
in, ingredient and combined labels print `Net Wt: 16 OZ` under the Contains line. It is separate
from **Size**, so labels for products that already have a size (which prints only when there are
no ingredients) don't change.

**Files.** `label_renderer.py` (`info_lines()`, same fitting as U-007); `app_window.py` (Net Wt
field); `database.py` (`net_weight` column).

**Undo.** Clear the field.

---

### U-009 — Print history

**What it does.** Every **successful** print is recorded in the `print_history` table: Print
Barcode / Ingredients / Combined, Test Print, and each label type of each Print Queue row. Each
record has:
- date and time;
- product id, name, size, barcode and price at that moment;
- label type and size, and copies;
- the Print Date, and the exact date line printed ("Best By : 9/27/2026");
- the printer, and where it was printed from (Print / Test Print / Queue).

A failed print is not recorded. If recording ever fails, the print still counts as done and no
error is shown.

**File → Print History…** shows Today / Last 7 days / Last 30 days / All, with a search by name
or barcode and totals ("12 print jobs, 240 labels"). **Save as Spreadsheet…** writes a CSV.

**Why.** Traceability: which batch and date a label came from, if there is ever a problem with a
product.

**Files.** `source/print_history.py` (**new**, `PrintHistoryWindow`, `range_start()`,
`export_history()`); `database.py` (`print_history` table, `log_print()`,
`get_print_history()`); `app_window.py` (`_print_product(..., source)` → `_log_print()`, File
menu).

---

### U-010 — Duplicate as new size

**What it does.** A **⧉ Duplicate** button in the form header (also File → Duplicate as New Size)
opens a new, unsaved product copied from the open one: same name, subtitle, ingredients,
allergens, category, price and date mode, with **blank Size**, **a new auto barcode**, and blank
Net Wt and Notes. The cursor goes to Size and a message explains what to do. Leaving without
saving triggers the unsaved-changes question (U-004). If the open product has unsaved edits, it
asks first and copies the saved version.

**Files.** `app_window.py` (`_on_duplicate()`, button style `duplicate`, `_size_entry`).

---

### U-011 — Price tools

**What it does.**
- **Tools → Change Prices…** (needs the manager PIN if set):
  - Pick products: the list as currently searched/filtered, a category, or all.
  - Change by percent or dollars (negative lowers).
  - Rounding: nearest cent, up to .49/.99, or up to .99.
  - The preview shows old → new prices; double-click a row to leave it out.
  - **Apply** backs up the database, changes the prices, records every change in the
    `price_history` table, and offers a CSV of the changes to type into the POS.
  - **Undo Last Change** puts old prices back, except any price edited by hand since, which is
    listed and left alone.
- **Tools → Export Price List…** saves every product's barcode, name, size, price and category
  as CSV.

**Why.** Prices usually go up across many products at once. The POS still has to be updated
separately (this program can't reach it), and the CSV makes that easier.

**Files.** `source/price_tools.py` (**new**: `round_price()`, `new_price()`,
`PriceChangeDialog`, CSV exports); `database.py` (`price_history` table,
`apply_price_batch()`, `get_last_price_batch()`, `undo_price_batch()`); `app_window.py` (Tools
menu, `visible_products()`, `category_names()`, `category_predicate()`, `backup_now()`,
`refresh_products()`, which reloads the open product so a stale price in the form can't be saved
back over a new one).

**Tested.**
- Rounding cases, including negative amounts and the $0.01 floor.
- Percent, dollar and decrease changes.
- Apply 10% to 32 products with one row excluded: the excluded product is untouched.
- The backup is made, and the POS CSV is written.
- Undo restores every price, and keeps a price that was hand-edited since.
- An invalid amount changes nothing.
- The PIN is required.

---

### U-012 — Trash (undo delete)

**What it does.** **Delete** now moves a product to the Trash; the confirmation says so, and
the PIN is still required. **File → Trash…** has:
- **Restore** (warns if an active product now uses the same barcode);
- **Delete Forever…** and **Empty Trash…** (both need the PIN and confirm).

Products in the Trash are hidden from the list, search, scans and the print queue. Their barcode
numbers stay reserved: Auto skips them, and the duplicate-barcode warning on Save says
"(in the Trash)".

**Files.** `source/trash_window.py` (**new**); `database.py` (`deleted_at` column; every
product query filters `deleted_at IS NULL`; `delete_product()` is now soft; `get_trash()`,
`restore_product()`, `purge_product()`, `empty_trash()`; `get_product(..., include_deleted)`;
`get_barcode_conflict()` prefers active products); `app_window.py` (delete message, File menu).

**Note.** The U-006 cleanup script's `--undo` still hard-deletes the products it added, which is
intended.

---

### U-013 — Better product list

**What it does.**
- **Price column** in the list. The list panel is 40 px wider (340 px) and can still be
  resized by dragging.
- **Click any heading to sort** by Name, Barcode #, Size or Price; click again to reverse. A
  ▲/▼ arrow shows the sort. Size sorts by real weight (200 GM < 14 OZ < 1 LB). A scanned barcode
  match always stays at the top.
- **Categories:**
  - A **Category** dropdown on the form (Sweets / Spices / Dry Goods / (none)); never printed.
  - "Show:" gains **Sweets**, **Spices**, **Dry Goods** and **No category**.
  - A new product saved with (none) gets a best guess, and the status line says so.

**Starting categories for existing products** were assigned on 2026-09-17 by a guess from the
name, size and date mode (`source/categories.py`, `suggest_category()`):
- 310 products got a category: 180 Dry Goods, 66 Spices, 64 Sweets.
- 129 were left without one, mostly cooked dishes, which the "Cooked Food" filter covers.
- Those numbers are from the first run, on the old copy. On the store's database (U-020), 314 got
  a category (182 Dry Goods, 66 Spices, 66 Sweets) and 132 didn't.

Records are in `data_changes/2026-09-17_U-013_categories/`:
- `assign_categories.py`: dry run, `--apply`, `--undo`;
- `changes.csv`: every assignment (the store's run);
- `products_before_U-013.db`: a copy from just before (the store's run);
- `first_run_on_old_copy/`: the same two files from the first run.

Wrong guesses are harmless (filtering only); fix them on the product form.

**Files.** `source/categories.py` (**new**); `app_window.py` (`PRODUCT_CATEGORIES`,
`LIST_COLUMNS`, `_size_sort_key()`, `_sorted_products()`, `_on_sort_column()`,
`_update_sort_headings()`, Category field, suggestion in `_on_save()`); `database.py`
(`category` column).

**Tested (GUI).** Price column shown; sort by price in both directions; size order for
CUMIN SEEDS (200 GM → 14 OZ → 28 OZ → 3 LB); new filters listed; category saved and cleared; new
product gets "Sweets" suggested.

---

### Tests for U-007 – U-013

- **Engine (40 checks):**
  - Migration on the real data: backup made once, no values changed, the old code still works.
  - Partial updates don't blank the new fields.
  - Trash: hide, restore, delete forever, empty, barcode reservation.
  - Print history: logging, search, date ranges, CSV.
  - Price tools: rounding, batch, undo with a hand-edited price, CSVs.
  - Category guesses.
  - Label lines appear only on ingredient and combined labels, and the worst case fits.
- **GUI (49 checks)** on a copy of the real data:
  - All of the above through the real window.
  - A failed print is not logged.
  - The PIN guards Change Prices and Delete Forever.
- **All earlier suites still pass:** bug-fix sweep, U-001 – U-005, backend.
- **Build:** a test build bundles every new module and launches on the upgraded database.
- **Not tested:** real printers and a real scanner.

---

### U-014 — Two screens: Print Labels and Edit Products

**What it does.** A dark bar at the top has two tabs:
- **🖨 Print Labels** opens first. It has:
  - a large **product card**: name, subtitle, size · price · barcode, the date line that will
    print, and the Contains line;
  - a big **Quantity** stepper and Print Date;
  - "Show on label" checkboxes;
  - the big print buttons (with their keyboard keys), print queue buttons and Test Print.
- **✏ Edit Products** has the product form, with Save / Delete / Duplicate / New.
  - **When a manager PIN is set, opening it needs the PIN.** This is a change from U-003, where
    editing products was open to everyone.
  - The PIN session is kept alive while typing on this screen. After 5 idle minutes the screen
    returns to Print Labels on its own, unless there are unsaved changes.
  - Leaving it with unsaved changes asks Save / Discard / Cancel, and Discard puts the saved
    values back.
- The **product list** (left) and **preview** (right) are shared by both screens.
- **Spacing and Side Margin moved to Settings → Settings…**, which already needs the PIN. The
  U-003 "Unlock… / Lock" button next to Spacing is gone. The PIN state now shows in the top
  bar: 🔒 Locked, or 🔓 Manager unlocked with a Lock button.
- File → **New Product** / Ctrl+N and **Duplicate** switch to Edit Products first.
- **Keys:** Ctrl+E opens Edit Products, Ctrl+P returns to Print Labels, Ctrl+S saves (Edit screen
  only).
- **Window:** the program opens maximised.

**Why.** Cashiers mostly print. Separating printing from editing makes the everyday screen
simpler and harder to change by accident.

**Files.** `source/app_window.py`:
- new `_build_mode_bar()`, `_update_mode_bar()`, `_set_mode()`, `_revert_form()`,
  `_build_print_page()`, `_update_card()`;
- `_build_ui()` rebuilt: shared list + centre page + preview;
- `_refresh_lock_ui()` now drives the top bar and the auto-return;
- `_get_spacing()` / `_get_margin()` read from settings;
- SettingsDialog gains Label spacing / Side margin;
- removed `_build_right_panel()`, `_build_print_controls()`, `_build_print_actions()`,
  `_on_spacing_change()`, `_on_margin_change()`, `_on_layout_lock_btn()`.

`source/manager_lock.py`: new `touch()`.

**Snapshot before U-014 – U-017:** `upgrade_snapshots/2026-09-17_before-ui-overhaul/`. **Git:** commit
`3d63432`.

---

### U-015 — Bigger preview

**What it does.** The preview column now takes all the width left after the list (340 px) and
the centre column (540 px). A single label is drawn as large as the column and window height
allow, up to 760 px wide, and redraws when the window is resized. "All three" shows the tiles
at 70% of that width and can be scrolled with the mouse wheel. The preview choices are in a 2×2
grid, so none are cut off at 1280 px. On screens at least 1600 px wide, the list widens to
450 px so long names and sizes fit.

**Files.** `app_window.py`: `_build_preview_column()`, `_on_preview_resize()`,
`_preview_limits()`, `_on_body_resize()`, `_render_into_tile(..., max_h)`, `_update_preview()`;
constants `PREVIEW_MIN_W`, `PREVIEW_LIMIT_W`, `PREVIEW_STACKED_RATIO`, `LIST_PANEL_W`,
`LIST_PANEL_WIDE_W`, `CENTER_W`.

---

### U-016 — Windows 11 look

**What it does.** Uses the **sv-ttk** "Sun Valley" light theme (Windows 11 style) for all
standard controls, with Segoe UI fonts, flat coloured buttons, a 15 pt search box and 30 px list
rows. If `sv_ttk` isn't installed, the program falls back to the previous Windows theme and still
works.

**New dependency:** `sv-ttk`, a small pure-Python package with theme image files. It passed the
handoff's packaging-risk bar:
- `build.bat` installs it and bundles its files with `--collect-data sv_ttk` (verified: the
  test build includes the theme files and launches themed);
- it is added to `requirements.txt`.

**Files.** `app_window.py` (`_setup_window()`, optional `import sv_ttk`), `build.bat`,
`requirements.txt`, `.github/workflows/tests.yml`.

**Turn off.** Remove `sv-ttk` (`python -m pip uninstall sv-ttk`) and rebuild.

---

### U-017 — Keyboard printing flow

**What it does.** On the Print Labels screen:
- The cursor starts in the search box.
- Type a name, then **Enter**: the first match (or the one chosen with **↑ / ↓**) opens and the
  cursor jumps to **Quantity**.
- Type a number, then **Enter** prints barcode labels; **Shift+Enter** prints ingredient labels.
- The cursor then returns to Search, ready for the next product.
- **F5 / F6 / F7** print barcode / ingredients / combined; **F8** adds to the print queue;
  **Esc** returns to Search.
- A **scanned** barcode still opens the product and keeps the cursor in Search for the next scan
  (U-001).
- Print keys do nothing on the Edit screen.
- Help → **Keyboard Shortcuts** lists everything.

**Change from U-001.** Enter on typed text used to open a product only if it was the single
match. It now opens the first match.

**Files.** `app_window.py`: `_on_search_enter()`, `_move_selection()`, `_focus_quantity()`,
`_print_key()`, `_show_shortcuts()`, key bindings in `_build_menu()`, `_build_left_panel()`,
`_build_print_page()`.

---

### U-018 — Git version control and GitHub

**What it does.**
- The project folder is a Git repository (branch `main`).
- `.gitignore` keeps live store data, build output, old-system originals, pre-Git snapshots and
  database copies out of Git.
- `.gitattributes` forces CRLF for `.bat` files (the `build.bat` failure earlier today) and LF
  for everything else, and stores the `changes.csv` logs byte-for-byte.
- Commits so far:
  1. `1da9dab` Baseline: the state after U-001 – U-013.
  2. `08d2918` Automated tests (U-019).
  3. `3d63432` UI overhaul (U-014 – U-017).
  4. Docs and tooling (this entry).
- **`update_and_build.bat`** (store PC) runs `git pull --ff-only`, then `build.bat`.
- **`DEVELOPING.md`** explains the workflow: Mac or PC → commit → push → store PC update.

**GitHub.** Private repository `github.com/Harjas2102/aaojee-label-maker` (remote `origin`),
first pushed 2026-09-17. Every push runs the tests and builds the `.exe` on GitHub. Download the
build from the run's **Artifacts** (`AaojeeLabels-exe`). The first run failed on one window
test (`test_preview_grows_with_window`). GitHub's test machines have a 1024×768 screen, so the
window can't be made larger there, and the test now skips itself on small screens. The run after
that fix passed.

**Why.** It replaces the zip → flash drive → unzip loop, and gives an exact history of every
change and a safe undo (`git revert`).

---

### U-019 — Tests that run on every change

**What it does.** 69 automated tests plus a pixel-level "labels unchanged" check, run automatically
in two places:
- **before every commit** that touches code (`.githooks/pre-commit`: quick tests + label check;
  the commit is stopped on failure);
- **on GitHub for every push** (all tests + label check against the previous commit, then an
  `.exe` build).

Also runnable by hand: `run_tests.bat`, `python tools/run_tests.py [--quick]`,
`python tools/compare_labels.py`. The earlier ad-hoc test scripts from U-001 – U-013 were rewritten
into this suite. See `DEVELOPING.md` §2 for the full list.

**Proven to work.**
- The label check caught a deliberate one-pixel layout change in 945 of 4,457 renders and saved
  before/after pictures, then passed again after it was reverted.
- The hook ran and passed on the test commit and the UI overhaul commit.

**Files.** `tests/` (`helpers.py`, `test_barcode.py`, `test_labels.py`, `test_database.py`,
`test_modules.py`, `test_gui.py`, `fixtures/products.json`, `fixtures/settings.json`),
`tools/run_tests.py`, `tools/compare_labels.py`, `.githooks/pre-commit`,
`.github/workflows/tests.yml`, `run_tests.bat`.

**Turn off the hook.** `git config --unset core.hooksPath`. For a one-off intended label change:
`ALLOW_LABEL_CHANGES=1 git commit ...`.

---

### Tests for U-014 – U-019

- **Full suite:** 69 tests, all passing (39 non-window + 30 window tests).
- **Label check:** all 4,457 label renders identical to the baseline commit, so the UI overhaul
  didn't change a single printed pixel.
- **Window tests for the new screens:**
  - starts on Print Labels with Search focused;
  - theme loads;
  - the Edit screen needs the PIN, times out back to Print, but not with unsaved edits;
  - leaving with unsaved edits: Cancel stays, Discard reverts;
  - New opens the Edit screen; Ctrl+S is ignored on the Print screen;
  - spacing and margin are saved from Settings;
  - type → Enter → quantity → Enter prints and returns to Search;
  - Shift+Enter, F5 and F8 work; print keys are ignored on the Edit screen;
  - ↑ / ↓ move through the list;
  - scans keep focus in Search;
  - the preview grows with the window.
- **Real build:** built with `build.bat` into a scratch folder; theme files bundled; launched
  maximised on the real data with the new theme.
- **Screenshots checked:** 1920×989 and 1280×720; both screens fit at 1280×720.
- **Not tested:** real printers, a real scanner. (GitHub Actions: passing since the fix in U-018.)

---

### U-020 — Cleanup and categories re-run on the store's database

**Why.** U-006 (cleanup), the schema v2 upgrade and U-013 (categories) were first applied to an
old copy of `products.db` on the development PC. The store PC kept running the May `.exe`, and
the cashiers added and edited products there. Copying the development database to the store would
have lost that work. It would also have mixed up products, because the U-006 additions (ids
434–439) use the same ids as products the cashiers added. So on 2026-09-17 the store's own
`products.db` and `settings.json` were copied (program closed) into `september_store_copy/`, and
the same scripts were re-run on it.

**What the cashiers had changed since the old copy** (all kept):
- **8 products added:**
  - DAHI VADA (100002)
  - ROCK SUGAR 350 GM (100456)
  - GOLDEN RAISINS 28 OZ (100000)
  - SWEET FENNEL CANDY 350 GM (100003)
  - CHIA SEEDS 1.5 LB (100004)
  - STAR ANISE (100005)
  - MANGO MOOSE (100006)
  - LOBIA RASMISA (100009)
- **Products edited:**
  - Prices: AAOJEE BLEND TEA, MANGO MOUSSE 313800, SHRIKHAND, SOYA SABJI, PARAS COOKIES,
    GOLGAPPA PANI.
  - Renames: AAOJEE BLACK TEA → BLEND TEA, JUMBO ALMOND 4LB → ALMOND 3 LB,
    SOYA MATTAR → SOYA SABJI, PARAS AJWAIN COOKIES → PARAS COOKIES.
  - Date modes: 5 products.
- **Deleted:** nothing.
- `settings.json` was byte-for-byte the same as the development copy, so it needs no change.

**Result** (`september_store_copy/READY_FOR_STORE/products.db`):
- 441 → 446 products.
- U-006: 189 field changes and 5 products added.
- U-013: 314 categories.
- The schema was upgraded to v2.

Compared with the first run, the differences all come from the cashiers' work:
- the new products' sizes (`28OZ` → `28 OZ`, `1.50 LB` → `1.5 LB`), spacing and names were tidied
  (`MANGO MOOSE` → `MANGO MOUSSE`);
- 3 new duplicate pairs are flagged in Notes (DAHI VADA, GOLGAPPA PANI and MANGO MOUSSE, each a
  cashier product with a 1000xx barcode next to an existing product). See the U-006 "Needs a
  person" table.

**One rule added to `cleanup.py` (approved by the owner).** LOBIA RASMISA had been added by a
cashier with a price, a barcode and no ingredients. Adding a second LOBIA RASMISSA from
`LOBIA.docx` would have made two near-identical products. Instead:
- `NAME_FIXES` corrects RASMISA → RASMISSA;
- step 6 now copies the document's subtitle and ingredients into an existing product with the
  same name if that product has no ingredients, instead of adding a new one.

The cashier's barcode 100009 and $4.99 are kept. **Its label now prints the ingredients.**
Running the updated script on the old copy gives exactly the first run's 177 changes and 6
additions, so the rule changes nothing there.

**Undo fix in `cleanup.py`.** `--undo` removed an added product only if its `updated_at` still
equalled `created_at`. But U-013 sets a category, which changes `updated_at`, so undo kept
STRAWBERRY MOUSSE. Undo now checks that the product still holds exactly what was added.
Categories are ignored because they are only a filter.

**Files.**
- `data_changes/2026-09-17_store_update/build_store_db.py`:
  - builds the file: `python …/build_store_db.py`;
  - re-checks it: `--check`.
- `store_original_products.db` (read-only) and `store_original_settings.json`: the store's files,
  untouched. Both stay out of Git.
- The U-006 and U-013 folders now hold the **store's** `changes.csv` and `products_before_*.db`,
  so `--undo` works on the store's database. The first run's files are in each folder's
  `first_run_on_old_copy/`.

**Tested** (`build_store_db.py --check`, all passing):
- integrity `ok`; schema v2; a single file (no `-wal`);
- all 441 store products present, none in Trash;
- **every barcode number and price unchanged**; `created_at` unchanged;
- every changed field is in a `changes.csv`;
- 5 products added, all without a barcode or price; no barcode used twice;
- the new `database.py` lists 446 products;
- 2,220 labels rendered at 203 DPI with the store's settings, with no errors (Barcode labels
  skipped for the 5 products with no barcode).

Also checked:
- The 425 products nobody touched are identical to the first run's result, apart from the
  duplicate notes caused by the cashiers' new products.
- Undo tested on a scratch copy: U-013 `--undo` then U-006 `--undo` restored every field of all
  441 store products exactly and removed the added products. A product edited on purpose before
  the undo was kept.

**Install** (store PC, program closed):
1. Rename the old `products.db` to `products_before_update.db`. Keep it.
2. Copy `READY_FOR_STORE/products.db` into the program folder, next to the new `AaojeeLabels.exe`.

**No product edits on the store PC between the copy (2026-09-17 11:09) and the install**, or they
are lost. If some were made anyway, re-copy the store's file and re-run `build_store_db.py` with it
as `store_original_products.db`.

**Undo.** Close the program and put `products_before_update.db` back as `products.db`. The May
`.exe` also works with the new file (schema v2 is compatible; see Schema v2), so going back to the
old `.exe` alone doesn't require this.

### U-021 — Make Aaojee labels scan in Square

**Problem.** Scanning an Aaojee label at the Square register says *"Item not found - Item with
GTIN '03122006' was not found"* (Hakka Noodles).

**Root cause.** The labels are correct. The Square catalog was built in June from Sellorama's
`Products.accdb` (see `POS Upgrade Files for Context/`, kept out of Git). The import rule put
every barcode into **SKU** and only put 8/12/13/14-digit barcodes into **GTIN**. Sellorama stored
in-house codes as the 6 data digits, so Square has HAKKA NOODLES as SKU `312200`, GTIN blank. The
scanner sends the whole UPC-E, `03122006`, and Square only finds exact matches. Sellorama
cut the scan down to the middle 6 digits itself.

Findings from the Square export of 2026-09-17 (a snapshot of the June import; Square is not in use yet):
- 807 items have a 6-digit SKU and no GTIN. 424 of the label program's 441 barcoded products
  are among them. The rest include manufactured cans and candy stored the same way (DIET COKE
  `496580`, PEPSI `121290`, SNICKERS `401020`), which probably fail too.
- None of the 807 eight-digit codes clashes with any SKU or GTIN in Square, or with each other.
- Only 195 of the 807 also pass the GTIN-8 check digit, so Square might reject most of them in
  the GTIN field. Step 1 tests this.
- 24 codes name a different product in Square than in the label program (e.g. `565400` CROWN
  CHILLI POWDER vs ALOO PANEER), 107 prices differ, and 17 label products are not in Square.

**Plan.**
1. One-item test (`data_changes/2026-09-17_U-021_square_scan_codes/make_test_files.py`):
   `TEST_A_gtin.xlsx` gives ALOO MATTER GTIN `03143009` (it fails the GTIN-8 check, so it is a
   real test); `TEST_B_sku.xlsx` puts it in SKU instead. Same Token, all other cells unchanged.
2. Owner reviews the name/price/missing-item list against a fresh copy of Sellorama's database.
3. Update import for the 807 items, changing only the field chosen in step 1; compare a
   re-export with the baseline `square_export_before_U-021.xlsx`.
4. Optional (needs approval, cashiers would see it): show the Square scan code in Edit Products.

**Undo.** Nothing changed in Square yet. After the import, re-importing the baseline export
puts the old SKU/GTIN values back.

**Step 1 result (store test).** `TEST_A_gtin.xlsx` imported without errors and ALOO MATTER now
scans. Square accepts the 8-digit UPC-E in GTIN even though it fails the GTIN-8 check, so the fix
uses GTIN and leaves the 6-digit SKU alone.

**Steps 2–3 (2026-09-22): `build_square_update.py`.** Owner's copy of Sellorama's database is in
`store_sync/Products.accdb` (kept out of Git). Square is still the June snapshot, but it has hand
edits (title-case "Aaojee …" names, categories, tax on 22 hot-food items, 20 items added only in
Square). So the script is a three-way comparison — June import file, Square now, Sellorama now —
and changes only:
- **GTIN** on 806 items with a 6-digit SKU (SKU `000000` CORN PALAK skipped: placeholder).
- **Price** on 54 items where Sellorama changed it. Not applied where the price was edited in
  Square after June (1: Aaojee Spring Roll, $0.91 in Square vs $2.99 in Sellorama).
- **98 new items** added in Sellorama since June (tax N, category matched to Square's spelling).
  RAYOVAC CLAUDE TEST (`012800517725`) is left out.

Names, categories and tax are never changed. Every item that is touched is sent with all its
rows, so Square never sees half an item. No scan code or new barcode matches an existing one
(the script stops if it does).

Outputs: `square_UPDATE_U-021.xlsx` (1,285 rows: 1,187 existing, 98 new), `changes.csv`,
`REVIEW_U-021.xlsx` (not applied: 23 label codes that Sellorama calls a different product,
103 label prices that differ from Sellorama, 11 label products not in Sellorama, 5 name
differences, 20 Square-only items).

**Tested:** every cell of the update file matches the baseline except the planned changes
(0 mismatches); `--check` passes on a simulated after-import export and reports all 860
changes on an unchanged one.

**After importing:** export the library again and run
`python build_square_update.py --check <new export>.xlsx`. It should say only the planned changes
were made.

---

### U-022 — Print Date always goes back to today

**Problem (owner, 2026-09-22).** Workers had to choose the date again all the time. The field
*was* filled with today when the program started (checked with the store's own build). But once
anyone picked another date (tomorrow while prepping, or a slip on the calendar), that date was
treated as deliberate and **kept until the program was restarted**. It no longer moved at
midnight either. Everyone after that printed with the wrong date unless they noticed.

**What it does now.**
- Starts on today, and still moves to the next day at midnight when it's showing today.
- A date someone picks is kept **while it's in use**: each print, or change to the date,
  restarts a 15-minute clock. After **15 minutes with no printing**, it goes back to today by
  itself. The check runs once a minute, and never at the moment of printing, so the date can't
  change under someone's finger.
- While the date isn't today, **"⚠ Not today's date"** shows next to the field (or "⚠ Not a
  valid date" for a typo).
- A **Today** button next to the calendar puts it back immediately.

**Files.** `source/app_window.py`:
- `CUSTOM_DATE_MINUTES = 15`;
- `_roll_print_date(expire_custom=False)` (new expiry rule);
- new `_update_date_warning()`;
- `_schedule_date_rollover()` passes `expire_custom=True`;
- `_on_date_change()` and `_print_product()` restart the clock;
- Today button and warning label in `_build_print_page()`.

`USER_GUIDE.txt` (printing step 3).

**Tested.**
- 5 new window tests:
  - starts on today with no warning;
  - a picked date warns and is kept while printing;
  - it goes back to today after 15 unused minutes;
  - it never changes at the moment of printing;
  - Today button and bad-date warning.
- Full suite 74/74 passes; all 4,457 label renders unchanged.
- The same Print Date problem was checked in the GitHub-built `.exe` the store runs, before the
  fix.

**Change the wait.** Edit `CUSTOM_DATE_MINUTES` in `source/app_window.py`.

---

### U-023 — Allergen labeling law: CONTAINS line on every product with ingredients

**Why.** New York Agriculture and Markets Law **§ 199-g** (L. 2025, ch. 494) takes effect on
**2026-11-12**: "Every food establishment shall label all prepackaged food with a written
notification on the package or on a label attached to the package identifying any ingredient
with which a product is made that constitutes a major food allergen." Prepackaged means
prepared, prepacked and sold on the same premises, which covers everything the store cooks and
packs before it is ordered. The Department of Agriculture and Markets guidance ("New Allergen
Law.pdf", kept in the program folder on the store PC) allows two methods. The owner chose
**Method 2**: one "Contains" statement right after or next to the ingredient list, naming
**every** major allergen. An allergen missing from that line is a violation even if it is in
the ingredient list. The ingredient text itself does not change.

**Rules followed.** These come from FD&C Act § 403(w) and FDA's *Questions and Answers
Regarding Food Allergens*, Edition 5 (Jan 2025). The PDF cites both, and NY enforces them
through 1 NYCRR 259.1 and AML § 201.
- **The nine:** milk, eggs, fish, crustacean shellfish, tree nuts, peanuts, wheat, soybeans,
  sesame. Ingredients that contain their protein count too: ghee and butter are milk (Q&A
  B.7); wheat flour inside a spice such as compounded hing is wheat (Q&A B.4); soy sauce is
  soy and wheat.
- **Named by kind:** tree nuts, fish and shellfish must be named specifically (Q&A C.5). Only
  FDA's Table 1 nuts count: almond, Brazil nut, cashew, hazelnut, macadamia, pecan, pine nut,
  pistachio, and the walnuts. **Coconut was removed in 2025**, and makhana, nutmeg and chestnut
  are not on the list. Non-major allergens may not go in the Contains statement (Q&A C.8,
  D.10).
- **Same type size as the ingredient list** (Q&A D.6). "Contains" must start with a capital C
  (D.7). The line is printed **bold, in the same font size as the ingredients**, in capitals
  like the Department's own example: `CONTAINS: WHEAT, MILK, SESAME`.
- **Highly refined oils are exempt.** Cold-pressed, expeller-pressed and unrefined peanut or
  sesame oils are not (§ 199-g(1)(c)(ii)(A); PDF "Care needed").

**Data: 68 products reviewed** (every active product with ingredient text on 2026-11-11; the
backups confirm none was lost).
- **46 get a CONTAINS line; 22 have none of the nine** (vegetable dishes and dals cooked in
  oil). Each product's allergens and the reason are in
  `data_changes/2026-11-11_U-023_allergens/apply_allergens.py` (`REVIEW`) and, after applying,
  `allergen_review.csv`.
- **Two independent passes.** A word-by-word review of every ingredient list, and the
  program's own suggestion check (`allergen_hints`). They agree on 65 of 68. The other 3 are
  hidden allergens the owner confirmed.
- **Owner's answers (2026-11-11):**
  - the store's hing contains wheat flour → **Wheat** on Aloo Sabzi, Gujarati Batata Ringer,
    Gujrati Dal, Gujrati Khichdi, Kadhi Pakora, Lemon Rice, Samber;
  - Hakka Noodles uses egg noodles → **Eggs**;
  - Sooji Halwa is made with ghee and Pav Bhaji with butter, though their ingredient lists
    don't say so → **Milk**;
  - cooking oil: **Laxmi Canola Oil** about 99% of the time (label photo: ingredients "Canola
    Oil"; canola is not a major allergen). **Laxmi Vegetable Oil** is used only once or twice a
    year (label photo: ingredients "Soybean Oil"). Highly refined soybean oil is exempt, but
    the label doesn't say "refined", so written confirmation is to be asked of House of Spices.
    Until it arrives, dishes cooked in it should get Soybeans, or be cooked in canola.
  - Both labels also say "produced in a facility that processes peanuts, tree nuts and soy".
    That is cross-contact, which FDA says is **not** declared in a Contains statement (Q&A D.11).
- **Applying it.** The script only changes a product whose ingredient text is still exactly
  what was reviewed (fingerprint), never overwrites an Allergens value typed by hand, and stops
  if any product with ingredients isn't in the review. It is tested on a copy of the store's
  database:
  - only `allergens` (and `updated_at`) change, on 46 products;
  - `--check` passes;
  - `--undo` puts every value back;
  - each of the three stops triggers.

**Program changes.**
| File | Change |
|------|--------|
| `source/allergens.py` | Rewritten: the nine allergens, FDA's tree nut list, standard names (`soy` → Soybeans, `kaju` → Cashews, `ghee` → Milk), the law's order, `parse_allergens()`, `contains_line()`, `allergen_hints()` / `missing_allergens()` (suggestions from the ingredient words, with exceptions such as coconut milk, cream of wheat, rice flour, eggplant, nutmeg, refined oils), `label_problems()`. New picker: 6 boxes + 9 tree nut boxes + a box for fish / shellfish / other kinds, "From the ingredients … Tick these", a live "Will print" line; refuses broad or non-allergen names. |
| `source/label_renderer.py` | `info_lines()` prints `CONTAINS: …` from `contains_line()`. **New `LabelTextDoesNotFit`**: if any ingredient or CONTAINS line would be cut off the label, the label is refused with a message, where it used to be clipped silently. With the real data nothing is refused at any spacing from 1.0 to 3.0, on any label size, at 150 / 203 / 600 DPI. |
| `source/app_window.py` | Print card shows the CONTAINS line and a red "⚠ Allergen check" line; the same warning appears under Allergens on the Edit screen. Save refuses broad or non-allergen names (`_validate_form`) and offers to add allergens the ingredients point to (`_confirm_allergens`: Yes = add, No = save as is, Cancel). Printing ingredient / combined labels, and the Print Queue, ask first when a CONTAINS line looks incomplete (`_confirm_allergen_label`; default = don't print). Typed allergens are saved in standard form. |
| `tests/test_allergens.py` | **New:** names, order, broad / non-allergen names, 25 tricky ingredient phrases, the 68-product review table, the fixture against the review. |
| `tests/test_labels.py`, `tests/test_gui.py` | The CONTAINS format; real allergens fit every label at every resolution and spacing; same type size as the ingredients; too-long text is refused, not cut; Save / Print / Queue / picker behaviour (9 window tests). |
| `tests/fixtures/products.json` | Filled in `allergens` for the fixture's 45 products with allergens (the reviewed values; SOYA PILAU's older text without paneer gets Soybeans). |
| `tools/compare_labels.py` | The extra-lines sample uses `Milk, Cashews` (not the now-refused `Tree Nuts`). |
| `run_tests.bat` | Fixed: a stray carriage-return byte had replaced `\r` in `tools\run_tests.py`, so double-clicking it never ran the tests; it now also finds Python through the `py` launcher, as `build.bat` does. |

**Labels.** Of 4,457 checked renders, 337 changed, all intended: the ingredient and combined
labels of products with allergens (`Contains: Milk` → `CONTAINS: MILK`, otherwise the same
layout) and the extra-lines samples. No barcode label and no product without allergens
changed. Committed with `ALLOW_LABEL_CHANGES=1` / `[label change]`.

**Tested.**
- 100 automated tests pass (26 new).
- The data script was tested on a copy of the store's database (see above).
- All 68 products were rendered with the store's settings on every label type and size at
  150, 203 and 600 DPI: nothing is cut off, and the CONTAINS line is always the same size as
  the ingredients.

**Not covered by this upgrade (owner to decide).**
- **Products without ingredient text are not covered.** 383 active products have no
  ingredient text. Many are bought-in packaged goods, which carry the maker's label. But any
  that the store **prepares or repacks** and sells prepackaged also need allergen labeling.
  The owner confirmed that nothing made in the store is sold with only a barcode label: those
  products get ingredient lists. A fill-in workbook, `data_changes/2026-11-11_U-023_allergens/
  Ingredients to fill in (U-023).xlsx` (not in Git), lists 191 products in two groups.
  - **Group 1, 137 products:** every "Best By" product, every "Sweets" product and every
    uncategorised product without ingredients. Many uncategorised cooked dishes are set to
    "Packed", e.g. CHILLI PANEER, GOBHI MANCHURIAN, VEG LO-MEIN, RAITA, AAOJEE SANDWICH,
    FARRO SALAD (farro is wheat).
  - **Group 2, 54 products:** dry goods and spices with an allergen word in the name.

  The owner fills in the ingredients. The allergens are then worked out and applied the same
  way as for the 68 products.
  - Some are clearly allergen foods, e.g. PANEER TIKKA, PANEER KORMA, SPINACH CASHEW PILAF,
    COLE SLAW (mayonnaise has egg), RAVA IDLI, RASMALAI, KAJU PISTA BURFI.
  - 7 are a second barcode of a product that does have ingredients, e.g. GULAB JAMUN
    559300 / 604600, MANGO MOUSSE 313900 / 100006, BESAN BURFI 606500.
  - Nuts repacked into store bags (e.g. ALMOND, ROASTED PISTACHO) need a CONTAINS line too
    unless the name already says the nut. FDA allows "almonds" in the name instead (Q&A D.2).

  Their ingredients and allergens need typing in.
- **Ingredient lists that look incomplete.** The CONTAINS line can only be as complete as what
  the kitchen tells the program. Lists such as GOLGAPPA PANI ("MINT, CILENTRO"), MALABAR VEG
  and the dishes cooked with ghee or butter that isn't listed (Sooji Halwa, Pav Bhaji) should
  be completed.
- **Bought-in ingredients.** The program can't see inside them: spice mixes, sauces, custard
  powder, gelatin (fish gelatin would be an allergen), noodles, oils. Their package labels
  should be checked whenever a supplier or brand changes.
- **Barcode-only labels** have no CONTAINS line. A package that gets only a barcode label has
  no allergen statement.

**Data applied to the store's database** on 2026-11-11 at 13:40, with the program closed:
- 46 products filled in;
- `--check` passed;
- only `allergens` and `updated_at` changed.

The store's current `.exe` already prints them as a bold `Contains: …` line. The copy from
just before is `data_changes/2026-11-11_U-023_allergens/products_before_U-023.db` (not in
Git).

**Install** (store PC, program closed):
1. Install the new `AaojeeLabels.exe` (renaming the old one first).
2. Run
   `py data_changes\2026-11-11_U-023_allergens\apply_allergens.py --db "<program folder>\products.db"`
   (dry run), then the same with `--apply`, then `--check`.

The older `.exe` also prints the Contains line from the same data, as `Contains: Milk`, which
is also compliant. So the data can go in first if needed.

**Undo.**
- Data: `apply_allergens.py --undo --db …` puts back every value not edited by hand since.
  `products_before_U-023.db` (in the folder, not in Git) is the full copy from before.
- Code: `git revert` the U-023 commit. This is not advised: the law requires the line.

---

### U-024 — Owner's ingredient corrections (after U-023)

**Why.** After seeing U-023's proof, the owner asked for these changes on 2026-11-11:
- Name the oil.
- Put the reason for every hidden allergen into the ingredient list, so a CONTAINS item never
  appears "without any context".
- Fix several recipes.

**Changes:** 56 products, 59 values. Every change and its reason is in
`data_changes/2026-11-11_U-024_ingredient_fixes/planned_changes.json`.
- **Oil → "Canola Oil"** in all 50 products that mention oil, including "Veg Oil" (SOYA PILAU)
  and "Vegetable Oil" (SHAKKAR PARA). Per the owner, the kitchen uses Laxmi Canola Oil and
  vegetable oil is not in use.
- **Reasons for hidden allergens written in:**
  - every "Asafoetida" → "Asafoetida (Wheat Flour)" (8 products);
  - HAKKA NOODLES "Noodles" → "Egg Noodles";
  - PAV BHAJI + Butter;
  - SOOJI HALWA + Clarified Butter.
- **Recipe fixes:**
  - CHANA MASALA + Dry Fenugreek and Asafoetida (Wheat Flour) → now **CONTAINS: WHEAT**;
  - GOLGAPPA PANI: CILENTRO → CILANTRO, + SPICES, TAMARIND, LEMON JUICE, GREEN CHILLIES;
  - FRUIT CUSTARD: Assorted Fruits (Banana, Blueberry, Strawberry, Grape, Lychee, Mandarin
    Orange, Pineapple);
  - GAJJAR HALWA + Green Cardamom;
  - PEAS PILAF − Almonds and VEG PILAF − Cashews → **no CONTAINS line** for either.
- HAKKA NOODLES keeps SOYBEANS. It comes from the soy sauce, not from oil.

**Result:** 68 products with ingredients; 45 have a CONTAINS line and 23 have none. Every allergen on
every CONTAINS line is now named by a word in that product's ingredient list. The program's
own suggestion check matches each line exactly. U-023 needed three owner-confirmed exceptions;
none remain.

**Safety and testing.**
- A product changes only if its ingredients and allergens are still exactly the old values.
- `--apply` saves `products_before_U-024.db` and writes `changes.csv`.
- Tested on a copy of the store database: only `ingredients` (56), `allergens` (3) and
  `updated_at` change; `--check` passes; `--undo` restores everything; an edit made in the
  meantime stops it.
- Every new text fits every label at 150, 203 and 600 DPI at spacings 1.0, 1.75 and 2.5.
  This was checked with both the store's current `.exe` code and the new code. **Limit:** at
  the maximum spacing 3.0, GUJRATI DAL's combined label is too long; the current `.exe`
  would cut it and the new one refuses it. Keep Label spacing at 2.5 or less (the store uses
  1.75).
- U-023's `--check` now skips the products U-024 changed. U-024's `--check` covers all 68.

**Applied** to the store's database on 2026-11-11 with the program closed. `--check` passed.

**Followed by U-025** (the sauces and masala, Golgappa Pani water, Sooji Halwa order).
New products and missing ingredient lists are being collected in the fill-in workbook
(group 0: MANGO LASSI, new, and DAHI VADA ×3 barcodes).

---

### U-025 — Bought-in parts written out; Golgappa Pani water; Sooji Halwa order

**Why.** The owner sent the ingredient lists from the packages (2026-11-11):
- **Soy sauce:** Water, Soybeans, Sugar, Salt, Wheat Flour. Its label says "Contains: soy,
  wheat, sulfites".
- **Sriracha chilli sauce:** Chili, Sugar, Salt, Garlic, Acetic Acid, Potassium Sorbate and
  Sodium Bisulfite as preservatives, Xanthan Gum. Its label says "Contains sulphite".
- **MDH Pani Puri Masala:** 15 spices including Asafoetida. Its label says "may contain mustard".

The owner also asked for water in Golgappa Pani, and for Sooji Halwa's order to be fixed.

**Changes** (4 products; `data_changes/2026-11-11_U-025_bought_in_ingredients/`):
- **HAKKA NOODLES, SCHEZWAN FRIED RICE:** "Chilli Sauce (…)" and "Soy Sauce (…)" with the
  package ingredients in brackets. Their WHEAT and SOYBEANS are now explained on the label.
  The CONTAINS lines are unchanged.
- **GOLGAPPA PANI:**
  - "Water" first;
  - "Spices" became "Pani Puri Masala (…)" with MDH's ingredients;
  - written in normal capitals instead of ALL CAPS, so it prints at 7.1 pt instead of 6 pt on
    the 2.25 × 1.25 label;
  - **CONTAINS: WHEAT**. MDH lists "Asafoetida" without saying whether it is cut with wheat,
    so it is treated like the store's own hing. Remove it only if MDH confirms in writing that
    theirs is wheat-free.
- **SOOJI HALWA:** most to least by weight: Cream of Wheat, Sugar, Clarified Butter, Almonds,
  Raisins, Cardamom, Saffron.
- **Not on any CONTAINS line:** sulfites and mustard are not among the 9 major allergens (FDA
  Q&A D.10). The sulfite stays visible as sodium bisulfite in the chilli sauce's brackets,
  as on its label. The "may contain mustard" is a cross-contact advisory (Q&A D.11).

**Label spacing capped at 2.5** (owner). `app_window.py`: `MAX_LABEL_SPACING = 2.5`. The
Settings spinbox and Save stop at 2.5, and `_get_spacing()` never returns more, even if
`settings.json` says otherwise. Above 2.5 the longest lists no longer fit the combined label.

**Shared check:** `data_changes/review_chain.py`. When a later change corrects a product again,
an earlier change's `--check` hands it over. **U-025's `--check` covers everything** (U-023 +
U-024 + U-025).

**Tested.**
- On a copy of the store database: only those 4 products' `ingredients` (and GOLGAPPA PANI's
  `allergens`) change; all three checks pass; `--undo` restores everything.
- Every new text fits every label at 150, 203 and 600 DPI at spacings 1.0, 1.75 and 2.5, with
  both the current `.exe` code and the new code.
- `tests/test_allergens.py` covers the chain U-023 → U-024 → U-025.

**Applied** to the store's database on 2026-11-11 with the program closed. Final `--check`:
68 products with ingredients, 46 with a CONTAINS line, 22 without. Every allergen is named by
a word in its ingredient list.

---

**Installed** 2026-11-11 14:42. The GitHub build of `f5a2119` (run 43088741788: tests and
build passed) was checked to bundle Python 3.13 / Tk 8.6, the sv-ttk theme and the new
allergen code, then copied into the program folder as `AaojeeLabels.exe`. The previous
`.exe` was kept as `AaojeeLabels_before_U-023.exe`. Test launch: the window opened with
all 451 products, then closed normally. To go back, close the program and rename the files
the other way round. The data stays as it is: the old `.exe` prints the same allergens as
`Contains: …`.

---

### U-026 — Barcode label: the date no longer runs into the barcode

**Problem (owner, 2026-11-11, photos of printed labels and the preview).** On barcode
labels, "Best By : 11/21/2026" ran into the barcode's first bars. The left edge of the
printed sticker was also cut off. The owner fixed that with an offset in the printer's
Windows printing preferences, so no program change was needed for it.

**Cause.** The date is drawn in the left column at the Date font size (10 pt) and was never
fitted to it. Measured at the store's settings, the date doesn't fit at any resolution:
- two-digit months (October to December) run into the **bars**;
- even "9/7/2026" runs into the quiet zone, the white margin a scanner needs. That is
  U-005's known limit.

**Fix** (owner's choice of two options shown side by side). When the date doesn't fit
beside the barcode, it is printed as **"Best By :" with the date on the line below, at the
same size**. A date that fits on one line still prints as before. If two lines don't fit
either (only with very large font settings), the one line is made smaller.
`label_renderer.py`: new `_date_lines()`; `_layout_barcode()` uses it.

**Labels.** 1,756 of 4,457 checked renders changed. All of them are barcode labels of
products with a date line, at both sizes. No ingredient or combined label changed, and no
barcode label without a date.

**Tested.**
- New `TestBarcodeLabelDate`. For every 7th fixture product with a barcode, Best By and
  Packed with the widest dates (12/31, 12/28), both barcode label sizes, at 150, 203 and
  600 DPI:
  - the date ends before the barcode's quiet zone;
  - it stays above the address.

  The test fails on the old layout (the date ends at dot 276; the quiet zone starts at
  242).
- All barcodes still decode (`test_native_dpi_decodes`). Full suite 105/105.

**Installed** 2026-11-11 15:11. The GitHub build of `401bd8b` was checked, then installed. The
previous `.exe` was kept as `AaojeeLabels_before_U-026.exe`. The window opens and closes
normally. **Still to do:** Test Print one barcode label and scan it at the register.

---

### U-027 — Main label follows the label roll in the printer

**Why.** The owner is ordering 2.25" × 3.00" thermal transfer labels (BCW 2113300, ribbon
in the printer) and will mainly print combined labels. Until now, Enter always printed
barcode labels and the Print Queue suggested "Barcode + Ingredients". Barcode and
Ingredient labels and Test Print were sized for the 1.25" roll.

**What it does.** The Settings "Label size" box is now **"Label roll in the printer"**. It
stores the same setting (`default_label_size`) and offers:
- **2.25 × 1.25 roll (main label: Barcode):** everything works as before. This is the
  store's current setting, so installing the build changes nothing.
- **2.25 × 3.00 roll (main label: Combined):**
  - **Enter** in Quantity prints combined labels; F5 / F6 / F7 still print barcode /
    ingredients / combined;
  - the **Print Combined Label** button is shown first and says "Enter / F7";
  - **+ Add to Print Queue** adds products as **Combined**, and Combined is always
    offered in the queue window;
  - Barcode and Ingredient labels, and **Test Print**, print 3 inches tall.
- **Safety:** printing a combined label (single or queue) while the 1.25" roll is set
  asks first. It used to spread across about three small labels. The store printed 3
  such labels on 2026-09-26.

**Switch day** (`USER_GUIDE.txt`, "SWITCHING TO THE 3-INCH ROLL"):
1. Load the roll.
2. Set the TSC driver label height to 3.00" (same width and offset).
3. Calibrate.
4. Set Settings → Label roll → 2.25 × 3.00.
5. Test Print and scan.

The program does not change the driver's label size itself.

**Files.**
- `source/app_window.py`: `THREE_INCH_ROLL`, `ROLL_CHOICES`, `_main_label()`,
  `_apply_combined_visibility()` (order and button text), `_confirm_roll_for_combined()`,
  the Enter binding, `_on_test_print()`, `_on_add_to_queue()`, `print_queue_items()`, the
  Settings dialog and the keyboard help.
- `source/print_queue.py`: `default_choice(product, main_label)` and `_label_values()`.

**Tested.**
- 4 new window tests (`TestSmallRoll`, `TestThreeInchRoll`). They cover: the roll
  question; switching in Settings (both ways); with the 3-inch roll, Enter prints a
  457×609-dot combined label with no roll question, F5 prints a 3-inch barcode label, and
  the queue default and Test Print use 3 inches.
- Two existing tests now answer the new roll question.
- Full suite 109/109.
- All 4,457 label renders are identical (no label drawing changed).

**Installed** 2026-11-11 16:26. The push's GitHub run was stuck in GitHub's Actions outage
(2026-11-11 20:48 UTC, "Impact across multiple GitHub products including Actions"), so the
same commit was built by a manual run (43102222216: tests and build passed). The previous
`.exe` was kept as `AaojeeLabels_before_U-027.exe`. With the store's 1.25" roll setting, the
window looks and works as before.

---

### U-028 — Sideways label for 16 oz containers (3.00 wide × 2.25 tall)

**Why (owner, 2026-11-17).** The new 2.25" × 3.00" combined labels print well, but upright
they are too tall for the side of a 16 oz food container. The label has to be 3.00" wide and
2.25" tall, and still carry the ingredients, CONTAINS line, barcode, price, date and address.

**What it does.** A third choice in Settings → "Label roll in the printer":
**"2.25 × 3.00 roll, sideways: 3.00 wide × 2.25 tall"** (`default_label_size` =
`"3.00x2.25"`). It is the **same sticker and the same roll**. The label is laid out 3.00 wide
and the print path turns the picture a quarter turn, so nothing changes in the Windows
driver and no calibration is needed. Combined stays the main label (Enter, queue).
Barcode and Ingredient labels and Test Print are sideways too. The two existing choices
work exactly as before (the 3-inch one is now worded "upright").

**The layout** (`_layout_combined_wide()` in `label_renderer.py`):
- **Top:** name, then the subtitle, centred, shrunk to fit one line each as before.
- **Bottom edge:** the barcode on the right; beside it, on the left, the price, the date
  and the address stacked. On the upright label these are stacked above and below the
  barcode and take about 1.2" of height; side by side they take about 0.6".
- **Middle:** the ingredients, CONTAINS and Net Wt lines get all the height in between,
  on lines 2.9" long (2.15" upright), in the largest type from the Fonts setting down to
  6 pt, centred in the free space.
- A product without ingredients gets the name and the price / barcode row centred on the
  label.
- Barcode: same module width as the upright combined label (3 dots at 203 DPI), bars
  0.40" to 0.55" tall (0.46" with the store's fonts; 0.50" upright), full quiet zones.
- Text is never cut off: if it can't fit at 6 pt the label is refused
  (`LabelTextDoesNotFit`, U-023).

**Result on the store's database (2026-11-17, 68 products with ingredients, store
settings, 203 DPI).** Sideways, all 68 print their ingredients at the full 10 pt. Upright,
59 do; 9 are shrunk (HAKKA NOODLES to 7 pt, GOLGAPPA PANI to 8 pt, seven others to 9 pt).
The longest list with nine allergens, a net weight and a long subtitle added still fits,
at 7 pt.

**Printing sideways** (`fit_to_stock()` in `printer_manager.py`, called by `print_label()`).
The stock width is read from the driver (page width; 2.45" with the liner at the store).
A label wider than the stock that fits it turned is rotated clockwise, so the left edge of
the label leaves the printer first; 609 × 457 dots become 457 × 609, still one pixel per
printer dot. A label that fits as it is isn't turned, so a real 3.00"-wide roll would print
straight, and the 2.25 × 1.25 and upright labels are never turned. If the driver can't
be read, the 2.25" roll is assumed.

**Known and accepted.** Turned, the barcode's bars run across the direction the label
feeds ("ladder"), not along it as on the upright label. Bars this size (3 dots, 0.015")
normally print and scan fine that way, but it has to be checked on the real printer:
**Test Print and scan at the register before using it for sale.** If scans are unreliable,
lower the print speed in the TSC driver, or switch back to upright.

**Files.**
- `source/label_renderer.py`: `WIDE_LABEL`, `label_inches()`, `_layout_combined_wide()`,
  `_ink()`, `_draw_ink()`; `render_label()` takes the size from `label_inches()`.
- `source/printer_manager.py`: `fit_to_stock()`, `DEFAULT_STOCK_WIDTH_IN`; `print_label()`.
- `source/app_window.py`: `WIDE_LABEL`, `COMBINED_ROLLS`, `ROLL_CHOICES`, `_main_label()`,
  `_resolve_label_size()`, the Settings dialog text.
- `tools/compare_labels.py`: the three sideways labels are now part of the "labels
  unchanged" check (7,158 renders, up from 4,457).
- `USER_GUIDE.txt`: "SIDEWAYS LABELS FOR 16 OZ CONTAINERS".

**Labels.** No existing label changed: all 4,457 earlier renders are identical. The check
reports only the 2,701 new `3.00x2.25` renders as different (the earlier code drew that
size as a small label), so the commit carries `[label change]`.

**Tested.**
- New `TestWideCombinedLabel`: for every fixture product with ingredients and a barcode, at
  150, 203 and 600 DPI with the widest date, the ingredient text ends above the footer, the
  price / date / address end before the barcode's quiet zone, and nothing is drawn off the
  label; ingredients are never smaller than on the upright label; every show/hide mix
  renders; text that can't fit is refused.
- New `TestPrintedSideways`: the wide label is turned for the 2.25" roll and not for a
  3"-wide one; upright and 1.25" labels are never turned. (The first version turned the
  1.25" label when the driver couldn't be read; this test caught it.)
- The sideways sizes were added to the existing render, barcode-decode (decoded from the
  turned print image), CONTAINS-line and barcode-label-date tests.
- New window tests `TestSidewaysLabel`: Enter, F5, F6 and Test Print send 609 × 457
  labels of size `3.00x2.25`; the preview is wide; the Settings choice saves and reloads.
- Full suite 118/118 (109 before, 9 new).
- **Not yet done:** nothing has been printed on the TSC printer with this layout.

**Turn off.** Settings → Label roll → "2.25 × 3.00 roll, upright".

**Installed** 2026-11-17, after the owner approved the proof sheet. GitHub run 44138712781
of `59306f7` (all tests and the build passed) was downloaded and installed. The previous
`.exe` was kept as `AaojeeLabels_before_U-028.exe`. The window opens and closes normally,
and the products and print history are unchanged. Settings were left on "2.25 × 3.00 roll,
upright". **Still to do at the store:** choose the sideways roll in Settings, Test Print,
print one combined label, and scan both at the register.

---

### U-029 — Link to the store's POS

**Status: on `main`; installed and paired at the store on 2026-11-30 (see "Installed"
at the end of U-030).** What follows is how it stood before that. Written on a PC
without Python, so nothing here was run by hand: the automatic tests on GitHub are the only running it has
had. The window parts were never looked at by a person. It has never talked to the real
POS. See "Not tested" below before installing it.

**Why (owner, 2026-11-28).** The store now has its own POS (the `aaojee-pos` project),
which can answer other PCs on the store's network. The owner asked for the label PC to
tell it what is printed, so the POS knows how many containers of each dish were made, and
for the price of a dish to be kept in one place, the POS. This reverses three things the
handoff document lists as never to be built ("No POS integration", "No inventory", "No
network"); that list was written when the POS was the old closed one.

What the POS expects and answers is written down in the POS project:
`docs/label-link.md` (the authority for everything below) and
`docs/discovery/label-maker.md`.

**The one rule above all the others.** Printing never waits for the POS and never fails
because of it. POS off, unplugged, slow, giving a wrong answer, this PC no longer
accepted: labels print exactly as before, and what could not be sent is sent later.
Everything that talks to the POS runs on a background thread; the print path only reads
what is already in memory.

**Off unless paired.** A program that was never paired makes no request, starts no
thread, writes no file and shows nothing new except one menu entry (Settings → Link to
the POS…). The two new database columns are added either way (see "Database").

**What it does once paired.**

1. **Pairing, once** (Settings → Link to the POS…, behind the manager PIN). The person
   types the main register's address and the 8-digit code its screen shows for ten
   minutes. The program reads the certificate the register shows, takes its SHA-256
   fingerprint, and sends a proof that it knows the code and saw that certificate
   (HMAC-SHA256, the code as the key, the fingerprint as the message). The code itself
   is never sent. The register answers with a key. From then on every request goes to
   that address with the key, and **only if the certificate's fingerprint is the one
   kept**: the register's certificate is its own, so it is not checked by name or by
   authority. A different certificate gets nothing, not even the key.
   **Changed by U-030:** the proof is no longer sent straight away. The window first
   shows how the certificate begins, and a person compares it with the register's
   screen.
2. **After every print**, in the background, the print history rows not yet sent go to
   the POS (`POST /v1/labels/prints`, 500 at a time). Every row is sent as it is; the POS
   decides which are containers of a dish. Rows are marked sent
   (`print_history.sent_at`) only when the POS answered for them. Anything else leaves
   them waiting; they are tried again after the next print and every 3 minutes.
3. **"Print again (do not count)"**: a tick box beside Test Print, for a label that tore
   or smudged. The next print is stored with `reprint` = 1, which the POS does not
   count. The tick is for one print: it clears itself after that print and when another
   product is opened. The Print Queue and Test Print are never reprints.
4. **The price lives in the POS.** For a product the POS knows, the POS's price is the
   one on the label, the preview, the card ("$4.49 (POS price)"), the product list and
   the print history. On the Edit Products screen the price box is read-only with "The
   price comes from the POS." The last price given is kept on this PC; when the POS
   cannot be reached it is still printed, and the card says "(last POS price: POS not
   reached)". Prices are asked for when the program starts, when a product is opened,
   and every 3 minutes.
5. **The fridge.** The card of the selected dish shows "In the fridge: 7 left · take
   out today: 3" as the POS has it (`GET /v1/dishes`). Nothing is shown when the POS
   cannot be reached or its last answer is more than 10 minutes old.

**Decisions made here that the owner may want different.**

- **History from before pairing is never sent.** At the first pairing the newest print
  id is written down (`send_after_id`) and only later prints are sent, so the POS does
  not take months of old labels as stock. Old rows are not touched. If this PC is paired
  *again* without the link having been removed (the register refused its key, or got a
  new certificate), the prints made in between are still waiting and **are** sent. After
  "Remove the link", prints waiting are dropped and a later pairing starts counting
  afresh.
- **Where the key is kept:** `pos_link.json` beside the program, as plain text (like
  `settings.json`; not in Git, see `.gitignore`). Anyone who can copy the program folder
  can copy the key. It is in its own file, not in `settings.json`, so copies of the
  settings made for other reasons do not carry it, and not in `products.db`, so File →
  Export never carries it. The kept prices and the highest print id sent are in
  `pos_link_cache.json`.
- **"Before a print"** in the POS document is read as: the newest price *already known*
  is applied at the moment of printing. The program does not ask and wait at that
  moment, because printing must never wait. A price changed at the POS therefore reaches
  the labels when the product is next opened (if the POS answers before Enter is
  pressed) or within 3 minutes.
- **The product's own price is not overwritten.** The POS's price is shown and printed,
  but Save does not write it into the product, so removing the link brings the old
  prices back. Tools → Change Prices… still changes those own prices, which are not
  printed for products the POS knows.
- **Not taken from the POS:** the price of an item the POS sells **by weight** (its
  price there is per pound, not for the package) and of an item whose POS price is
  **0.00**. Those keep this program's own price and an editable box.
- **A product with no price of its own** that the POS knows now prints the POS's price.
- **The fridge is on the card, not in the product list.** The list has no room for
  another column without cutting off names. Only the selected dish's figures are shown.
  A dish the POS does not list shows "In the fridge: none".
- **Print ids never repeat.** The POS takes each print id once. File → Restore from
  Backup winds the id counter back, and the next prints would repeat ids the POS has
  seen and be silently ignored. The highest id sent is therefore also kept outside the
  database, and the counter (`sqlite_sequence`) is moved up to it at start and after a
  restore. Only the counter is changed, never a row.
- **Pairing waits for the POS** (at most about 16 seconds, the window not responding
  meanwhile). It is the only thing that does. (Since U-030 that is two waits of at most
  8 seconds each, one before the question and one after it.)
- **Wording on screen:** "Link to the POS…", "Print again (do not count)", "(POS
  price)", "(last POS price: POS not reached)", "The price comes from the POS.", "In the
  fridge: 7 left · take out today: 3". All in `app_window.py` and `pos_link_window.py`.

**Database (schema v3).** Two columns are added to `print_history`, the same way
columns were added to `products` for schema v2: `sent_at TEXT` (NULL = not sent) and
`reprint INTEGER NOT NULL DEFAULT 0`. Nothing is rewritten or dropped. The first time the
new program opens the store's database it saves `backups/premigration_v3_<timestamp>.db`
first. The older program opens a v3 database without trouble (it does not look at the
new columns).

**Files.**
- `source/pos_link.py` (**new**, no window code, standard library only): `PosLink`
  (`pair()`, `unpair()`, `send_prints()`, `refresh_prices()`, `price_for()`,
  `refresh_dishes()`, `dish_for()`, `protect_print_ids()`, the worker: `start()`,
  `poke()`, `run_jobs()`), `https_request()` (the one function that touches the
  network), `pairing_proof()`, `print_payload()`, `clean_address()`.
- `source/pos_link_window.py` (**new**): `PosLinkDialog`.
- `source/app_window.py`: the "link to the POS" block of `_pos_…` methods, each of which
  catches its own errors; one call each in `__init__`, `_load_product()`,
  `_clear_form()`, `_update_card()`, `_on_save()`, `_print_product()`,
  `_print_label_type()`, `print_queue_items()`, `_on_restore()`, `_on_close()`; the
  price column of the list; the tick box beside Test Print; the menu entry.
- `source/database.py`: `_ADDED_HISTORY_COLUMNS`, `_init_db()`, `log_print()`
  (`reprint`), `SCHEMA_VERSION = 3`.
- `tests/test_pos_link.py`, `tests/test_pos_link_gui.py`, `tests/pos_fake.py` (**new**);
  `tests/helpers.py` (the new window's message boxes are answered by the test).
- `.gitignore`: `pos_link.json`, `pos_link_cache.json`.
- `USER_GUIDE.txt`: "LINK TO THE POS".

**Labels.** No label changed: the "labels unchanged" check passes without
`[label change]`. `label_renderer.py` and `barcode_engine.py` were not touched.

**Tested (automatic, on GitHub; the POS is played by `tests/pos_fake.py`).**
- The proof against a vector computed outside the program; the fingerprint; the address
  and code as typed.
- The request for a print: field names exactly as the POS document gives them.
- Pairing: what is kept, a wrong code, nobody at the address, something that is not the
  register; history from before pairing never sent; pairing again sends what waited;
  removing the link.
- Prints: marked sent only when answered; no answer, an error, or an answer that is not
  the POS's leaves them waiting; 500 at a time; a row sent twice is taken once; a
  restored backup never repeats an id.
- Prices: kept, used when the POS cannot be reached, kept over a restart; a code the POS
  forgets; by-weight and 0.00 items; 2,000 codes at a time.
- The fridge: shown only while the POS answers; an old answer is not shown.
- The worker: a print's poke comes back at once while the POS is slow; unsent rows are
  tried again by themselves; a fault does not stop it.
- Not paired: not one request, no thread, no file.
- The two columns: added once with a copy saved first; an older backup put back gets
  them too.
- **Real HTTPS on the test machine** (`TestRealHttps`): a certificate made for the run;
  the right fingerprint gets the key and the request; **a wrong fingerprint is refused
  before anything is sent**; pairing and a print end to end.
- The real window (`test_pos_link_gui.py`): not paired, nothing shows or runs; pairing
  and removing the link in the window; the POS's price shown, printed and recorded; a
  price changed at the POS; POS out of reach, printing goes on with the last price and
  no message; "Print again"; the queue; Save keeps the product's own price.
- Full suite: 169 tests (118 before, 51 new). First GitHub run of the branch
  (46311406215, commit `03edf7f`): all passed, 1 skipped as before (the window-resize
  test, so the real-HTTPS tests did run), all 7,158 label renders identical, `.exe`
  built. The `.exe` from that run was not started; its list of contents names the HTTPS
  parts (`_ssl.pyd`, `libssl`, `libcrypto`) and `pos_link`.
- The pre-commit check (`.githooks/pre-commit`) could not run where this was written
  (no Python there); GitHub ran the same tests and the label check.

**Not tested. Nobody has done any of this.**
- **The real POS.** Every test uses a stand-in written from the POS's documents and
  code. The first real pairing is the first time the two programs meet.
- **A person at the screen.** The new window, the tick box beside Test Print, the note
  under the price box and the longer lines on the card have been checked by tests for
  what they say, not for how they look or whether they fit on the store's screen.
- **The built `.exe`.** GitHub builds it, but the tests run the source, not the `.exe`.
  That the `.exe` can make an HTTPS connection has not been checked.
- A real network: a slow or dropping connection, a firewall on the POS PC.

**Before pairing at the store** (the POS document, section 5): the two programs must
agree on what each code means. In September 23 label codes meant a different product in
the POS and 103 prices differed (U-021). Once paired, the POS's price is the one printed
for every code it knows, right or wrong. Export the label PC's database, have the
differences listed against the POS's item file, and decide each one first.

**First day checks, when it is installed and paired.**
- Print one label with the POS switched off or unplugged: it prints at once.
- Print a dish label; at the POS, Menu > Reports > Dishes shows it.
- Tick "Print again (do not count)", print: the POS's count does not move.
- Change a dish's price at the POS, open the dish here: the card shows the new price.
- Settings → Link to the POS… says "Every print has been sent."

**Turn off.** Settings → Link to the POS… → Remove the link… The program is then as it
was. Or switch the label PC off at the main register (the program says "Pair again" in
that window and goes on printing). To take the code out: `git revert` the U-029
commits; the database can stay as it is.

---

### U-030 — Pairing with the POS: the certificate is compared by a person first

**Status: on `main` with U-029; installed at the store on 2026-11-30 (see "Installed"
below).** What follows is how it stood before that. Like U-029 it was written
on a PC without Python: the automatic tests on GitHub are the only running it has had,
nobody has looked at the new screen, and it has never talked to the real POS.

**Why (the POS project, `docs/decisions/016-the-store-service.md`, section 6, found
2026-11-29).** As U-029 was first built, Pair asked "who is there?", took the
fingerprint of whatever certificate answered, and at once sent the proof of the 8-digit
code made with that fingerprint. The code itself never crossed the network, but a proof
can be tried against all hundred million codes in seconds. So someone already on the
store's network, answering in the register's place at the minute of pairing, could show
this PC their own certificate, take the proof, work the code out, and pair with the real
register themselves. The label PC would then be talking to them. Pairing happens a
handful of times ever, and the fix is cheap: the register's screen already says how its
certificate begins, so a person compares.

**What it does now.** Pairing is two steps with a person in between.

1. **Pair** (or **Pair again**): the address and the code are checked for bad typing,
   and this PC asks the address "who is there?" (`GET /v1/hello`, no key). **Nothing
   made from the code is sent**: the method that does this step is not even given the
   code.
2. The window shows, in place of the two boxes:

   > The PC that answered at https://192.0.2.10:8443 shows a certificate that begins:
   >
   > **0123 4567 89ab cdef**
   >
   > Look at the main register: Menu > Settings > Phones and devices. At the top it says
   > “Its certificate begins” and then four groups like these.
   >
   > **Are these the same?**  [ They are the same ]  [ They are different ]
   >
   > Nothing has been sent yet. If they are different, do not go on.

   The digits are written exactly as the register writes them: the first sixteen of
   the fingerprint, in lower case, in fours with one space between (the POS's
   `Host.cs`, `ServiceView`, shown by `counter.js` as "Its certificate begins …").
3. **They are different**: pairing stops. Nothing more is sent and nothing is kept; a
   link that was already there stays exactly as it was. The window says "Pairing was
   stopped. Nothing was sent. The address may be wrong, or something other than the
   main register answered. Check the address and try again."
4. **They are the same**: only now is the proof sent, and only over a connection to a
   PC that shows that very certificate (all 64 digits of the fingerprint, not just the
   sixteen shown). If another certificate answers this time, nothing is sent and the
   window says "The PC that answered this time did not show the certificate you
   compared. Nothing was sent. Check the address and try again."

Everything else about the link is as U-029 left it.

**Decisions made here that the owner may want different.**

- **Every pairing is compared, also "Pair again" with the certificate already kept.**
  It could be argued that a certificate this PC has kept since an earlier pairing needs
  no second look. It is asked all the same, because the kept fingerprint is only as
  good as its history: a link made with the first build of U-029 was never compared by
  anyone, and `pos_link.json` is a plain file. Pairing is rare; one rule ("Pair always
  asks") is easier to rely on than two.
- **A wrong code costs a second look.** The register only says the code is wrong after
  the proof is sent, which is after the comparison. Typing the code again and clicking
  Pair asks the question again.
- **The question is in the same window**, not a pop-up, with the digits in large
  fixed-width type. Neither answer is the default button, and Enter does nothing while
  the question is open, so a key held down cannot answer for the person. Close (or Esc)
  while the question is open sends nothing.
- **The register is often not in sight of the label PC.** The help text in the window
  and the user guide now say to note how the certificate begins along with the address
  and the code. It is not a secret; a note or a photo of the register's screen will do.
- Sixteen digits are compared by eye, as on the iPhone app (`docs/ios-app.md` in the
  POS project); the connection is then held to all 64.

**Files.**
- `source/pos_link.py`: `PosLink.look()` (**new**: step 1, returns a `Seen` with
  `address`, `fingerprint` and `shown`), `PosLink.pair()` (now takes the compared
  fingerprint and no longer asks "hello" itself; calling it without one is an error),
  `fingerprint_shown()`, `checked_address()`, `checked_code()`, the sentences
  `NOT_THE_ONE_COMPARED` and `NOT_COMPARED`.
- `source/pos_link_window.py`: `PosLinkDialog._pair()` (step 1), `_same()`,
  `_different()`, the question's frame and wording.
- `source/app_window.py`: `pos_pair()` passes the compared fingerprint on.
- `tests/test_pos_link.py`, `tests/test_pos_link_gui.py`, `tests/pos_fake.py`
  (`FakeRegister.screen_says()`: the register's line, built the way the POS builds it).
- `USER_GUIDE.txt` ("LINKING"), `DEVELOPING.md` (the test table).

**Labels.** No label changed; `label_renderer.py` and `barcode_engine.py` were not
touched.

**Tested (automatic, on GitHub).**
- The digits shown: against fixed examples, in lower case whatever is given, and equal
  to the stand-in register's "Its certificate begins …" line.
- The first step sends one request with no body and no key, keeps nothing, writes no
  file; **"They are different": no proof is sent, the register's code is never tried,
  `pos_link.json` is not written**, and nothing happens afterwards or after a restart.
- **A certificate that changes between the look and the proof gets no proof** (the
  stand-in register, an injected transport that changes it at the second connection,
  and real HTTPS on the test machine with a certificate made for the run): the
  wrong-certificate error, nothing reached the server, not paired, no file.
- `pair()` without a whole compared fingerprint (nothing, the sixteen digits only, a
  digit short or long, not hex) is refused before anything is sent; with one in
  capitals the proof is the same and goes pinned to it.
- "Pair again": the same question, asked without the key; "different" leaves the link
  file byte for byte as it was; "the same" pairs and keeps the kept prices.
- The real window: both answers; Enter while the question is open; a late click on
  either answer; another certificate after "the same"; bad typing or nobody at the
  address asks no question; "Pair again" on a paired program.
- Full suite: 182 tests (169 before, 13 new). GitHub run 46331597459 (commit
  `7fcbc21`): all passed, 1 skipped as before (the window-resize test; the count shows
  the real-HTTPS tests ran), all 7,158 label renders identical, `.exe` built. The
  `.exe` from that run was not started.
- The pre-commit check could not run where this was written (no Python there); GitHub
  ran the same tests and the label check.

**Not tested. Nobody has done any of this.**
- **A person at the screen**: how the question looks, whether the large digits fit and
  read well on the store's screen, whether the wording is understood.
- **The real register's screen** beside it. The format was read from the POS's code,
  not from its screen.
- Everything U-029 lists as not tested.

**First day check, at pairing.** The sixteen digits in this window and the line "Its
certificate begins …" at the register are the same, group for group. If they are not,
click "They are different" and do not go on.

**Turn off.** Not meant to be. `git revert` the U-030 commit brings back pairing without
the question.

**Installed (U-029 and U-030)** 2026-11-30, 02:02. GitHub run 46369273754 of `f22c81d`
(all tests and the build passed) was downloaded. The download matched the digest GitHub
lists for the artifact, and the `.exe` was checked to bundle Python 3.13 / Tk 8.6, the
sv-ttk theme, the HTTPS parts and `pos_link`. It was copied into the store's program
folder ("Aaojee Label Program (2)") as `AaojeeLabels.exe`; the previous `.exe` was kept
as `AaojeeLabels_before_U-029.exe`. The `.exe` that `update_and_build.bat` had built in
the Git folder that night (Python 3.14) was not used and not started.

The database was copied first
(`backups/before_U-029_schema3_products_20261130_020121.db`), and the program saved its
own `backups/premigration_v3_20261130_020323.db` at its first start. After the upgrade
to schema v3 every product row and all 869 print history rows were the same as in the
copy. The window opened with 452 products (2 more in the Trash), and Settings showed
"Link to the POS…". To go back: close the program and rename the two `.exe` files the
other way round; the database can stay as it is.

**Paired** by the owner at the screen the same night (`pos_link.json` written 02:13),
who then reported "it works". The first two prints after pairing (ids 870 and 871,
02:15 and 02:16) are marked sent; the 869 earlier ones were not sent, as intended. The
POS gave prices for 435 of the 451 products not in the Trash at 02:17.

**Prices: decided, closed.** For 103 of those 435 the POS's price is not the product's
own, and since pairing it is the POS's price that is printed. 103 is also the number
U-021 found in September. **Decided by the owner on 2026-11-29 (recorded here
2026-11-30): where a price differs, the POS wins. The link stays paired.** The dev PC
checked all 103 against the POS's sales: 97 had no label printed in ten weeks, and for
the six that had, the register always sold at the POS's price. This settles "Before
pairing at the store" under U-029 as far as prices go. The 103, as they stood at
pairing, are listed in `pos_price_differences_2026-11-30.txt` in the store's program
folder (store data: not in Git).

**Still open.**
- **Codes that mean another product in the POS.** 40 dormant codes (24 by name, 16 by
  size; counted on the dev PC) are still to be put right. A label printed for one of
  them carries the price of the POS's product. A guard for them is under discussion;
  nothing is built. For scale, the list made at pairing has 99 products whose POS name
  is not the label's name at the same code, most of them spellings, and among them
  400900 AAOJEE SANDWICH (0.99), which is DEEP TANDOORI NAAN (48.00) in the POS, 603500
  FURFUR 14 OZ (2.49), which is GREEN CARDAMOM 2LB (47.99), and 558100 PISTACHIO 4 LB
  (20.99), which is PISTACHIO KERNEL 100 GM (3.99). Whether those three are among the
  40 was not checked here.
- **The first-day checks** under U-029 and U-030, other than the two prints marked
  sent: not reported.

---

### U-031 — The POS's price is not used when the POS has another product at the code

**Status: on the branch `other-product-guard` only. Not merged, not installed.** Written
on the POS project's development PC, which has no Python: the automatic tests on GitHub
are the only running the Python has had, and nobody has looked at the new note on the
screen.

**Why.** The two programs were filled in separately. When the label PC was paired
(2026-11-30) the POS knew 435 of the 451 products, and for some of those codes it has
another product altogether: 400900 is AAOJEE SANDWICH (0.99) here and DEEP TANDOORI
NAAN (48.00) at the POS; 558100 is PISTACHIO 4 LB (20.99) here and PISTACHIO KERNEL
100 GM (3.99) there. Since U-029 the POS's price is printed for every code the POS
knows, so a label printed for such a product carried the other product's price. None of
those labels was printed in the ten weeks of print history, which is why pairing went
ahead; but nothing stopped one. The owner's rule stays as it was: **where a price
differs for the same product, the POS wins.** This entry is about codes where it is not
the same product.

**What it does.** `pos_link.other_product(name, size, pos_name, pos_size)` answers
"name", "size" or "" from the two names and sizes, which is all there is to compare:

- **Name.** The words of each name (capitals, weights taken out, nothing under three
  letters). Two words are the same word when one starts with or contains the other
  (VEG / VEGETABLE, JAMUN / GULABJAMUN) or when they are spelled nearly alike, with
  doubled letters counted once (DAAL / DAL, MOUSSE / MOOSE, PAPRIKA / PEPRIKA). The
  names are the same product when every word of the shorter name is found in the longer
  one (KALA CHANNA / KALA CHANNA COOKED, ROCK SUGAR / THREE RIVERS ROCK SUGAR), or when
  the two names run together are nearly alike (MATER SOYA WADI / MATTAR SOYA WADI).
  Otherwise it is another product: PLAIN PALAK / PALAK ALOO, KAJU PISTA BURFI / KAJU
  BADAM BURFI, KALA JEERA / KALA JAMUN.
- **Size**, only when the names agree and both sides give a weight: another product
  when no weight on one side is within a quarter of a weight on the other. 14 OZ and
  1 LB, 450 GM and 1 LB, 8 OZ and 7 OZ are one package; 1 LB and 3 LB, 3 LB and 4 LB,
  4 LB and 100 GM are not. A dish has no size here, so nothing is compared.
- A name or size missing on either side says nothing: the POS's price is used as before.

When the answer is not "", `PosLink.price_for(code, name, size)` gives no price, so
everything that took the POS's price takes the product's own: the label, the preview,
the card, the product list, the queue, and what is written to the print history. The
Price box can be typed in again, and under it the program says "The POS has another
product at this code: DEEP TANDOORI NAAN, 48.00.  This program's own price is printed."
The card says "(own price: the POS has another product at this code)". Settings → Link
to the POS… says how many products this is ("38 products keep their own price: the POS
has another product at their codes."). When the item is put right at the POS, the next
round of prices (three minutes at most) takes the POS's price again by itself.

**Measured on the store's data** (the export of 2026-11-29 against the POS's item file,
with a line-for-line port of the rule on the development PC, since there is no Python
there): of 434 products whose price came from the POS, 38 are another product at the
POS (24 by name, 14 by size) and keep their own price; one of the 24 is the second DAHI
VADA, since moved to the Trash. For the other 396 the POS's price is printed as before,
76 of them at a price that differs from the product's own. The three named at pairing
(AAOJEE SANDWICH, FURFUR, PISTACHIO 4 LB) are among the 38.

**What it does not do.**
- **It does not change what the register rings up.** A label printed for one of these
  products still scans as the POS's product, at the POS's price, as it did before the
  two programs were linked. The guard only stops the label from carrying a price that
  belongs to another product. The cure is at the POS (correct the item) or here (give
  the product a barcode number of its own).
- **Prints are reported as before.** A dish label printed for such a code is still sent
  to the POS, which counts it as a container of *its* product at that code. One dish is
  affected today (PLAIN PALAK, which is PALAK ALOO at the POS; not printed in ten
  weeks). Holding such prints back, or having the POS compare the names, is not built.
- **It can be wrong both ways**, because names are all it has. A product whose two
  names share no word keeps its own price though it is the same product (the note on
  the screen says so, and correcting either name cures it). Two different products
  with the same name and no size to compare are taken as the same.

**Files.**
- `source/pos_link.py`: `other_product()` with `_name_words()`, `_weights()`,
  `_same_word()`, `_squeezed()`; `PosLink.price_for()` (now also takes the product's
  name and size), `PosLink.other_at()`, `PosLink.others_count()`, one more line in
  `status_lines()`. Standard library only (`difflib`, `re`).
- `source/app_window.py`: `_pos_price()` (now given the product, not the barcode),
  `_pos_other()`, `_pos_apply_price()`, `_pos_show_price_box()`,
  `_pos_card_price_words()`, `_pos_other_item`.
- `tests/test_pos_link.py` (`TestOtherProduct`, one more test in `TestPrices`),
  `tests/test_pos_link_gui.py` (one more test in `TestWindowPaired`).
- `USER_GUIDE.txt` ("PRICES WHILE LINKED"), `DEVELOPING.md` (the test table).

**Labels.** No label changed; `label_renderer.py` and `barcode_engine.py` were not
touched. Not paired, nothing here runs.

**Tested (automatic, on GitHub).** Run 46375434867 of commit `cf48532`, 2026-11-30:
186 tests passed (1 skipped, as before), all 7,158 label renders identical to the commit
before, and the `.exe` built. The tests passed on the first run. **Not tested:** the
new note on a real screen, and the real POS's answers (the rule was checked against the
store's data only through the port described above).

**Undo.** `git revert` the U-031 commit: every product the POS knows prints the POS's
price again.

---

## Rolling back

**Undo the UI overhaul (U-014 – U-017), keeping everything else:** find the commit with
`git log --oneline` and run `git revert <commit id>`, then rebuild. Without Git: copy
`upgrade_snapshots/2026-09-17_before-ui-overhaul/source/*.py` over `source/` and rebuild. The
database is unaffected.

**Undo only U-007 – U-013 (keep U-001 – U-005):**
1. Close the program.
2. Copy the `.py` files from `upgrade_snapshots/2026-09-17_before-features-7-13/source/` over
   `source/`.
3. Delete these new files from `source/`: `allergens.py`, `categories.py`, `print_history.py`,
   `trash_window.py`, `price_tools.py`.
4. Run `build.bat`.

The database can stay as it is: the older code works with schema v2. Before going back, **empty
the Trash**, because the older code shows trashed products as normal ones. To also put the data
back exactly as it was, restore `upgrade_snapshots/2026-09-17_before-features-7-13/products.db`
with File → Restore from Backup. That copy is from just before these features; later edits are
lost.

**Undo everything back to before U-001:**

The source as it was before U-001–U-005 is saved in:

```
upgrade_snapshots/2026-09-17_before-upgrades-1-5/
    source/   (all .py files + AaojeeLabels.spec)
    build.bat
    USER_GUIDE.txt
```

To undo all five:
1. Close the program.
2. Copy the `.py` files from the snapshot's `source/` over `source/`.
3. Delete `source/manager_lock.py` and `source/print_queue.py`.
4. Run `build.bat`.

`products.db` is not changed by U-001–U-005 (no schema change). U-006 changed product data only — undo it separately (see U-006). You can leave
`print_queue.json`, `manager_pin_hash` and `print_at_printer_dpi` in `settings.json`; the old
version ignores them.

## After rebuilding — first-day checklist

- [ ] Test Print → scan at POS → correct item (U-005).
- [ ] Printed barcode label matches an old one in position and size (U-005).
- [ ] Scan an existing label into the Search box → product opens (U-001).
- [ ] Queue 2 products at qty 1 → Print All → both print (U-002).
- [ ] Edit a price, click another product → the warning appears (U-004).
- [ ] If using a PIN: set it, write it down somewhere safe, confirm Settings asks for it (U-003).
- [ ] Open a cooked product, add Allergens + Net Wt, check the Ingredients and Combined previews,
      print one ingredient label (U-007 / U-008).
- [ ] Print something, then File → Print History… shows it (U-009).
- [ ] Duplicate a product, give it a size, Save; add its new barcode to the POS (U-010).
- [ ] Tools → Change Prices…: preview only, then Close without applying (U-011).
- [ ] Delete a test product, restore it from File → Trash… (U-012).
- [ ] Click the Price heading to sort; try Show: Sweets / Spices / Dry Goods (U-013).
- [ ] Program opens full screen on **Print Labels**. Type a name → Enter → type 1 → Enter prints
      one barcode label (U-014 / U-017).
- [ ] Scan a label: the product opens and the cursor stays in Search (U-001 / U-017).
- [ ] If a PIN is set: the Edit Products tab asks for it; Spacing / Side Margin are in Settings (U-014).
- [ ] The window looks like Windows 11 (rounded, light controls). If it looks like the old grey
      theme, `sv-ttk` didn't install; re-run `build.bat` with internet (U-016).
- [ ] Double-click `run_tests.bat` once on the store PC: all tests pass (U-019). (This needs
      Python on the store PC. Skip it if the `.exe` was downloaded from GitHub; GitHub already
      ran the tests.)
- [ ] The product list shows **446** products. Search `LOBIA`: one product, barcode 100009, with
      ingredients. Search `ROCK SUGAR`: it's there (a cashier's product) (U-020).
- [ ] Open MAKHANI PANEER: the card says `CONTAINS: MILK`; print one Ingredients label and one
      Combined label and check the CONTAINS line is under the ingredients, bold (U-023).
- [ ] Open ALOO MATTAR: no CONTAINS line and no warning (no major allergens) (U-023).
- [ ] `apply_allergens.py --check --db …` says CHECK PASSED (U-023).
- [ ] Update the Index statuses above to **Live**.
