"""Print the OpenAPI spec, for the web app's type generator.

uv run python -m upfitops_api.openapi > ../web/openapi.json
"""

import json

from upfitops_api.main import app

if __name__ == "__main__":
    # sort_keys keeps the file stable, so a diff only shows real API changes.
    print(json.dumps(app.openapi(), indent=2, sort_keys=True))
