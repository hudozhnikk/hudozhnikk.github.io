import base64
import io
from flask import Flask, render_template, request, flash
from PIL import Image

app = Flask(__name__)
app.secret_key = "change-me"


class CompressionError(Exception):
    """Raised when an image cannot be compressed."""


def compress_image(file_stream: io.BytesIO, quality: int) -> tuple[bytes, str]:
    """Compress an uploaded image using JPEG compression.

    Args:
        file_stream: The uploaded file stream.
        quality: JPEG quality between 10 and 95.

    Returns:
        A tuple of the compressed bytes and the format string used.

    Raises:
        CompressionError: If the image cannot be processed.
    """

    try:
        with Image.open(file_stream) as image:
            rgb_image = image.convert("RGB")
            output = io.BytesIO()
            rgb_image.save(output, format="JPEG", quality=quality, optimize=True)
            return output.getvalue(), "JPEG"
    except Exception as exc:  # pylint: disable=broad-except
        raise CompressionError("Не удалось сжать указанное изображение.") from exc


@app.route("/", methods=["GET", "POST"])
def index():
    preview = None
    stats = None

    if request.method == "POST":
        uploaded_file = request.files.get("image")
        quality_input = request.form.get("quality", type=int)

        if not uploaded_file or uploaded_file.filename == "":
            flash("Пожалуйста, выберите изображение для сжатия.")
            return render_template("index.html")

        if quality_input is None or not 10 <= quality_input <= 95:
            flash("Качество должно быть числом от 10 до 95.")
            return render_template("index.html")

        original_bytes = uploaded_file.read()
        original_size_kb = len(original_bytes) / 1024
        try:
            compressed_bytes, compressed_format = compress_image(
                io.BytesIO(original_bytes), quality_input
            )
        except CompressionError as exc:
            flash(str(exc))
            return render_template("index.html")

        compressed_size_kb = len(compressed_bytes) / 1024
        preview = base64.b64encode(compressed_bytes).decode("utf-8")
        stats = {
            "original_size": f"{original_size_kb:.1f} KB",
            "compressed_size": f"{compressed_size_kb:.1f} KB",
            "quality": quality_input,
            "format": compressed_format,
        }

    return render_template("index.html", preview=preview, stats=stats)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
