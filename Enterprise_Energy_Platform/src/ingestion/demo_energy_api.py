"""Local demonstration REST API for smart meter readings."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


READINGS = {
    "results": [
        {
            "meter_id": "MTR-001",
            "reading_timestamp": "2026-11-24T11:45:00Z",
            "consumption_kwh": 3.35,
            "voltage_v": 120.2,
            "power_factor": 0.98
        },
        {
            "meter_id": "MTR-002",
            "reading_timestamp": "2026-11-24T12:00:00Z",
            "consumption_kwh": 2.45,
            "voltage_v": 121.0,
            "power_factor": 0.96
        }
    ]
}


class EnergyAPIHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path != "/api/v1/meter-readings":
            self.send_error(404, "Endpoint not found")
            return

        response = json.dumps(READINGS).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        self.wfile.write(response)

        print("Served meter readings REST API request")

    def log_message(self, format, *args):
        print(f"API: {format % args}")


def main():
    host = "127.0.0.1"
    port = 8000

    server = ThreadingHTTPServer(
        (host, port),
        EnergyAPIHandler
    )

    print(f"Energy REST API running at http://{host}:{port}")
    print("Endpoint: /api/v1/meter-readings")
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Energy REST API...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
