import random
import string

def uid(length: int = 11) -> str:
    """
    Generate a UID similar to NocoBase's uid utility.
    Default length is 11, using lowercase alphanumeric characters (0-9, a-z).
    """
    chars = string.digits + string.ascii_lowercase
    return ''.join(random.choice(chars) for _ in range(length))
