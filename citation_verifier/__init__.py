"""Check that every quoted passage in a document exists in its declared sources."""

__version__ = "0.1.0"

from .normalize import normalize
from .sources import Source
from .verify import DEFAULT_MIN_LENGTH, Result, check_document

__all__ = ["DEFAULT_MIN_LENGTH", "Result", "Source", "check_document", "normalize", "__version__"]
