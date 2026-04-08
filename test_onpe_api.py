import json
import urllib.request
import urllib.error

BASE = "https://consultaelectoral.onpe.gob.pe/v1/api"

ENDPOINTS = [
    "/busqueda/dni",
    "/consulta/provisional",
    "/consulta/definitiva",
]


def post_json(path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BASE + path,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/plain, */*",
            "Origin": "https://consultaelectoral.onpe.gob.pe",
            "Referer": "https://consultaelectoral.onpe.gob.pe/inicio",
            "User-Agent": "Mozilla/5.0",
            "X-Requested-With": "XMLHttpRequest",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
            print(path, "status=", resp.status)
            print("final_url=", resp.geturl())
            print("content_type=", resp.headers.get("Content-Type"))
            print(body[:800])
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        print(path, "status=", exc.code)
        print("content_type=", exc.headers.get("Content-Type"))
        print(body[:800])
    except Exception as exc:
        print(path, "error=", str(exc))


if __name__ == "__main__":
    # Payload tentativa minima.
    payloads = [
        {"dni": "71026121"},
        {"nuDni": "71026121"},
        {"numeroDocumento": "71026121"},
    ]

    for endpoint in ENDPOINTS:
        for payload in payloads:
            print("\n====", endpoint, payload, "====")
            post_json(endpoint, payload)
