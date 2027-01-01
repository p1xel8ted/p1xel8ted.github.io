# [The Ultra-Wide Collection](https://p1xel8ted.github.io/)

This repository serves the entry page for the game library. The [UltrawideFixes project](https://github.com/p1xel8ted/UltrawideFixes/tree/main/website) maintains the layout, styles, scripts and release data.

The entry page loads these files from the project on the same host. A release only needs the existing UltrawideFixes deployment.

The [game mods page](https://www.p1xel8ted.dev/mods/) loads the mod library from
the same project deployment. The author catalogue refreshes during the collection build.

## Public catalogue

[API guide](https://www.p1xel8ted.dev/api/) · [Registry](https://www.p1xel8ted.dev/project-registry.json) · [JSON Schema](https://www.p1xel8ted.dev/project-registry.schema.json) · [OpenAPI](https://www.p1xel8ted.dev/openapi.json) · [llms.txt](https://www.p1xel8ted.dev/llms.txt)

GitHub Pages publishes the files selected in `build.py` on pushes to main or manual runs.
The hourly workflow publishes only when the public collection snapshot differs from
the root copy. Schema or relationship errors stop the build before deployment.
The collection remains the source of truth. Update the schema here when its format changes.

For a local build, install `jsonschema[format-nongpl]==4.25.1` in a Python environment
and run `python build.py` from this directory. The result is in `_site/`.
