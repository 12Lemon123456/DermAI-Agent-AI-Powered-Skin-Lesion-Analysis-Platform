"""Print whether a TCP port is in use (Windows/macOS/Linux)."""
import argparse
import socket
import sys


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("port", type=int)
    p.add_argument("--quiet", action="store_true")
    args = p.parse_args()
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", args.port))
        if not args.quiet:
            print(f"PORT_FREE {args.port}")
        return 0
    except OSError:
        if not args.quiet:
            print(f"PORT_IN_USE {args.port}", file=sys.stderr)
        return 1
    finally:
        s.close()


if __name__ == "__main__":
    raise SystemExit(main())
