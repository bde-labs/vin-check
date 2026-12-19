import os
import sys

ALLOWLIST = b"0123456789ABCDEFGHJKLMNPRSTUVWXYZ"
VALUES = {
    **{ord(str(number)): number for number in range(10)},
    **dict(zip(b"ABCDEFGHJKLMNPRSTUVWXYZ", (1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 7, 9, 2, 3, 4, 5, 6, 7, 8, 9))),
}
WEIGHTS = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)


def main() -> int:
    args = sys.argv[1:]
    if len(args) == 1 and args[0] in ("-h", "--help"):
        print("vin-check <path>\nCheck one saved 17-character VIN using the integer remainder from 49 CFR 565.15.")
        return 0
    if (len(args) != 1 or any(char in args[0] for char in "\r\n\0")
            or (args[0].startswith("-") and args[0] != "-")):
        print("usage: vin-check <path>", file=sys.stderr)
        return 2

    path = args[0]
    try:
        mode = os.lstat(path).st_mode
        if mode & 0o170000 == 0o120000:
            print("symlink: " + path)
            return 1
        if mode & 0o170000 != 0o100000:
            raise OSError("not a regular file")
        fd = os.open(path, os.O_RDONLY)
        try:
            raw = os.read(fd, 65)
        finally:
            os.close(fd)
    except OSError:
        print("error unreadable")
        return 1

    if len(raw) > 64:
        print("error too-large")
        return 1
    if raw.endswith(b"\n"):
        raw = raw[:-1]
    if any(char not in ALLOWLIST for char in raw):
        print("error bad-char")
        return 1
    if len(raw) != 17:
        print("error bad-length")
        return 1
    remainder = sum(VALUES[char] * weight for char, weight in zip(raw, WEIGHTS)) % 11
    if raw[8] != b"0123456789X"[remainder]:
        print("error bad-check")
        return 1
    print("vin " + raw.decode("ascii"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
