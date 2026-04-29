from pathlib import Path
import runpy


backend_app = Path(__file__).resolve().parent / "backend" / "app.py"


if __name__ == "__main__":
    runpy.run_path(str(backend_app), run_name="__main__")
