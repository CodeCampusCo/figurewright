"""A character's cover picture, which players show in a list of figures: put into a finished VRM file, as its last image. Nothing else in the file changes.

    python3 -I tool/cover.py model.vrm cover.png
    python3 -I tool/cover.py cover.png        only asks whether the picture can be taken

A square PNG. tool/build.sh does this by itself with characters/<character>/cover.png. A file that has a cover already is refused: take one from before."""
import json, os, shutil, struct, sys, tempfile, zlib

def square(b):
    """The width of a whole, square PNG; ValueError says what is wrong with any other."""
    if b[:8] != b"\x89PNG\r\n\x1a\n": raise ValueError("is no PNG")
    at, kind, packed = 8, None, b""
    try:
        while kind != b"IEND":
            n, kind = struct.unpack(">I4s", b[at:at + 8]); end = at + 12 + n
            if zlib.crc32(b[at + 4:end - 4]) != struct.unpack(">I", b[end - 4:end])[0]: raise ValueError("is damaged")
            packed += b[at + 8:end - 4] if kind == b"IDAT" else b""; at = end
        wide, high = struct.unpack(">II", b[16:24])
        if not zlib.decompress(packed): raise ValueError("has no picture in it")
    except (struct.error, zlib.error): raise ValueError("is cut short, or has no picture in it") from None
    if not wide or wide != high: raise ValueError(f"is {wide} x {high} pixels, not square")
    return wide

def put(file, picture):
    square(picture); b = open(file, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g, rest = json.loads(b[20:20 + n]), b[28 + n:]
    if struct.unpack("<II", b[20 + n:28 + n]) != (len(rest), 0x004E4942): raise ValueError("is for a file that holds more than its JSON and one block of data, or is cut short")
    meta = g["extensions"]["VRMC_vrm"]["meta"]
    if "thumbnailImage" in meta: raise ValueError("is for a file that has a cover already")
    g["bufferViews"].append({"buffer": 0, "byteOffset": len(rest), "byteLength": len(picture)}); g.setdefault("images", []).append({"name": "cover", "mimeType": "image/png", "bufferView": len(g["bufferViews"]) - 1}); meta["thumbnailImage"] = len(g["images"]) - 1
    rest += picture + b"\0" * (-len(picture) % 4); g["buffers"][0]["byteLength"] = len(rest); j = json.dumps(g, ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
    handle, new = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(file)))      # the old file stays whole until the new one is
    try:
        with open(handle, "wb") as f: f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(rest)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(rest), 0x004E4942) + rest)
        shutil.copymode(file, new); os.replace(new, file)
    except BaseException: os.remove(new); raise

if __name__ == "__main__":
    if len(sys.argv) not in (2, 3): sys.exit(__doc__)
    picture = open(sys.argv[-1], "rb").read()
    try: square(picture) if len(sys.argv) == 2 else put(sys.argv[1], picture)
    except ValueError as e: sys.exit(f"COVER {sys.argv[-1]} {e}")
