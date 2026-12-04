import base64


def serialize_student_image(value):
    if value is None or isinstance(value, str):
        return value

    if isinstance(value, memoryview):
        value = value.tobytes()
    if not isinstance(value, (bytes, bytearray)):
        return None

    image = bytes(value)
    signatures = (
        (b"\x89PNG\r\n\x1a\n", "image/png"),
        (b"\xff\xd8\xff", "image/jpeg"),
        (b"GIF87a", "image/gif"),
        (b"GIF89a", "image/gif"),
    )
    content_type = next(
        (mime for signature, mime in signatures if image.startswith(signature)),
        None,
    )
    if image.startswith(b"RIFF") and image[8:12] == b"WEBP":
        content_type = "image/webp"

    if content_type:
        encoded = base64.b64encode(image).decode("ascii")
        return f"data:{content_type};base64,{encoded}"

    try:
        return image.decode("utf-8").strip()
    except UnicodeDecodeError:
        return None
