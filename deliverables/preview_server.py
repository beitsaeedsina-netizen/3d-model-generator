#!/usr/bin/env python3
"""Small same-origin preview server with byte-range support for HTML5 video."""
from __future__ import annotations

import argparse
import mimetypes
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import BinaryIO

ROOT = Path(__file__).resolve().parent
_RANGE = re.compile(r"^bytes=(\d*)-(\d*)$")


class VideoRangeHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_head(self) -> BinaryIO | None:
        path = Path(self.translate_path(self.path))
        if not path.is_file():
            return super().send_head()

        try:
            file = path.open("rb")
            size = path.stat().st_size
        except OSError:
            self.send_error(404, "File not found")
            return None

        start, end = 0, size - 1
        range_header = self.headers.get("Range")
        status = 200
        if range_header:
            match = _RANGE.fullmatch(range_header.strip())
            if not match or size == 0:
                file.close()
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()
                return None

            first, last = match.groups()
            if first == "":
                suffix_length = int(last or "0")
                if suffix_length <= 0:
                    file.close()
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Accept-Ranges", "bytes")
                    self.end_headers()
                    return None
                start = max(0, size - suffix_length)
            else:
                start = int(first)
            end = min(int(last), size - 1) if last else size - 1
            if start >= size or end < start:
                file.close()
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()
                return None
            status = 206

        length = end - start + 1
        file.seek(start)
        self._range_bytes_remaining = length
        self.send_response(status)
        self.send_header("Content-Type", mimetypes.guess_type(str(path))[0] or "application/octet-stream")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        return file

    def copyfile(self, source: BinaryIO, outputfile: BinaryIO) -> None:
        remaining = getattr(self, "_range_bytes_remaining", None)
        if remaining is None:
            super().copyfile(source, outputfile)
            return
        try:
            while remaining > 0:
                block = source.read(min(64 * 1024, remaining))
                if not block:
                    break
                outputfile.write(block)
                remaining -= len(block)
        finally:
            self._range_bytes_remaining = None

    def log_message(self, format: str, *args) -> None:
        print(f"{self.address_string()} - {format % args}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve the FALIZ concept animatic player")
    parser.add_argument("--port", type=int, default=4173)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("0.0.0.0", args.port), VideoRangeHandler)
    print(f"FALIZ video player serving {ROOT} on 0.0.0.0:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
