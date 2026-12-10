# PDF Reference Assistant

Ask a question -> the app searches your PDFs (textbooks, scanned books, IEEE papers you downloaded),
asks Claude to answer from those passages, and ends with the **sources (file name + page)**.

## How to get your Windows .exe installer and Ubuntu .deb (no coding needed)

1. Create a free account at https://github.com
2. Click **+** (top right) -> **New repository**. Name it `pdf-reference-assistant`, keep it **Public**
   (public repositories get free build time), click **Create repository**.
3. On the new repository page click **uploading an existing file**.
   Drag in EVERYTHING from this folder, including the hidden `.github` folder
   (if your computer hides it, unzip first and enable "Show hidden files").
   Click **Commit changes**.
4. Open the **Actions** tab. The build "Build installers" starts by itself (takes ~10-15 minutes).
   If it doesn't, click it -> **Run workflow**.
5. When it shows a green tick, click the run and scroll to **Artifacts**:
   - `Windows-installer` -> unzip -> `PDFReferenceAssistant-Setup.exe` (Windows 10/11)
   - `Ubuntu-deb-package` -> unzip -> `.deb` file
6. Install:
   - Windows: double-click the Setup.exe. (Windows may show "unknown publisher" -> More info -> Run anyway.)
   - Ubuntu: `sudo apt install ./PDFReferenceAssistant_1.0.0_amd64.deb`, then open "PDF Reference Assistant".

If the build shows a red cross, open it, copy the error text, and send it to Claude to fix.

## Using the app

1. Get an API key at https://console.anthropic.com (add a few dollars of credit). Paste it in **Settings**.
2. Click **Browse** and choose the folder with your PDFs (sub-folders are included). Click **Index PDFs**.
   Scanned pages use OCR, which is slow the first time (about 1-3 seconds per page). Next time,
   only new or changed PDFs are processed.
3. Type a question and press Enter. Answers use your PDFs first; anything not found in them is
   clearly marked "From general knowledge (not from your PDFs)".

## Notes

- IEEE Xplore is paywalled. Download papers with your college/company access and put the PDFs in your folder.
- Your PDFs stay on your computer. Only the few matching passages and your question are sent to Claude.
- The API key is saved in `~/.pdf_reference_assistant/config.json` (plain text) on your computer.
- Run from source (optional): install Python 3.11, then `pip install -r requirements.txt` and `python app.py`.
