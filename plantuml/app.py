"""
PlantUML rendering service for Google Cloud Run.

Accepts PlantUML source code via HTTP POST and returns a PNG diagram.

Usage (single file — raw body):
    curl -X POST -H "Content-Type: text/plain" \
         --data-binary @diagram.puml \
         https://<service-url>/ -o diagram.png

Usage (single file — multipart):
    curl -X POST -F "file=@diagram.puml" \
         https://<service-url>/ -o diagram.png

Usage (main file + !include dependencies — multipart):
    curl -X POST \
         -F "file=@diagram.puml" \
         -F "include=@styles.puml" \
         -F "include=@components.puml" \
         https://<service-url>/ -o diagram.png
"""

import os
import subprocess
import tempfile
from abc import ABC, abstractmethod

from flask import Flask, Request, request, send_file, jsonify

app = Flask(__name__)

PLANTUML_JAR = "/opt/plantuml.jar"


class _RequestHelper(ABC):
    """Abstract base for extracting PlantUML content from a Flask request."""

    def __init__(self, req: Request) -> None:
        self._req = req

    @abstractmethod
    def get_puml_content(self) -> bytes:
        """Return the raw bytes of the main .puml file."""

    def write_supporting_files(self, tmpdir: str) -> None:
        """Write any additional !include files into *tmpdir*.

        The default implementation does nothing (raw-body mode has no
        supporting files).
        """


class RawBodyHelper(_RequestHelper):
    """Handles a plain request body containing a single .puml file."""

    def get_puml_content(self) -> bytes:
        return self._req.get_data()


class MultipartHelper(_RequestHelper):
    """Handles multipart/form-data with a required ``file`` field and optional
    supporting files for ``!include`` resolution."""

    def __init__(self, req: Request) -> None:
        super().__init__(req)
        if "file" not in req.files:
            raise ValueError("Multipart request must include a 'file' field")
        self._main = req.files["file"]
        self._supporting = [
            f for f in req.files.values() if f is not self._main
        ]

    def get_puml_content(self) -> bytes:
        return self._main.read()

    def write_supporting_files(self, tmpdir: str) -> None:
        """Write each supporting file next to the main file, preserving its
        original filename so ``!include`` directives resolve correctly."""
        for sf in self._supporting:
            filename = os.path.basename(sf.filename or sf.name)
            if not filename:
                continue
            sf.save(os.path.join(tmpdir, filename))


@app.route("/", methods=["POST"])
def render():
    """Render a PlantUML diagram to PNG.

    Accepts .puml content in one of three ways:

    1. Raw request body (Content-Type: text/plain / application/octet-stream)
       — single file only.
    2. Multipart upload with a single field named ``file``.
    3. Multipart upload with ``file`` (main diagram) plus any number of
       additional fields written alongside it for ``!include`` resolution.

    Returns:
        PNG image on success, or a JSON error response.
    """
    is_multipart = request.content_type and request.content_type.startswith("multipart/")

    try:
        helper = MultipartHelper(request) if is_multipart else RawBodyHelper(request)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    puml_content = helper.get_puml_content()

    if not puml_content or not puml_content.strip():
        return jsonify({"error": "No PlantUML content provided"}), 400

    with tempfile.TemporaryDirectory() as tmpdir:
        input_path = os.path.join(tmpdir, "diagram.puml")
        output_path = os.path.join(tmpdir, "diagram.png")

        with open(input_path, "wb") as fh:
            fh.write(puml_content)

        helper.write_supporting_files(tmpdir)

        return _run_plantuml(tmpdir, input_path, output_path)


def _run_plantuml(tmpdir: str, input_path: str, output_path: str):
    """Invoke PlantUML and return the PNG or an error response."""
    result = subprocess.run(
        ["java", "-jar", PLANTUML_JAR, "-tpng", input_path],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=tmpdir,
    )

    # PlantUML exits 0 even for invalid diagrams, but writes a message
    # containing "contains errors" to stderr.  Treat that as a client
    # error (bad input) rather than a server error.
    if "contains errors" in result.stderr:
        return jsonify({
            "error": "PlantUML diagram syntax error",
            "details": result.stderr,
        }), 400

    if result.returncode != 0:
        return jsonify({
            "error": "PlantUML rendering failed",
            "details": result.stderr,
        }), 500

    if not os.path.exists(output_path):
        return jsonify({
            "error": "Output file was not generated",
            "details": result.stderr,
        }), 500

    return send_file(
        output_path,
        mimetype="image/png",
        download_name="diagram.png",
    )


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint for Cloud Run."""
    return jsonify({"status": "ok"}), 200


@app.route("/", methods=["GET"])
def index():
    """Landing page with usage instructions."""
    return jsonify({
        "service": "PlantUML Renderer",
        "usage": (
            "POST a .puml file (field name: 'file') to receive a PNG diagram. "
            "Additional multipart fields are written alongside the main file "
            "so that PlantUML !include directives resolve correctly. "
            "Alternatively, send raw PlantUML source in the request body."
        ),
        "examples": {
            "raw_body": (
                "curl -X POST -H 'Content-Type: text/plain' "
                "--data-binary @diagram.puml <this-url> -o diagram.png"
            ),
            "multipart_single": (
                "curl -X POST -F 'file=@diagram.puml' <this-url> -o diagram.png"
            ),
            "multipart_with_includes": (
                "curl -X POST -F 'file=@diagram.puml' "
                "-F 'include=@styles.puml' <this-url> -o diagram.png"
            ),
        },
    }), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

