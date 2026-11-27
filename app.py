from __future__ import annotations

import base64
import io
import os
import re
import uuid
from pathlib import Path

import qrcode
from flask import Flask, jsonify, render_template, request, send_file
from PIL import Image, ImageDraw
from qrcode.constants import ERROR_CORRECT_H
from qrcode.image.svg import SvgPathImage
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")

ALLOWED_LOGOS = {"png", "jpg", "jpeg", "webp"}


def clean_color(value: str, fallback: str) -> str:
    value = (value or "").strip()
    return value if re.fullmatch(r"#[0-9a-fA-F]{6}", value) else fallback


def build_payload(data: dict) -> str:
    kind = data.get("kind", "text")
    if kind == "wifi":
        ssid = (data.get("ssid") or "").strip()
        password = data.get("wifi_password") or ""
        security = data.get("security", "WPA")
        hidden = "true" if data.get("hidden") else "false"
        if not ssid:
            raise ValueError("Wi-Fi network name (SSID) is required.")
        if security not in {"WPA", "WEP", "nopass"}:
            security = "WPA"
        return f"WIFI:T:{security};S:{ssid};P:{password};H:{hidden};;"
    if kind == "email":
        address = (data.get("email") or "").strip()
        subject = (data.get("subject") or "").strip()
        body = (data.get("body") or "").strip()
        if not address:
            raise ValueError("Email address is required.")
        from urllib.parse import quote
        return f"mailto:{address}?subject={quote(subject)}&body={quote(body)}"
    if kind == "phone":
        phone = (data.get("phone") or "").strip()
        if not phone:
            raise ValueError("Phone number is required.")
        return f"tel:{phone}"
    if kind == "contact":
        name = (data.get("contact_name") or "").strip()
        phone = (data.get("contact_phone") or "").strip()
        email = (data.get("contact_email") or "").strip()
        org = (data.get("organization") or "").strip()
        if not (name or phone or email):
            raise ValueError("Enter at least a name, phone number, or email.")
        # vCard 3.0; escape separators and line breaks.
        def esc(s):
            return s.replace("\\", "\\\\").replace(";", r"\;").replace(",", r"\,").replace("\n", r"\n")
        return "\n".join([
            "BEGIN:VCARD", "VERSION:3.0", f"FN:{esc(name)}",
            f"ORG:{esc(org)}" if org else "",
            f"TEL:{esc(phone)}" if phone else "",
            f"EMAIL:{esc(email)}" if email else "",
            "END:VCARD"
        ]).replace("\n\n", "\n")
    value = (data.get("content") or "").strip()
    if not value:
        raise ValueError("Please enter text or a URL.")
    if kind == "url" and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", value):
        value = "https://" + value
    return value


def make_qr(payload: str, foreground: str, background: str, box_size: int, border: int, logo_path: Path | None):
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_H if logo_path else qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    image = qr.make_image(fill_color=foreground, back_color=background).convert("RGB")

    if logo_path:
        with Image.open(logo_path) as logo:
            logo = logo.convert("RGBA")
            max_logo = max(24, int(min(image.size) * 0.20))
            logo.thumbnail((max_logo, max_logo), Image.Resampling.LANCZOS)
            pad = max(8, int(max_logo * 0.12))
            plate = Image.new("RGBA", (logo.width + pad * 2, logo.height + pad * 2), "white")
            plate.alpha_composite(logo, (pad, pad))
            position = ((image.width - plate.width) // 2, (image.height - plate.height) // 2)
            image = image.convert("RGBA")
            image.alpha_composite(plate, position)
            image = image.convert("RGB")
    return image


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/generate")
def generate():
    logo_path = None
    try:
        payload = build_payload(request.form)
        foreground = clean_color(request.form.get("foreground"), "#172554")
        background = clean_color(request.form.get("background"), "#FFFFFF")
        if foreground.lower() == background.lower():
            return jsonify(error="QR foreground and background colors must be different."), 400
        box_size = max(4, min(20, int(request.form.get("size", 10))))
        border = max(2, min(8, int(request.form.get("border", 4))))

        logo = request.files.get("logo")
        if logo and logo.filename:
            ext = Path(secure_filename(logo.filename)).suffix.lower().lstrip(".")
            if ext not in ALLOWED_LOGOS:
                return jsonify(error="Logo must be PNG, JPG, JPEG, or WEBP."), 400
            logo_path = UPLOAD_DIR / f"{uuid.uuid4().hex}.{ext}"
            logo.save(logo_path)

        image = make_qr(payload, foreground, background, box_size, border, logo_path)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return jsonify(
            image=f"data:image/png;base64,{encoded}",
            payload=payload,
            filename="qr-studio-code.png",
            message="QR code generated successfully."
        )
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except (OSError, qrcode.exceptions.DataOverflowError, ValueError) as exc:
        return jsonify(error=f"Could not generate QR code: {exc}"), 400
    finally:
        if logo_path and logo_path.exists():
            try:
                logo_path.unlink()
            except OSError:
                pass


@app.post("/api/download-svg")
def download_svg():
    try:
        payload = build_payload(request.form)
        foreground = clean_color(request.form.get("foreground"), "#172554")
        background = clean_color(request.form.get("background"), "#FFFFFF")
        if foreground.lower() == background.lower():
            return jsonify(error="QR foreground and background colors must be different."), 400
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=4)
        qr.add_data(payload)
        qr.make(fit=True)
        svg_img = qr.make_image(image_factory=SvgPathImage, fill_color=foreground, back_color=background)
        output = io.BytesIO()
        svg_img.save(output)
        output.seek(0)
        return send_file(output, mimetype="image/svg+xml", as_attachment=True, download_name="qr-studio-code.svg")
    except ValueError as exc:
        return jsonify(error=str(exc)), 400


@app.get("/health")
def health():
    return jsonify(status="ok", app="QR Studio Pro")


if __name__ == "__main__":
    app.run(debug=True)
