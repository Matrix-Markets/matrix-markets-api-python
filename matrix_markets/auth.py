import hmac
import hashlib


def sign(secret: str, timestamp: str, method: str, path: str, body: str = "") -> str:
    """Generate HMAC-SHA256 signature for authenticated requests.

    message = timestamp + method + path + body
    """
    message = timestamp + method + path + body
    return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
