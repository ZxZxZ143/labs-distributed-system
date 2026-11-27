"""Local HTTP adapter for the existing Lambda handler; no application routes here."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

from lambda_function import lambda_handler, response


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)  # Bound incomplete request-body reads.

    def _run(self):
        try:
            if self.headers.get("Transfer-Encoding") is not None:
                raise ValueError("Transfer-Encoding is not supported; use Content-Length")
            lengths = self.headers.get_all("Content-Length", [])
            if len(lengths) > 1:
                raise ValueError("multiple Content-Length headers are not supported")
            length = 0
            if lengths:
                value = lengths[0].strip()
                if not value.isascii() or not value.isdecimal():
                    raise ValueError("invalid Content-Length")
                length = int(value)
            raw_body = self.rfile.read(length) if length else b""
            if len(raw_body) != length:
                raise ValueError("incomplete request body")
            body = raw_body.decode("utf-8") if length else None
            target = urlsplit(self.path)
        except UnicodeDecodeError:
            result = response(400, {"error": "invalid UTF-8 request body"})
        except TimeoutError:
            result = response(400, {"error": "request body read timed out"})
        except (ValueError, OverflowError) as error:
            result = response(400, {"error": str(error)})
        else:
            event = {
                "version": "2.0",
                "rawPath": target.path,
                "rawQueryString": target.query,
                "body": body,
                "isBase64Encoded": False,
                "requestContext": {"http": {"method": self.command}},
            }
            result = lambda_handler(event, None)

        payload = result["body"].encode("utf-8")
        self.close_connection = True
        try:
            self.send_response(result["statusCode"])
            for key, value in result["headers"].items():
                if key.lower() != "content-length":
                    self.send_header(key, value)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError):
            pass  # A disconnected client must not interrupt server operation.

    do_GET = _run
    do_POST = _run

    def __getattr__(self, name):
        # Forward other methods too, preserving the handler's 404 route contract.
        if name.startswith("do_"):
            return self._run
        raise AttributeError(name)


def main():
    with HTTPServer(("127.0.0.1", 8000), Handler) as server:
        print("Local Lambda HTTP adapter: http://127.0.0.1:8000 (Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("Local server stopped.", flush=True)


if __name__ == "__main__":
    main()
