"""
A stand-in for the main register's store service, for the POS link tests (U-029, U-030).

It answers the label PC's requests the way the POS does (the POS repository's
docs/label-link.md, StoreService.cs and DishRules.cs), with no network: an
instance is given to PosLink as its transport, or put in place of
pos_link.https_request.  test_pos_link.py also puts it behind a real HTTPS
server on this PC.

Everything here is made up: the fingerprint is not a real certificate's, the
address is one reserved for examples, and the key opens nothing.
"""

from __future__ import annotations

import json

import helpers  # noqa: F401  (puts source/ on the path)
import pos_link

FINGERPRINT = "0123456789abcdef" * 4
ADDRESS = "https://192.0.2.10:8443"
CODE = "12345678"
KEY = "made-up-key-for-the-tests"


def item(name: str, cents: int, size: str = "16 OZ", by_weight: bool = False,
         still_sold: bool = True) -> dict:
    """An item as the POS's price answer describes it (the code is added when asked)."""
    return {"name": name, "size": size, "priceCents": cents, "byWeight": by_weight,
            "stillSold": still_sold}


def dish(code: str, name: str, left: int, take_out: int = 0, made: int = 0, sold: int = 0,
         tomorrow: int = 0, size: str = "16 OZ") -> dict:
    """A dish as GET /v1/dishes lists it."""
    return {"code": code, "name": name, "size": size, "left": left, "madeToday": made,
            "soldToday": sold, "takeOutToday": take_out, "expiresTomorrow": tomorrow}


def is_dish(p: dict) -> bool:
    """The POS's rule for which prints are containers of a dish (DishRules.IsDish)."""
    return (p["labelType"] in ("Barcode", "Combined") and p["source"] != "Test Print"
            and p["reprint"] is not True and 1 <= p["copies"] <= 999
            and p["dateLine"].lstrip().lower().startswith("best by")
            and p["code"].strip() != "")


class FakeRegister:
    def __init__(self):
        self.fingerprint = FINGERPRINT
        self.pairing_code: str | None = CODE    # None = no pairing is open at the register
        self.key = KEY
        self.down = False                       # True = nothing answers
        self.items: dict[str, dict] = {}        # code -> item(...)
        self.dishes: list[dict] = []
        self.prints_answer = None               # (status, dict or text) to answer prints with instead
        self.calls: list[tuple] = []            # every request tried: (method, path, body, key, pinned to)
        self.received: list[tuple] = []         # the ones that reached the register: (method, path, body, key)
        self.prints: list[dict] = []            # every print received, in order
        self.taken: set[int] = set()            # print ids taken as a dish or kept as "no item"

    # The transport PosLink calls (same arguments as pos_link.https_request).
    def __call__(self, address, method, path, body=None, key=None, fingerprint=None,
                 timeout=None):
        self.calls.append((method, path, body, key, fingerprint))
        if self.down:
            raise pos_link.NotReached(f"The POS did not answer at {address} (test).")
        if fingerprint is not None and fingerprint != self.fingerprint:
            raise pos_link.WrongCertificate(pos_link.OTHER_CERTIFICATE)
        self.received.append((method, path, body, key))
        status, data = self.route(method, path, body if isinstance(body, dict) else {}, key)
        return status, data if isinstance(data, str) else json.dumps(data), self.fingerprint

    def paths(self) -> list[str]:
        return [path for _method, path, _body, _key in self.received]

    def screen_says(self) -> str:
        """What the register's own screen says about its certificate (Menu >
        Settings > Phones and devices), put together the way the POS does it:
        Host.cs (ServiceView) joins the first four groups of four digits of the
        fingerprint with spaces, and counter.js writes the sentence around them."""
        f = self.fingerprint
        shown = " ".join(f[i * 4:i * 4 + 4] for i in range(min(4, len(f) // 4)))
        return "Its certificate begins " + shown + "."

    def route(self, method: str, path: str, body: dict, key: str | None):
        route = f"{method} {path}"
        if route == "GET /v1/hello":
            return 200, {"store": "TEST STORE", "version": "test", "schema": 9,
                         "time": "2026-11-29T14:00:00Z", "fingerprint": self.fingerprint}
        if route == "POST /v1/pair":
            if self.pairing_code is None:
                return 403, {"error": "No device is being paired. Start pairing at the main register."}
            proof = pos_link.pairing_proof(self.pairing_code, self.fingerprint)
            if not body.get("name") or body.get("kind") != "labels" or body.get("proof") != proof:
                return 403, {"error": "That code is not right for this register. Check the code "
                                      "and that this is the store's own network."}
            self.pairing_code = None
            return 200, {"key": self.key, "device": 3, "name": body["name"],
                         "registerNo": None, "firstReceipt": None}
        if key != self.key:
            return 401, {"error": "This device is not paired with the main register, "
                                  "or was switched off there."}
        if route == "POST /v1/labels/prints":
            if self.prints_answer is not None:
                return self.prints_answer
            prints = body.get("prints")
            if not isinstance(prints, list):
                return 400, {"error": "The request could not be read."}
            if len(prints) > 500:
                return 413, {"error": "Send 500 prints at a time at most."}
            dishes = already = not_counted = 0
            no_item: list[str] = []
            for p in prints:
                self.prints.append(p)
                if p["id"] in self.taken:
                    already += 1
                elif not is_dish(p):
                    not_counted += 1
                elif p["code"] not in self.items:
                    self.taken.add(p["id"])
                    no_item.append(p["code"])
                else:
                    self.taken.add(p["id"])
                    dishes += 1
            return 200, {"dishes": dishes, "already": already, "notCounted": not_counted,
                         "noItem": no_item}
        if route == "POST /v1/labels/prices":
            codes = body.get("codes")
            if not isinstance(codes, list):
                return 400, {"error": "The request could not be read."}
            if len(codes) > 2000:
                return 413, {"error": "Ask for 2000 codes at a time at most."}
            return 200, {"items": [dict(self.items[c], code=c) for c in dict.fromkeys(codes)
                                   if c in self.items]}
        if route == "GET /v1/dishes":
            return 200, {"day": "2026-11-29", "dishes": list(self.dishes)}
        return 404, {"error": "The main register does not know that request."}
