import argparse
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

ROUTE_FILE = Path(os.environ.get("ROUTE_FILE", ".inventory-route"))


def current_route():
    try:
        mode = ROUTE_FILE.read_text().strip()
    except FileNotFoundError:
        return "legacy"
    if mode not in {"legacy", "modern"}:
        raise ValueError("Invalid routing state")
    return mode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect or switch the inventory read route")
    parser.add_argument("mode", choices=["legacy", "modern", "status"])
    mode = parser.parse_args().mode
    if mode != "status":
        with NamedTemporaryFile(mode="w", dir=ROUTE_FILE.parent, delete=False) as pending:
            pending.write(mode + "\n")
        os.replace(pending.name, ROUTE_FILE)
    print(f"Inventory route: {current_route()}")
