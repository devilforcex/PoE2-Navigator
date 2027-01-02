"""Opt-in Navigator cloud transport and Windows user-scoped token protection."""
import base64
import ctypes
from ctypes import wintypes
import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ENDPOINT = "https://drusabot.pro/api/sync"
MAX_BYTES = 1024 * 1024
TOKEN = re.compile(r"[0-9a-f]{64}")
CODE = re.compile(r"[0-9a-f]{32}")


class CloudError(ValueError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(action, fields=None, token=""):
    """Never follow redirects or include credentials in a URL or error."""
    if token and not TOKEN.fullmatch(token):
        raise CloudError("Invalid device token.")
    payload = json.dumps(dict(fields or {}, action=action), ensure_ascii=False,
                         allow_nan=False, separators=(",", ":")).encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise CloudError("Profile is too large for cloud sync. Use JSON export.")
    headers = {"Content-Type": "application/json", "Accept": "application/json",
               "User-Agent": "PoE2-Navigator/0.3 (+https://github.com/devilforcex/PoE2-Navigator)"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = Request(ENDPOINT, data=payload, headers=headers, method="POST")
    try:
        with build_opener(NoRedirect()).open(req, timeout=15) as response:
            raw = response.read(MAX_BYTES + 1)
    except HTTPError as exc:
        if exc.code == 409:
            raise CloudError("The cloud profile changed. Refresh before updating.") from None
        if exc.code in (401, 403):
            raise CloudError("Device access expired or was revoked. Pair again.") from None
        if exc.code == 429:
            raise CloudError("Too many requests. Try again later.") from None
        raise CloudError("Cloud service is unavailable. Try again later.") from None
    except (OSError, URLError, TimeoutError):
        raise CloudError("Could not reach the cloud service.") from None
    if len(raw) > MAX_BYTES:
        raise CloudError("Cloud response is too large.")
    try:
        result = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeError):
        raise CloudError("Invalid cloud response.") from None
    if not isinstance(result, dict):
        raise CloudError("Invalid cloud response.")
    return result


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_ubyte))]


def _dpapi(data, decrypt=False):
    """Use Windows DPAPI for the current user, never a plaintext fallback."""
    if not data:
        raise CloudError("Empty device credential.")
    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    fn = crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p,
                   ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    fn.restype = wintypes.BOOL
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    buf = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    source, result = Blob(len(data), buf), Blob()
    if not fn(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise CloudError("Windows could not protect the device credential.")
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        kernel.LocalFree(ctypes.cast(result.data, ctypes.c_void_p))


def save_token(journal, token):
    if not isinstance(token, str) or not TOKEN.fullmatch(token):
        raise CloudError("Invalid device token.")
    protected = _dpapi(token.encode("ascii"))
    journal.put("cloud_device_token", "v1:" + base64.b64encode(protected).decode("ascii"))


def load_token(journal):
    value = journal.get("cloud_device_token", "")
    if not value:
        return ""
    try:
        if not value.startswith("v1:"):
            raise ValueError()
        token = _dpapi(base64.b64decode(value[3:], validate=True), decrypt=True).decode("ascii")
        if not TOKEN.fullmatch(token):
            raise ValueError()
        return token
    except (ValueError, UnicodeError):
        raise CloudError("The saved device credential cannot be read. Pair again.") from None


def forget_token(journal):
    journal.put("cloud_device_token", "")
