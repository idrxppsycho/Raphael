"""Raphael 2.1."""

import os as _os
import sys as _sys

__version__ = "2.1.0"
APP_NAME = "Raphael"
MODEL_NAME = "raphLLM 2.0"


def _use_bundled_certs():
    """Built apps ship their own CA bundle; HTTPS needs it on Macs without Python."""
    if not getattr(_sys, "frozen", False) or _os.environ.get("SSL_CERT_FILE"):
        return
    candidates = []
    try:
        import certifi
        candidates.append(certifi.where())
    except Exception:
        pass
    base = getattr(_sys, "_MEIPASS", "")
    if base:
        candidates.append(_os.path.join(base, "certifi", "cacert.pem"))
        candidates.append(_os.path.join(base, "cacert.pem"))
    if _sys.platform == "darwin":
        candidates.append("/etc/ssl/cert.pem")
    for path in candidates:
        if path and _os.path.isfile(path):
            _os.environ["SSL_CERT_FILE"] = path
            return


_use_bundled_certs()
