"""A character's cover picture, which players show in a list of figures: put into a finished VRM file, as its last image. Nothing else in the file changes.

    python3 -I tool/cover.py model.vrm cover.png
    python3 -I tool/cover.py cover.png        only asks whether the picture can be taken

A square PNG or JPEG. tool/build.sh does this by itself with characters/<character>/cover.png. A file that has a cover already is refused: take one from before."""
import json, os, struct, sys, zlib

def size(b):
    """Kind, width and height of a whole PNG or JPEG; ValueError says what is wrong with any other."""
    try:
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            at, kind, kinds = 8, None, set()
            while kind != b"IEND":
                n, kind = struct.unpack(">I4s", b[at:at + 8]); end = at + 12 + n
                if zlib.crc32(b[at + 4:end - 4]) != struct.unpack(">I", b[end - 4:end])[0]: raise ValueError("is a damaged PNG")
                at = end; kinds.add(kind)
            if b"IDAT" not in kinds: raise ValueError("is a PNG without a picture in it")
            return "image/png", *struct.unpack(">II", b[16:24])
        if b[:3] == b"\xff\xd8\xff" and b.rstrip(b"\0")[-2:] == b"\xff\xd9":
            at, told = 2, None; long = lambda: 2 + struct.unpack(">H", b[at + 2:at + 4])[0]
            while b[at + 1] != 0xDA:      # up to the picture itself; on the way is the part that tells the size
                if 0xC0 <= b[at + 1] <= 0xCF and b[at + 1] not in (0xC4, 0xC8, 0xCC): told = struct.unpack(">HH", b[at + 5:at + 9])
                at += long()
            if not told or at + long() >= len(b) - 2: raise ValueError("is a JPEG without a picture in it")
            return "image/jpeg", *told[::-1]
    except (struct.error, IndexError): raise ValueError("is cut short") from None
    raise ValueError("is no whole PNG or JPEG")

def square(b):
    kind, wide, high = size(b)
    if not wide or wide != high: raise ValueError(f"is {wide} x {high} pixels, not square")
    return kind, wide

def put(file, picture):
    kind, _ = square(picture); b = open(file, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g, rest = json.loads(b[20:20 + n]), b[28 + n:]
    if struct.unpack("<II", b[20 + n:28 + n]) != (len(rest), 0x004E4942): raise ValueError("is for a file that holds more than its JSON and one block of data, or is cut short")
    meta = g["extensions"]["VRMC_vrm"]["meta"]
    if "thumbnailImage" in meta: raise ValueError("is for a file that has a cover already")
    g["bufferViews"].append({"buffer": 0, "byteOffset": len(rest), "byteLength": len(picture)}); g.setdefault("images", []).append({"name": "cover", "mimeType": kind, "bufferView": len(g["bufferViews"]) - 1}); meta["thumbnailImage"] = len(g["images"]) - 1
    rest += picture + b"\0" * (-len(picture) % 4); g["buffers"][0]["byteLength"] = len(rest); j = json.dumps(g, ensure_ascii=False).encode(); j += b" " * (-len(j) % 4)
    new = f"{file}.{os.getpid()}"      # the old file stays whole until the new one is
    try:
        with open(new, "xb") as f: f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(j) + len(rest)) + struct.pack("<II", len(j), 0x4E4F534A) + j + struct.pack("<II", len(rest), 0x004E4942) + rest)
        os.replace(new, file)
    finally:
        if os.path.exists(new): os.remove(new)

if __name__ == "__main__":
    if len(sys.argv) not in (2, 3): sys.exit(__doc__)
    picture = open(sys.argv[-1], "rb").read()
    try: square(picture) if len(sys.argv) == 2 else put(sys.argv[1], picture)
    except ValueError as e: sys.exit(f"COVER {sys.argv[-1]} {e}")
