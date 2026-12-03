"""Entry point for ``python -m citation_verifier``."""

from .cli import MODULE, main

if __name__ == "__main__":
    raise SystemExit(main(prog=MODULE))
