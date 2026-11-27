# QR Studio Pro

A polished QR Code Generator web app built with **Python (Flask), HTML, CSS and JavaScript**.

## Features
- Text and URL QR codes (automatically adds `https://` to bare domains in URL mode)
- Wi-Fi QR codes (WPA, WEP and open networks)
- Email, phone and vCard contact QR codes
- QR foreground/background color customization
- Adjustable output size and quiet-zone border
- Optional center logo upload (PNG/JPG/WEBP, max 5 MB) for PNG output
- PNG and SVG downloads
- Recent history stored in the browser's localStorage
- Responsive dashboard UI
- Health endpoint at `/health`

## Requirements
- Python 3.10+
- Internet only for installing Python packages. Google Fonts are optional; the app uses fallback fonts if offline.

## Windows setup (VS Code / PowerShell)
1. Extract this ZIP.
2. Open the extracted `qr_studio_pro` folder in VS Code.
3. Open Terminal > New Terminal.
4. Create a virtual environment:
   ```powershell
   py -m venv venv
   ```
5. Activate it:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks activation, run this once in the same terminal:
   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ```
   Then activate again.
6. Install dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   ```
7. Start the app:
   ```powershell
   python app.py
   ```
8. Open **http://127.0.0.1:5000** in your browser.

## macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

## How to use
1. Select Text / URL, Wi-Fi, Email, Phone, or Contact.
2. Fill in the fields.
3. Customize QR and background colors; optionally upload a logo.
4. Click **Generate QR code**.
5. Download PNG or SVG. Your recent generated codes appear under Recent history.

## Notes and limitations
- This is a local development mini-project. Flask's built-in server is for development, not production.
- Recent history is kept in the current browser's localStorage, not in a server database.
- SVG export is a vector QR without an embedded center logo. PNG export supports the optional logo.
- A QR code containing a URL does not make that URL dynamic. Dynamic redirects require a hosted redirect service and persistent storage.
- The app does not upload generated QR content to a third-party service. Uploaded logo files are temporarily processed by the server and deleted after generation.
- For a public deployment, set a strong `SECRET_KEY`, disable debug mode, configure HTTPS, and use a production WSGI server.
