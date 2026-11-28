import argparse
import errno
import importlib.util
import json
import os
import sys
import threading
import urllib.request
import webbrowser
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
OFFICIAL_PYTHON = PROJECT_ROOT / ".venv/bin/python"


def _ensure_official_python():
    current = Path(sys.executable)
    if OFFICIAL_PYTHON.exists() and current.samefile(OFFICIAL_PYTHON):
        return

    message = f"""
Runtime Python inválido.

Use o inicializador oficial:

./start_manhwateca.command

Runtime esperado:
{OFFICIAL_PYTHON}

Runtime atual:
{current}
"""
    raise SystemExit(message.strip())


def _ensure_dependencies():
    missing = [
        module
        for module in ("dotenv", "psycopg")
        if importlib.util.find_spec(module) is None
    ]
    if not missing:
        return

    message = f"""
Ambiente Python incompleto.

Módulos ausentes: {", ".join(missing)}

Execute:

.venv/bin/pip install -r requirements.txt
"""
    raise SystemExit(message.strip())


_ensure_official_python()
_ensure_dependencies()

from dotenv import load_dotenv

from manhwateca.webapp.server import create_server
from manhwateca.operational_log import log_event


def _manhwateca_running(url):
    try:
        with urllib.request.urlopen(f"{url}/api/status", timeout=2) as response:
            status = json.load(response)
    except (OSError, ValueError):
        return False
    return (
        isinstance(status, dict)
        and status.get("status") == "ok"
        and {"catalog", "library", "notion"} <= status.keys()
    )


def main():
    parser = argparse.ArgumentParser(
        description="Inicia a aplicação web local da Manhwateca."
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--open",
        action="store_true",
        help="Abre a aplicação no navegador padrão.",
    )
    args = parser.parse_args()
    load_dotenv(PROJECT_ROOT / ".env")
    url = f"http://{args.host}:{args.port}"
    try:
        server = create_server(PROJECT_ROOT, args.host, args.port)
    except OSError as error:
        if error.errno != errno.EADDRINUSE:
            raise
        if not _manhwateca_running(url):
            raise SystemExit(
                f"A porta {args.port} já está em uso por outro processo. "
                "Encerre esse processo ou escolha outra porta com --port."
            ) from None
        print(f"Manhwateca já está disponível em {url}")
        if args.open:
            webbrowser.open(url)
        return
    log_event("INFO", "servidor iniciado", component="HTTP", url=url)
    if args.open:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log_event("INFO", "servidor encerrado", component="HTTP")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
