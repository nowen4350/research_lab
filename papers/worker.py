"""Optional single-operation worker on the machine hosting a warehouse."""

import argparse
import json
import sys

from .catalog import Catalog
from .query import SOURCES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=SOURCES)
    parser.add_argument("index")
    parser.add_argument("database")
    args = parser.parse_args()
    task = json.loads(sys.stdin.buffer.read(65536))
    catalog = Catalog(args.source, args.index, args.database)
    try:
        result = {"response": catalog.run(task)}
    except (ValueError, LookupError) as error:
        result = {"error": str(error)}
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
