"""Rate limiting via slowapi, keyed by client IP.

Protects two things at once: the target database from being hammered with
expensive aggregate queries, and the Groq bill from an accidental (or
malicious) tight loop of requests.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
