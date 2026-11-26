import json
import os
import sys

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.app.main import app


def export_openapi():
    schema = app.openapi()
    root_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../openapi.json"))
    with open(root_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)
    print(f"OpenAPI schema successfully exported to {root_path}")


if __name__ == "__main__":
    export_openapi()
