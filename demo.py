"""Serve only the link-based historical cases, on loopback."""
import runpy
from pathlib import Path

if __name__ == "__main__":
    server = Path(__file__).resolve().parent / "outputs" / "V2" / "server" / "main.py"
    try:
        runpy.run_path(str(server))["run"]("public")
    except KeyboardInterrupt:
        pass
