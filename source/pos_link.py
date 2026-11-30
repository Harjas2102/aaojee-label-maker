"""
pos_link.py — The link to the store's POS (U-029).

Only when this PC has been paired with the main register (Settings → Link to
the POS…) does anything in here happen:

  * after a print, the print_history rows not yet sent go to the POS
    (POST /v1/labels/prints).  The POS decides what counts as a dish made;
  * the price of a product the POS knows is asked of the POS
    (POST /v1/labels/prices) and kept, so it can still be printed when the POS
    cannot be reached;
  * the fridge as the POS has it (GET /v1/dishes) is kept while the POS answers.

A price the POS gives is not used when the POS's item at that code is plainly
another product than this program's (another name, or the same name in another
size): other_product(), U-031.  The product then keeps its own price and the
screens say what the POS has.

Rules that hold everywhere in this module:

  * Nothing here is on the path of a print.  Requests are made by the
    background worker (or by a test); the screens only read what is already in
    memory.  POS off, slow, a wrong answer: the rows stay unsent and are tried
    again after the next print and every few minutes.
  * Not paired = nothing happens: no thread, no request, no file written.
  * The POS's certificate is its own (nobody vouches for it), so it is never
    checked by name or by authority.  Only its SHA-256 fingerprint, kept from
    the day of pairing, is compared - before the key or any data is sent.
  * On the day of pairing a person compares how that certificate begins with
    what the main register's own screen says, before anything made from the
    8-digit code is sent (U-030): look() first, pair() only after "the same".
    Someone on the store's network who answered in the register's place could
    otherwise work the code out from what was sent, and pair in this PC's place.
  * No tkinter here, and only Python's standard library.

Files beside the program (never in Git):
  pos_link.json        address, key, fingerprint, and the print id counting
                       started after.  Written when pairing, removed when the
                       link is removed.
  pos_link_cache.json  the last prices the POS gave, and the highest print id
                       it has answered for.
"""

from __future__ import annotations

import difflib
import hashlib
import hmac
import json
import os
import re
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Callable, Iterable, NamedTuple
from urllib.parse import urlsplit

DEFAULT_PORT = 8443
DEVICE_NAME = "Kitchen label PC"
DEVICE_KIND = "labels"
MOST_PRINTS = 500             # rows in one request (the POS refuses more)
MOST_CODES = 2000             # codes in one price request (the POS refuses more)
MOST_BATCHES = 40             # 20,000 rows in one round at most; the next round goes on
RETRY_SECONDS = 180           # "every few minutes": unsent rows, every price, the fridge
FRIDGE_FRESH_SECONDS = 600    # an older answer about the fridge is not shown
TIMEOUT_SECONDS = 10          # one request made in the background
PAIR_TIMEOUT_SECONDS = 8      # pairing is the only request a person waits for
DB_TIMEOUT_SECONDS = 5
MAX_REPLY_BYTES = 4_000_000
LINK_FILE = "pos_link.json"
CACHE_FILE = "pos_link_cache.json"
ALL_JOBS = ("prints", "prices", "dishes")

NOT_ACCEPTED = ("The main register no longer accepts this PC (it was switched off there, "
                "or the register has a new certificate). Pair again.")
OTHER_CERTIFICATE = ("The PC that answered is not the main register this PC was paired with "
                     "(a different certificate). Nothing was sent. Pair again.")
NOT_THE_ONE_COMPARED = ("The PC that answered this time did not show the certificate you "
                        "compared. Nothing was sent. Check the address and try again.")
NOT_COMPARED = ("The main register's certificate has not been compared yet. "
                "Nothing was sent. Click Pair and compare it first.")


class PosLinkError(Exception):
    """Something the person should be told; str() of it is the sentence."""


class NotReached(PosLinkError):
    """No answer: the POS is off, unplugged, at another address, or too slow."""


class WrongCertificate(PosLinkError):
    """The PC that answered did not show the certificate kept from pairing."""


class PosPrice(NamedTuple):
    """A price the POS gave for a code."""
    cents: int
    name: str
    size: str
    still_sold: bool

    @property
    def dollars(self) -> float:
        return self.cents / 100


class Seen(NamedTuple):
    """What the first look at an address found (PosLink.look)."""
    address: str            # as it will be kept, with https:// and the port
    fingerprint: str        # of the certificate that answered: all 64 digits

    @property
    def shown(self) -> str:
        """How that certificate begins, for a person to compare with the
        main register's screen."""
        return fingerprint_shown(self.fingerprint)


# ──────────────────────────────────────────────────────────────────────────────
# Small pure pieces
# ──────────────────────────────────────────────────────────────────────────────

def clean_address(typed: str) -> str:
    """An address as a person types it, 192.168.0.10 for example, becomes
    https://192.168.0.10:8443.  Returns an empty string when it cannot be an address."""
    a = (typed or "").strip().rstrip("/")
    if a.lower().endswith("/phone"):
        a = a[:-6].rstrip("/")
    if a.lower().startswith("http://"):
        a = a[7:]
    if not a.lower().startswith("https://"):
        a = "https://" + a
    try:
        parts = urlsplit(a)
        host, port = parts.hostname, parts.port
    except ValueError:
        return ""
    if not host or any(ch.isspace() for ch in host):
        return ""
    if port in (None, 443):
        port = DEFAULT_PORT
    if ":" in host:                         # an IPv6 address goes back in its brackets
        host = f"[{host}]"
    return f"https://{host}:{port}"


def clean_code(typed: str) -> str:
    """The digits of the code as typed ("1234 5678" is 12345678)."""
    return "".join(ch for ch in (typed or "") if ch in "0123456789")


def checked_address(typed: str) -> str:
    """clean_address(), or PosLinkError saying what to type."""
    address = clean_address(typed)
    if not address:
        raise PosLinkError("Type the main register's address as its screen shows it, "
                           "for example 192.168.0.10")
    return address


def checked_code(typed: str) -> str:
    """The eight digits of the code as typed, or PosLinkError saying what to type."""
    code = clean_code(typed)
    if len(code) != 8:
        raise PosLinkError("Type the 8-digit code the main register is showing.")
    return code


def fingerprint_of(der_certificate: bytes) -> str:
    """SHA-256 of the certificate (DER) as 64 lower-case hex digits."""
    return hashlib.sha256(der_certificate).hexdigest()


def fingerprint_shown(fingerprint: str) -> str:
    """How a fingerprint begins, written exactly as the main register's screen
    writes it after "Its certificate begins" (Menu > Settings > Phones and
    devices; the POS's Host.cs, ServiceView): its first sixteen digits, in
    lower case, in fours with one space between - "0123 4567 89ab cdef".
    A person compares the two by eye, so they must look the same."""
    text = (fingerprint or "").strip().lower()
    return " ".join(text[i * 4:i * 4 + 4] for i in range(min(4, len(text) // 4)))


def _whole_fingerprint(value) -> str:
    """*value* as a whole fingerprint (64 lower-case hex digits), or "" when it
    is not one."""
    text = value.strip().lower() if isinstance(value, str) else ""
    if len(text) != 64 or any(ch not in "0123456789abcdef" for ch in text):
        return ""
    return text


def pairing_proof(code: str, fingerprint: str) -> str:
    """What is sent instead of the code: HMAC-SHA256 with the 8 digits (as text)
    as the key and the certificate's fingerprint (as text) as the message, in hex.
    It proves this PC knows the code AND saw that very certificate."""
    return hmac.new(code.encode("utf-8"), fingerprint.lower().encode("utf-8"),
                    hashlib.sha256).hexdigest()


def print_payload(row: dict) -> dict:
    """One print_history row as the POS expects it.  Every row is sent as it is:
    which prints count is decided in the POS, not here."""
    return {
        "id":        int(row["id"]),
        "printedAt": row.get("printed_at") or "",
        "code":      row.get("barcode_number") or "",
        "name":      row.get("product_name") or "",
        "copies":    int(row.get("copies") or 0),
        "labelType": row.get("label_type") or "",
        "source":    row.get("source") or "",
        "printDate": row.get("print_date") or "",
        "dateLine":  row.get("date_line") or "",
        "reprint":   bool(row.get("reprint")),
    }


def _read_json(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_json(path: str, data: dict):
    """Written to a temp file and swapped in, so a crash can't leave half a file."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def _json_object(text: str) -> dict | None:
    try:
        data = json.loads(text) if text else None
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _is_whole(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _whole(value) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    return int(value)


def _is_paired(link: dict) -> bool:
    """A link is only used when all of it is there.  Without the id counting
    started after, old history could be sent as if it were new."""
    return (all(isinstance(link.get(k), str) and link.get(k)
                for k in ("address", "key", "fingerprint"))
            and _is_whole(link.get("send_after_id")))


def _price_entry(item: dict) -> dict | None:
    """What is kept of one item of a prices answer (None if it has no usable price)."""
    cents = item.get("priceCents")
    if not _is_whole(cents) or cents < 0:
        return None
    return {"cents": cents, "name": str(item.get("name") or ""),
            "size": str(item.get("size") or ""),
            "byWeight": item.get("byWeight") is True,
            "stillSold": item.get("stillSold") is not False}


def _kept_prices(raw) -> dict:
    if not isinstance(raw, dict):
        return {}
    return {str(code): e for code, e in raw.items()
            if isinstance(e, dict) and _is_whole(e.get("cents")) and e["cents"] >= 0}


# ──────────────────────────────────────────────────────────────────────────────
# Is the POS's item at a code plainly another product?  (U-031)
# ──────────────────────────────────────────────────────────────────────────────
# The two programs were filled in separately, and some codes mean one product
# here and another at the POS.  For those the POS's price is not this product's
# price, so it is not used.  Only names and sizes can be compared, so the test
# is deliberately a loose one: a spelling, a brand in front, a word more or
# less, 14 OZ against 1 LB are all "the same product".

SAME_WORD = 0.8       # two words this alike are one word spelled twice (PAPRIKA / PEPRIKA)
SAME_NAME = 0.8       # two names this alike, letters only, are one name (MATER SOYA WADI / MATTAR SOYA WADI)
OTHER_SIZE = 1.25     # 14 OZ and 1 LB may be one package; 3 LB and 4 LB are not

_WEIGHT = re.compile(r"(\d+(?:\.\d+)?|\.\d+)\s*(LBS?|OZ|GMS?|GRAMS?|G|KGS?)(?![A-Z])")
_GRAMS = {"LB": 453.592, "OZ": 28.3495, "G": 1.0, "KG": 1000.0}
_NOT_NAME_WORDS = frozenset({"LBS", "GMS", "KGS", "PCS", "PCE", "AND", "WITH"})


def _weights(text) -> list[float]:
    """Every weight written in *text*, in grams ("14 OZ (400 GM)" gives two)."""
    found = []
    for number, unit in _WEIGHT.findall(str(text or "").upper()):
        try:
            amount = float(number)
        except ValueError:
            continue
        unit = ("LB" if unit.startswith("LB") else "KG" if unit.startswith("KG")
                else "OZ" if unit == "OZ" else "G")
        if amount > 0:
            found.append(amount * _GRAMS[unit])
    return found


def _name_words(text) -> list[str]:
    """The words of a product's name: capitals, weights taken out, and nothing
    shorter than three letters (LB, OZ, "&", a stray letter)."""
    text = _WEIGHT.sub(" ", str(text or "").upper())
    return [w for w in re.findall(r"[A-Z]+", text) if len(w) >= 3 and w not in _NOT_NAME_WORDS]


def _squeezed(word: str) -> str:
    """*word* with a letter written twice written once: DAAL and DAL, CHANNA and
    CHANA, MOUSSE and MOOSE are spelled every which way."""
    return re.sub(r"(.)\1+", r"\1", word)


def _same_word(a: str, b: str) -> bool:
    if a == b:
        return True
    short, long = (a, b) if len(a) <= len(b) else (b, a)
    if long.startswith(short) or (len(short) >= 4 and short in long):
        return True                     # VEG / VEGETABLE, JAMUN / GULABJAMUN
    return difflib.SequenceMatcher(None, _squeezed(a), _squeezed(b)).ratio() >= SAME_WORD


def _all_found(few: list[str], many: list[str]) -> bool:
    return all(any(_same_word(x, y) for y in many) for x in few)


def other_product(name, size, pos_name, pos_size) -> str:
    """Why the POS's item (*pos_name*, *pos_size*) is plainly another product than
    this program's (*name*, *size*): "name", "size", or "" when it may well be
    the same one.  A name or a size that is missing on either side says nothing."""
    mine, theirs = _name_words(name), _name_words(pos_name)
    if mine and theirs:
        if len(mine) < len(theirs):
            same = _all_found(mine, theirs)
        elif len(theirs) < len(mine):
            same = _all_found(theirs, mine)
        else:
            same = _all_found(mine, theirs) or _all_found(theirs, mine)
        if not same:
            same = (difflib.SequenceMatcher(None, _squeezed("".join(mine)),
                                            _squeezed("".join(theirs))).ratio() >= SAME_NAME)
        if not same:
            return "name"
    here, there = _weights(f"{name or ''} {size or ''}"), _weights(f"{pos_name or ''} {pos_size or ''}")
    if here and there and all(max(x, y) / min(x, y) > OTHER_SIZE for x in here for y in there):
        return "size"
    return ""


# ──────────────────────────────────────────────────────────────────────────────
# The one function that touches the network (tests replace it)
# ──────────────────────────────────────────────────────────────────────────────

def https_request(address: str, method: str, path: str, body: Any = None,
                  key: str | None = None, fingerprint: str | None = None,
                  timeout: float = TIMEOUT_SECONDS) -> tuple[int, str, str]:
    """One HTTPS request to the main register.

    Returns (HTTP status, the answer's text, the fingerprint of the certificate
    the server showed).  With *fingerprint* given, the request - and with it the
    key - is sent only if the server's certificate is that one; otherwise
    WrongCertificate is raised and nothing has been sent.  With *fingerprint*
    None (asking who is there: PosLink.look, the first step of pairing) any
    certificate is accepted and the caller decides what to do with the
    fingerprint it gets back; nothing secret may be sent that way.

    Raises NotReached when there is no answer.
    """
    import http.client
    import ssl

    try:
        parts = urlsplit(address or "")
        scheme, host, port = parts.scheme, parts.hostname, parts.port or DEFAULT_PORT
    except ValueError:
        scheme, host, port = "", None, DEFAULT_PORT
    if scheme != "https" or not host:
        raise NotReached(f"“{address}” is not the address of a main register.")

    # The register's certificate is self-signed: it is not checked by name or by
    # authority here, only by its fingerprint just below.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False          # must come first: the next line is refused otherwise
    context.verify_mode = ssl.CERT_NONE
    connection = http.client.HTTPSConnection(host, port, timeout=timeout, context=context)
    try:
        try:
            connection.connect()
            der = connection.sock.getpeercert(binary_form=True)
        except OSError as e:                # refused, timed out, no route, TLS failure
            raise NotReached(f"The POS did not answer at {address} "
                             f"({str(e) or type(e).__name__}).") from None
        if not der:
            raise WrongCertificate("The PC that answered showed no certificate. Nothing was sent.")
        seen = fingerprint_of(der)
        if fingerprint is not None and not hmac.compare_digest(
                seen.encode("ascii"), fingerprint.strip().lower().encode("utf-8")):
            raise WrongCertificate(OTHER_CERTIFICATE)

        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if key:
            headers["Authorization"] = "Bearer " + key
        try:
            connection.request(method, path, body=data, headers=headers)
            reply = connection.getresponse()
            raw = reply.read(MAX_REPLY_BYTES + 1)
        except (OSError, http.client.HTTPException) as e:
            raise NotReached(f"The POS stopped answering at {address} "
                             f"({str(e) or type(e).__name__}).") from None
        if len(raw) > MAX_REPLY_BYTES:
            raise NotReached("The POS's answer was too long to be right.")
        return reply.status, raw.decode("utf-8", "replace"), seen
    finally:
        connection.close()


# ──────────────────────────────────────────────────────────────────────────────
# The link
# ──────────────────────────────────────────────────────────────────────────────

class PosLink:
    """Everything this program knows about, sends to and asks of the POS.

    *folder* is the program's folder (where pos_link.json lives), *db_path* the
    products database.  *transport* stands in for https_request in tests.
    *code_forms* turns any spelling of a barcode into the six digits this
    program files products under (barcode_engine.scanned_code_to_data6).
    """

    def __init__(self, folder: str, db_path: str, transport: Callable | None = None,
                 code_forms: Callable[[str], Iterable[str]] | None = None,
                 now: Callable[[], datetime] | None = None,
                 clock: Callable[[], float] | None = None):
        self._link_path = os.path.join(folder, LINK_FILE)
        self._cache_path = os.path.join(folder, CACHE_FILE)
        self._db_path = db_path
        self._transport = transport
        self._code_forms = code_forms
        self._now = now or datetime.now
        self._clock = clock or time.monotonic
        self._lock = threading.RLock()          # what is in memory; never held while a file is written
        self._file_lock = threading.Lock()      # one writer of the cache file at a time

        self._link: dict = _read_json(self._link_path)
        self._cache: dict = _read_json(self._cache_path)
        self._prices: dict = _kept_prices(self._cache.get("prices"))
        self._fridge: dict | None = None
        self._fridge_at = 0.0

        # What the screens may read at any time (no network behind any of it).
        self.online: bool | None = None     # True = the last request was answered
        self.problem = ""                   # why not, in words
        self.needs_pairing = False          # the POS refused the key or showed another certificate
        self.last_answer_at = ""
        self.local_problem = ""             # trouble with this PC's own files
        self.no_item: list[str] = []        # codes of dish labels the POS has no item for (last answer)
        self.fridge_day = ""
        self.version = 0                    # goes up whenever something above changes
        self.prices_version = 0             # goes up whenever a kept price changes
        self.retry_seconds = RETRY_SECONDS
        self._others_counted: tuple | None = None    # (prices_version, clock, how many): see others_count

        self._jobs: set[str] = set()
        self._codes: set[str] = set()
        self._busy = False
        self._generation = 0
        self._thread: threading.Thread | None = None
        self._thread_generation = -1
        self._wake = threading.Event()

    # ── pairing ───────────────────────────────────────────────────────────────

    @property
    def paired(self) -> bool:
        with self._lock:
            return _is_paired(self._link)

    @property
    def address(self) -> str:
        with self._lock:
            return str(self._link.get("address") or "")

    def look(self, typed_address: str) -> Seen:
        """The first step of pairing (U-030): ask who is at *typed_address* and
        take the fingerprint of the certificate that answers.

        Only "hello" is asked, of whoever answers, without the key.  The 8-digit
        code is not given to this method, so nothing made from it can be sent
        here; nothing is kept and nothing is changed either.  The caller shows
        Seen.shown to a person, who compares it with the main register's own
        screen, and calls pair() only if they are the same.  Raises PosLinkError
        (with a sentence for the person) when no main register answers.
        """
        address = checked_address(typed_address)
        send = self._transport or https_request
        try:
            status, text, seen = send(address, "GET", "/v1/hello", None, None, None,
                                      PAIR_TIMEOUT_SECONDS)
        except WrongCertificate:
            raise
        except PosLinkError:
            raise PosLinkError(
                f"No main register answered at {address}. Check the address, that the POS "
                "is open there, and that it answers other devices (its Settings > Phones "
                "and devices).") from None
        hello = _json_object(text)
        fingerprint = _whole_fingerprint(seen)
        if status != 200 or hello is None or "fingerprint" not in hello or not fingerprint:
            raise PosLinkError(f"Something answered at {address}, but it is not the main "
                               "register's store service.")
        return Seen(address, fingerprint)

    def pair(self, typed_address: str, typed_code: str, fingerprint: str,
             name: str = DEVICE_NAME) -> None:
        """Pair with the main register at *typed_address*, which is showing the
        8-digit *typed_code*.  *fingerprint* is the whole fingerprint look() saw
        there, and a person has said that it begins as the register's own screen
        says its certificate begins.

        The code itself is never sent, and the proof made from it goes only to a
        PC that shows that very certificate: if another one answers now,
        WrongCertificate is raised and nothing has been sent.  Raises PosLinkError
        (with a sentence for the person) and changes nothing when it does not work.

        Counting starts here: prints already in the history are never sent.  When
        this PC is paired AGAIN without the link having been removed (the register
        refused its key), the prints made in between are still waiting and are sent.
        """
        address = checked_address(typed_address)
        code = checked_code(typed_code)
        compared = _whole_fingerprint(fingerprint)
        if not compared:                    # never "whoever answers": that is look()'s question only
            raise PosLinkError(NOT_COMPARED)
        try:
            newest = self._newest_print_id()
        except sqlite3.Error as e:
            raise PosLinkError(f"The print history could not be read ({e}). "
                               "Nothing was changed.") from None

        send = self._transport or https_request
        body = {"name": name, "kind": DEVICE_KIND, "proof": pairing_proof(code, compared)}
        try:
            # Sent only to the PC that shows the certificate the person compared,
            # which is also the one the proof was made for.
            status, text, _ = send(address, "POST", "/v1/pair", body, None, compared,
                                   PAIR_TIMEOUT_SECONDS)
        except WrongCertificate:
            raise WrongCertificate(NOT_THE_ONE_COMPARED) from None
        except NotReached:
            raise PosLinkError("The main register stopped answering. Try again.") from None
        reply = _json_object(text) or {}
        if status != 200:
            raise PosLinkError(str(reply.get("error") or
                                   "The main register did not let this PC in."))
        key = reply.get("key")
        if not isinstance(key, str) or not key:
            raise PosLinkError("The main register's answer could not be read. "
                               "Is it running the newer POS?")

        with self._lock:
            old = self._link
            carried = old.get("send_after_id") if _is_paired(old) else None
            link = {"address": address, "fingerprint": compared, "key": key, "name": name,
                    "device": reply.get("device"), "paired_at": self._stamp(),
                    "send_after_id": carried if carried is not None else newest}
            try:
                _write_json(self._link_path, link)
            except OSError as e:
                raise PosLinkError(
                    f"The main register let this PC in, but the link could not be saved here "
                    f"({e}). Pair again; the unused entry can be switched off at the "
                    "register.") from None
            if old.get("fingerprint") != compared:
                self._prices = {}           # another register: its prices are asked afresh
            self._link = link
            self._fridge = None
            self.online, self.problem, self.needs_pairing = True, "", False
            self.last_answer_at = self._stamp()
            self.no_item = []
            self.version += 1
            self.prices_version += 1

    def unpair(self) -> None:
        """Remove the link.  Prints waiting to be sent are not sent later: if this
        PC is paired again, counting starts at that moment."""
        with self._lock:
            try:
                os.remove(self._link_path)
            except FileNotFoundError:
                pass
            except OSError as e:
                raise PosLinkError(f"The link could not be removed ({e}).") from None
            self._link = {}
            self._prices = {}
            self._fridge = None
            self.online, self.problem, self.needs_pairing = None, "", False
            self.no_item = []
            self.version += 1
            self.prices_version += 1
        self._save_cache()
        self.stop()

    # ── the database (print_history) ──────────────────────────────────────────

    @contextmanager
    def _db(self):
        """A connection of this module's own, closed at once (the worker runs on
        its own thread, and SQLite connections are not shared between threads)."""
        if not os.path.exists(self._db_path):
            raise sqlite3.OperationalError("the products database is not there")
        conn = sqlite3.connect(self._db_path, timeout=DB_TIMEOUT_SECONDS)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _stamp(self) -> str:
        return self._now().isoformat(sep=" ", timespec="seconds")

    def _send_after_id(self) -> int:
        with self._lock:
            after = self._link.get("send_after_id")
        return after if _is_whole(after) else 0

    def _newest_print_id(self) -> int:
        with self._db() as conn:
            row = conn.execute("SELECT COALESCE(MAX(id), 0) FROM print_history").fetchone()
        return int(row[0])

    def pending_prints(self, limit: int = MOST_PRINTS) -> list[dict]:
        """The oldest rows printed since pairing that the POS has not answered for."""
        if not self.paired:
            return []
        with self._db() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT id, printed_at, barcode_number, product_name, copies, label_type, "
                "source, print_date, date_line, reprint FROM print_history "
                "WHERE sent_at IS NULL AND id > ? ORDER BY id LIMIT ?",
                (self._send_after_id(), int(limit))).fetchall()
        return [dict(r) for r in rows]

    def waiting_count(self) -> int:
        """How many prints are waiting to be sent."""
        if not self.paired:
            return 0
        with self._db() as conn:
            row = conn.execute("SELECT COUNT(*) FROM print_history WHERE sent_at IS NULL "
                               "AND id > ?", (self._send_after_id(),)).fetchone()
        return int(row[0])

    def _mark_sent(self, ids: list[int]):
        marks = ",".join("?" * len(ids))
        with self._db() as conn:
            conn.execute(f"UPDATE print_history SET sent_at = ? WHERE sent_at IS NULL "
                         f"AND id IN ({marks})", (self._stamp(), *ids))
        newest = max(ids)
        with self._lock:
            higher = newest > _whole(self._cache.get("highest_sent_id"))
            if higher:
                self._cache["highest_sent_id"] = newest
        if higher:
            self._save_cache()

    def protect_print_ids(self) -> None:
        """Make sure a new print never gets an id the POS has already answered for.

        The POS takes each print id once.  Putting back an older copy of the
        database (File → Restore from Backup) winds the id counter back, and the
        next prints would repeat ids the POS has seen and be ignored.  The highest
        id sent is therefore also kept outside the database, and the counter is
        moved up to it.  Only the counter is touched; no row is changed.
        """
        if not self.paired:
            return
        try:
            with self._db() as conn:
                in_db = conn.execute("SELECT COALESCE(MAX(id), 0) FROM print_history "
                                     "WHERE sent_at IS NOT NULL").fetchone()[0]
                with self._lock:
                    floor = max(int(in_db), _whole(self._cache.get("highest_sent_id")))
                if floor <= 0:
                    return
                row = conn.execute("SELECT seq FROM sqlite_sequence "
                                   "WHERE name = 'print_history'").fetchone()
                if row is None:
                    conn.execute("INSERT INTO sqlite_sequence (name, seq) "
                                 "VALUES ('print_history', ?)", (floor,))
                elif row[0] < floor:
                    conn.execute("UPDATE sqlite_sequence SET seq = ? "
                                 "WHERE name = 'print_history'", (floor,))
            self.local_problem = ""
        except sqlite3.Error as e:
            self.local_problem = f"The print history could not be read ({e})."

    def _all_codes(self) -> list[str]:
        with self._db() as conn:
            rows = conn.execute("SELECT DISTINCT barcode_number FROM products "
                                "WHERE deleted_at IS NULL AND barcode_number <> ''").fetchall()
        return [r[0] for r in rows]

    def _save_cache(self):
        """Kept prices and the highest id sent.  A failure here loses nothing that
        cannot be asked again.  Never call this while holding self._lock: the file is
        written outside it, so the window never waits for the disk to read a price."""
        try:
            with self._file_lock:
                with self._lock:
                    self._cache["prices"] = self._prices
                    self._cache["saved_at"] = self._stamp()
                    text = json.dumps(self._cache, indent=2)
                tmp = self._cache_path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write(text)
                os.replace(tmp, self._cache_path)
        except OSError as e:
            self.local_problem = f"The kept prices could not be saved ({e})."

    # ── asking the POS ────────────────────────────────────────────────────────

    def _note(self, online: bool, problem: str = "", needs_pairing: bool | None = None):
        with self._lock:
            before = (self.online, self.problem, self.needs_pairing)
            self.online, self.problem = online, problem
            if needs_pairing is not None:
                self.needs_pairing = needs_pairing
            if online:
                self.last_answer_at = self._stamp()
            if (self.online, self.problem, self.needs_pairing) != before:
                self.version += 1

    def _ask(self, method: str, path: str, body: Any = None) -> tuple[int, dict | None]:
        """One request to the paired register.  Returns (status, the answer as a
        dict or None); status 0 means there was no answer.  Never raises."""
        with self._lock:
            link = dict(self._link)
        if not _is_paired(link):
            return 0, None
        send = self._transport or https_request
        try:
            status, text, _seen = send(link["address"], method, path, body, link["key"],
                                       link["fingerprint"], TIMEOUT_SECONDS)
        except WrongCertificate as e:
            self._note(False, str(e), needs_pairing=True)
            return 0, None
        except PosLinkError as e:
            self._note(False, str(e))
            return 0, None
        except Exception as e:              # whatever it was, printing is not its business
            self._note(False, f"The link to the POS failed ({type(e).__name__}: {e}).")
            return 0, None
        data = _json_object(text)
        if status == 200 and data is not None:
            self._note(True, "", needs_pairing=False)
        elif status == 401:
            self._note(False, NOT_ACCEPTED, needs_pairing=True)
        else:
            why = str(data.get("error") or "") if data else ""
            self._note(False, f"The POS answered {status}" + (f": {why}" if why else "."))
        return status, data

    # ── prints ────────────────────────────────────────────────────────────────

    def send_prints(self) -> int:
        """Send the rows not yet sent, 500 at a time.  Returns how many rows the
        POS answered for; those, and only those, are marked sent."""
        return self._send_round()[0]

    def _send_round(self) -> tuple[int, bool]:
        """(rows answered for, False if the POS did not answer)."""
        sent = 0
        if not self.paired:
            return sent, True
        for _ in range(MOST_BATCHES):
            try:
                rows = self.pending_prints(MOST_PRINTS)
            except sqlite3.Error as e:
                self.local_problem = f"The print history could not be read ({e})."
                return sent, True           # not the POS's fault: the rest of the round goes on
            if not rows:
                break
            status, data = self._ask("POST", "/v1/labels/prints",
                                     {"prints": [print_payload(r) for r in rows]})
            # Answered = the POS said what became of the rows.  Anything else
            # (no answer, an error, a page that is not the answer) leaves them unsent.
            if status != 200 or data is None or not _is_whole(data.get("dishes")):
                return sent, False
            try:
                self._mark_sent([r["id"] for r in rows])
            except sqlite3.Error as e:      # sent again next time: the POS takes a row once
                self.local_problem = f"The print history could not be written ({e})."
                return sent, True
            sent += len(rows)
            with self._lock:
                self.local_problem = ""
                no_item = data.get("noItem")
                self.no_item = [str(c) for c in no_item] if isinstance(no_item, list) else []
                self.version += 1
            if len(rows) < MOST_PRINTS:
                break
        return sent, True

    # ── prices ────────────────────────────────────────────────────────────────

    def refresh_prices(self, codes: Iterable[str] | None = None) -> bool:
        """Ask the POS for the prices of *codes* (every product's when None) and
        keep them.  A code the POS does not know (any more) is forgotten.  When the
        POS does not answer, what was kept stays.  Returns True if it answered."""
        if not self.paired:
            return False
        if codes is None:
            try:
                codes = self._all_codes()
            except sqlite3.Error as e:
                self.local_problem = f"The products could not be read ({e})."
                return True
        asked = sorted({str(c).strip() for c in codes if c and str(c).strip()})
        changed = False
        for start in range(0, len(asked), MOST_CODES):
            chunk = asked[start:start + MOST_CODES]
            status, data = self._ask("POST", "/v1/labels/prices", {"codes": chunk})
            if status != 200 or data is None or not isinstance(data.get("items"), list):
                break
            found = {}
            for item in data["items"]:
                if isinstance(item, dict) and isinstance(item.get("code"), str):
                    entry = _price_entry(item)
                    if entry is not None:
                        found[item["code"].strip()] = entry
            with self._lock:
                for code in chunk:
                    if code in found:
                        if self._prices.get(code) != found[code]:
                            self._prices[code] = found[code]
                            changed = True
                    elif code in self._prices:
                        del self._prices[code]
                        changed = True
        else:
            self._prices_changed(changed)
            return True
        self._prices_changed(changed)
        return False

    def _prices_changed(self, changed: bool):
        if changed:
            with self._lock:
                self.prices_version += 1
                self.version += 1
            self._save_cache()

    def price_for(self, code: str, name: str | None = None, size: str = "") -> PosPrice | None:
        """The price the POS last gave for *code*, or None: not paired, a code the
        POS does not know, an item sold by weight (its POS price is per pound, not
        for the package), or an item with no price in the POS.

        With *name* (and *size*), this program's own for the product, also None
        when the POS's item at that code is plainly another product (U-031): its
        price is then not this product's.  other_at() says what the POS has."""
        found = self._pos_item(code)
        if found is None or (name is not None
                             and other_product(name, size, found.name, found.size)):
            return None
        return found

    def other_at(self, code: str, name: str, size: str = "") -> PosPrice | None:
        """The POS's item at *code* when it is plainly another product than *name* /
        *size* (so its price is not used), else None."""
        found = self._pos_item(code)
        if found is None or not other_product(name, size, found.name, found.size):
            return None
        return found

    def others_count(self) -> int:
        """How many products keep their own price because the POS has another
        product at their code.  Counted again when a price changed, and at most
        every half minute (the products themselves may have been edited)."""
        with self._lock:
            kept, version = self._others_counted, self.prices_version
        now = self._clock()
        if kept is not None and kept[0] == version and now - kept[1] < 30:
            return kept[2]
        with self._db() as conn:
            rows = conn.execute("SELECT barcode_number, name, size FROM products "
                                "WHERE deleted_at IS NULL AND barcode_number <> ''").fetchall()
        count = sum(1 for code, name, size in rows
                    if self.other_at(code, name or "", size or "") is not None)
        with self._lock:
            self._others_counted = (version, now, count)
        return count

    def _pos_item(self, code: str) -> PosPrice | None:
        code = str(code or "").strip()
        if not code:
            return None
        with self._lock:
            if not _is_paired(self._link):
                return None
            entry = self._prices.get(code)
        if not entry or entry.get("byWeight") or not _is_whole(entry.get("cents")) \
                or entry["cents"] <= 0:
            return None
        return PosPrice(entry["cents"], str(entry.get("name") or ""),
                        str(entry.get("size") or ""), entry.get("stillSold") is not False)

    # ── the fridge ────────────────────────────────────────────────────────────

    def _forms(self, code: str) -> list[str]:
        forms = [code]
        if self._code_forms is not None:
            try:
                forms += [f for f in self._code_forms(code) if f and f not in forms]
            except Exception:
                pass
        return forms

    def refresh_dishes(self) -> bool:
        """Ask the POS what is in the fridge.  Returns True if it answered."""
        if not self.paired:
            return False
        status, data = self._ask("GET", "/v1/dishes")
        if status != 200 or data is None or not isinstance(data.get("dishes"), list):
            with self._lock:
                if self._fridge is not None:
                    self._fridge = None
                    self.version += 1
            return False
        fridge: dict = {}
        for raw in data["dishes"]:
            if not isinstance(raw, dict):
                continue
            code = str(raw.get("code") or "").strip()
            if not code:
                continue
            dish = {"code": code, "name": str(raw.get("name") or ""),
                    "size": str(raw.get("size") or "")}
            for field in ("left", "madeToday", "soldToday", "takeOutToday", "expiresTomorrow"):
                dish[field] = _whole(raw.get(field))
            for form in self._forms(code):
                fridge.setdefault(form, dish)
        with self._lock:
            if fridge != self._fridge:
                self.version += 1
            self._fridge = fridge
            self._fridge_at = self._clock()
            self.fridge_day = str(data.get("day") or "")
        return True

    def fridge_known(self) -> bool:
        """True while there is a recent answer about the fridge AND the POS is
        answering.  When it cannot be reached nothing is shown."""
        with self._lock:
            return (_is_paired(self._link) and self.online is True
                    and self._fridge is not None
                    and self._clock() - self._fridge_at <= FRIDGE_FRESH_SECONDS)

    def dish_for(self, code: str) -> dict | None:
        """The POS's fridge figures for *code* (left, takeOutToday, …), or None."""
        code = str(code or "").strip()
        with self._lock:
            if not code or not self.fridge_known():
                return None
            dish = self._fridge.get(code)
            return dict(dish) if dish else None

    # ── the background worker ─────────────────────────────────────────────────

    def run_jobs(self, jobs: Iterable[str] = ALL_JOBS, codes: Iterable[str] = ()) -> None:
        """One round with the POS, in the calling thread (the worker's, or a test's).
        Once the POS does not answer, the rest of the round is left for next time."""
        if not self.paired:
            return
        jobs = set(jobs)
        codes = [c for c in codes if c]
        steps: list[Callable[[], bool]] = []
        if "prints" in jobs:
            steps.append(lambda: self._send_round()[1])
        if "prices" in jobs:
            steps.append(self.refresh_prices)
        elif codes:
            steps.append(lambda: self.refresh_prices(codes))
        if "dishes" in jobs or "prints" in jobs:    # a print changes the fridge
            steps.append(self.refresh_dishes)
        for step in steps:
            try:
                if not step():
                    break
            except Exception as e:
                self.local_problem = f"The link to the POS failed ({type(e).__name__}: {e})."
                break

    def start(self) -> None:
        """Start the worker (only when paired; safe to call again)."""
        with self._lock:
            if not _is_paired(self._link):
                return
            if (self._thread is not None and self._thread.is_alive()
                    and self._thread_generation == self._generation):
                return
            self._generation += 1
            self._thread_generation = self._generation
            self._thread = threading.Thread(target=self._run, args=(self._generation,),
                                            name="pos-link", daemon=True)
            self._thread.start()

    def stop(self, wait: float = 0) -> None:
        """Stop the worker.  It is a daemon thread, so closing the program never
        waits for it; *wait* is for tests."""
        with self._lock:
            self._generation += 1
            thread = self._thread
            self._wake.set()
        if wait and thread is not None and thread is not threading.current_thread():
            thread.join(wait)

    def poke(self, *jobs: str, codes: Iterable[str] | None = None) -> None:
        """Ask the worker to do something soon.  Returns at once, always."""
        with self._lock:
            self._jobs.update(j for j in jobs if j in ALL_JOBS)
            if codes:
                self._codes.update(str(c).strip() for c in codes if c and str(c).strip())
            self._wake.set()

    def _run(self, generation: int):
        while True:
            fired = self._wake.wait(self.retry_seconds)
            with self._lock:
                if generation != self._generation:
                    return
                self._wake.clear()
                jobs, codes = self._jobs, self._codes
                self._jobs, self._codes = set(), set()
                if not fired:               # every few minutes: everything
                    jobs = set(ALL_JOBS)
                self._busy = bool(jobs or codes)
            try:
                if jobs or codes:
                    self.run_jobs(jobs, codes)
            except Exception:
                pass
            finally:
                with self._lock:
                    self._busy = False

    def wait_idle(self, timeout: float = 5.0) -> bool:
        """For tests: wait until the worker has nothing left to do."""
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            with self._lock:
                alive = self._thread is not None and self._thread.is_alive()
                if not alive or (not self._jobs and not self._codes and not self._busy
                                 and not self._wake.is_set()):
                    return True
            time.sleep(0.01)
        return False

    # ── words for the "Link to the POS" window ───────────────────────────────

    def status_lines(self) -> list[str]:
        with self._lock:
            link = dict(self._link)
            online, problem, needs = self.online, self.problem, self.needs_pairing
            answered, no_item, local = self.last_answer_at, list(self.no_item), self.local_problem
        if not _is_paired(link):
            return ["This program is not linked to the POS.",
                    "It works as it always has: nothing is sent, and prices are its own."]
        lines = [f"Linked to the main register at {link['address']} "
                 f"since {link.get('paired_at') or '?'}."]
        if needs:
            lines.append(problem or NOT_ACCEPTED)
        elif online is True:
            lines.append(f"The POS answered at {answered}.")
        elif online is False:
            lines.append("The POS cannot be reached now. Printing goes on as always; "
                         "what is waiting is sent later.")
            if problem:
                lines.append(problem)
        else:
            lines.append("The POS has not been asked yet since the program started.")
        try:
            waiting = self.waiting_count()
            lines.append("Every print has been sent." if waiting == 0 else
                         f"{waiting} print{'s are' if waiting != 1 else ' is'} waiting to be sent.")
        except sqlite3.Error as e:
            lines.append(f"The print history could not be read ({e}).")
        try:
            others = self.others_count()
            if others:
                lines.append(f"{others} product{'s keep their' if others != 1 else ' keeps its'} "
                             "own price: the POS has another product at "
                             f"{'their codes' if others != 1 else 'its code'}.")
        except sqlite3.Error:
            pass
        if no_item:
            lines.append("The POS has no item for: " + ", ".join(no_item)
                         + " (it keeps a list for the owner).")
        if local:
            lines.append(local)
        return lines
