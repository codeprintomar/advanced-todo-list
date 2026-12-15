"""The laptop's side of the pairing code.

He asked for one code that either side can make: the phone makes it and he
pastes it into the program, or the program makes it and he pastes it into the
phone. Either way the code names one document in the Todoery project that
holds a snapshot of the phone's tasks, and the phone keeps it up to date.

Nothing here writes: this reads that one document and nothing else.
"""
import json
import random
import re
import urllib.error
import urllib.parse
import urllib.request

PROJECT = "todoery-d2594"
WEB_KEY = "AIzaSyCvJup89RlcmYafU4SPIKuPiKDBaPw27Yw"
SITE = "https://todoery.wasmer.app"
TIMEOUT = 20
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE = re.compile(r"^[A-Z0-9]{4}(?:-[A-Z0-9]{4}){3}$")


class PairError(Exception):
    """Something the pairing document said, in a shape the page can explain."""

    def __init__(self, kind, detail=""):
        super().__init__(detail or kind)
        self.kind = kind            # not_found | denied | network | server | bad_data
        self.detail = detail


def normalize(text):
    """XXXX-XXXX-XXXX-XXXX out of whatever he pasted."""
    raw = re.sub(r"[^A-Za-z0-9]", "", str(text or "")).upper()
    if len(raw) != 16:
        return str(text or "").strip().upper()
    return "-".join(raw[index:index + 4] for index in range(0, 16, 4))


def looks_like_code(text):
    return bool(CODE.match(normalize(text)))


def generate():
    """A code made here, for the phone to accept."""
    groups = []
    for _ in range(4):
        groups.append("".join(random.choice(ALPHABET) for _ in range(4)))
    return "-".join(groups)


def _url(code):
    return ("https://firestore.googleapis.com/v1/projects/%s/databases/(default)/"
            "documents/pairings/%s?key=%s"
            % (PROJECT, urllib.parse.quote(code, safe=""), WEB_KEY))


def fetch(code):
    """The snapshot the phone published under this code."""
    code = normalize(code)
    if not looks_like_code(code):
        raise PairError("bad_data", "not a code")
    request = urllib.request.Request(_url(code), headers={
        "Accept": "application/json",
        "User-Agent": "AdvancedTodoList",
    })
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise PairError("not_found", "HTTP 404")
        if error.code in (401, 403):
            raise PairError("denied", "HTTP %d" % error.code)
        raise PairError("server", "HTTP %d" % error.code)
    except urllib.error.URLError as error:
        raise PairError("network", str(getattr(error, "reason", error)))
    except ValueError as error:
        raise PairError("bad_data", str(error))

    fields = (payload or {}).get("fields") or {}
    raw = ((fields.get("snapshot") or {}).get("stringValue") or "")
    if not raw:
        raise PairError("bad_data", "the document has no snapshot")
    try:
        state = json.loads(raw)
    except ValueError as error:
        raise PairError("bad_data", str(error))
    if not isinstance(state, dict) or not isinstance(state.get("tasks"), list):
        raise PairError("bad_data", "the snapshot has no task list")
    if state.get("revoked"):
        raise PairError("revoked", "the code was cancelled")
    return {
        "tasks": state.get("tasks") or [],
        "cats": state.get("cats") or [],
        "deleted": state.get("deleted") or [],
        "rev": state.get("rev"),
        "updatedAt": state.get("at"),
    }
