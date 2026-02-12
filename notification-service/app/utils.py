import uuid


def uuid4_hex() -> str:
    """Generate a UUID4 and return it as a hex string."""
    return uuid.uuid4().hex

