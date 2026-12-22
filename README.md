# Local Windows File Metadata Editor (Django)

## What it does
- Edits file-system Created, Modified and Last Accessed dates for files your account can modify.
- Edits common embedded fields (title, author, subject, keywords) for PDF, DOCX, XLSX/XLSM, PPTX/PPTM, JPEG/TIFF/PNG/WEBP images, and MP3.
- Edits the original file after making a timestamped backup next to it.
- Other formats (TXT, CSV, ZIP, EXE, etc.) support file-system timestamps only in this starter app.

## Install on Windows
1. Install Python 3.11 or 3.12 from https://www.python.org/downloads/windows/ and enable **Add Python to PATH**.
2. Extract the ZIP to `C:\Projects\local_file_metadata_editor`.
3. Open PowerShell in that folder and run:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py runserver 127.0.0.1:8000
   ```
   If PowerShell activation is blocked, use Command Prompt and `.venv\Scripts\activate.bat`.
4. Open http://127.0.0.1:8000.
5. Enter a full file path, inspect metadata, edit desired values, tick confirmation and save.

## Safety and limitations
- The app binds to 127.0.0.1 only. Do not bind to 0.0.0.0 or deploy this development app.
- It does not upload files; it receives a path and operates on the local machine.
- Windows creation time requires pywin32. File permissions and locks can prevent edits.
- Internal metadata is format-specific. This app does not edit every format's internal creation/modification dates.
- Image re-saving can affect unsupported image data. Test with copies first. Keep backups until verified.
- Do not treat editable metadata as proof of a document's history.

## Testing checklist
1. Create a disposable `sample.txt`; inspect and change file-system dates.
2. Test a PDF copy; update title/author and inspect PDF properties.
3. Test a DOCX copy; verify in Word > File > Info.
4. Test a JPEG copy; inspect Windows file properties. Available fields depend on existing EXIF data and format.
5. Confirm a `filename.ext.backup_YYYYMMDD_HHMMSS` file exists next to the original.
6. Try an invalid path and a file without write permission.
7. Close the target file in other programs before editing.

## Troubleshooting
- `py` not found: reinstall Python and enable PATH, then reopen terminal.
- pywin32 error: activate `.venv`, then run `pip install pywin32`.
- Permission denied: close the file or use a file you can modify.
- Encrypted, damaged, locked or unusual files may not be supported.
