from pathlib import Path
from datetime import datetime
import os, shutil, tempfile

class MetadataError(Exception): pass

def _display_time(ts):
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%dT%H:%M")

def _parse_time(value, label):
    if not value: return None
    try: return datetime.fromisoformat(value).timestamp()
    except ValueError: raise MetadataError(f"{label} must be a valid date and time.")

def _set_creation_time(path, timestamp):
    if timestamp is None: return
    if os.name != "nt": raise MetadataError("Changing creation time is supported only on Windows.")
    try:
        import win32con, win32file, pywintypes
        h = win32file.CreateFile(str(path), win32con.FILE_WRITE_ATTRIBUTES,
            win32con.FILE_SHARE_READ | win32con.FILE_SHARE_WRITE | win32con.FILE_SHARE_DELETE,
            None, win32con.OPEN_EXISTING, win32con.FILE_ATTRIBUTE_NORMAL, None)
        try: win32file.SetFileTime(h, pywintypes.Time(timestamp), None, None)
        finally: h.Close()
    except ImportError: raise MetadataError("Install pywin32 to change creation time: pip install pywin32")
    except Exception as e: raise MetadataError(f"Could not change creation time: {e}")

def _read_internal(path):
    d = {"title":"","author":"","subject":"","keywords":"","internal_note":""}
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            from pypdf import PdfReader
            p = PdfReader(str(path)).metadata or {}
            d.update(title=str(p.title or ""), author=str(p.author or ""), subject=str(p.subject or ""), keywords=str(p.get("/Keywords","") or ""))
        elif ext == ".docx":
            from docx import Document
            p = Document(str(path)).core_properties
            d.update(title=p.title or "", author=p.author or "", subject=p.subject or "", keywords=p.keywords or "")
        elif ext in {".xlsx",".xlsm"}:
            from openpyxl import load_workbook
            w = load_workbook(str(path), read_only=True, keep_vba=ext==".xlsm")
            p = w.properties
            d.update(title=p.title or "", author=p.creator or "", subject=p.subject or "", keywords=p.keywords or "")
            w.close()
        elif ext in {".pptx",".pptm"}:
            from pptx import Presentation
            p = Presentation(str(path)).core_properties
            d.update(title=p.title or "", author=p.author or "", subject=p.subject or "", keywords=p.keywords or "")
        elif ext in {".jpg",".jpeg",".tif",".tiff",".png",".webp"}:
            from PIL import Image
            with Image.open(path) as im:
                x = im.getexif()
                d.update(title=str(x.get(270,"") or ""), author=str(x.get(315,"") or ""))
        elif ext == ".mp3":
            from mutagen.id3 import ID3
            x = ID3(str(path))
            d.update(title=str(x.get("TIT2","")), author=str(x.get("TPE1","")), subject=str(x.get("TIT3","")), keywords=str(x.get("TCON","")))
        else: d["internal_note"] = "No internal metadata editor is configured for this file type; file-system dates are still editable."
    except Exception as e:
        d["internal_note"] = f"Could not read embedded metadata: {e}"
    return d

def inspect_metadata(path_text):
    p = Path(path_text).expanduser()
    if not p.exists(): raise MetadataError("File not found. Enter a full path such as C:\\Users\\You\\Documents\\report.pdf.")
    if not p.is_file(): raise MetadataError("The path must point to a file, not a folder.")
    s = p.stat()
    d = {"path":str(p.resolve()), "name":p.name, "size":s.st_size,
         "created":_display_time(os.path.getctime(p)), "modified":_display_time(s.st_mtime),
         "accessed":_display_time(s.st_atime),
         "note":"Times use local time. Embedded fields depend on the file format."}
    d.update(_read_internal(p))
    return d

def _atomic(path, writer):
    fd, name = tempfile.mkstemp(prefix=".metadata_edit_", suffix=path.suffix, dir=str(path.parent))
    os.close(fd); tmp = Path(name)
    try:
        writer(tmp); os.replace(tmp, path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise

def _save_pdf(writer, tmp):
    with open(tmp,"wb") as f: writer.write(f)

def _write_internal(path, title, author, subject, keywords):
    ext = path.suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader, PdfWriter
        r = PdfReader(str(path)); w = PdfWriter(); w.clone_document_from_reader(r)
        old = r.metadata or {}
        w.add_metadata({"/Title":title or str(old.get("/Title","")), "/Author":author or str(old.get("/Author","")),
                        "/Subject":subject or str(old.get("/Subject","")), "/Keywords":keywords or str(old.get("/Keywords",""))})
        _atomic(path, lambda tmp: _save_pdf(w,tmp))
    elif ext == ".docx":
        from docx import Document
        doc=Document(str(path)); p=doc.core_properties
        if title:p.title=title
        if author:p.author=author
        if subject:p.subject=subject
        if keywords:p.keywords=keywords
        _atomic(path, lambda tmp: doc.save(str(tmp)))
    elif ext in {".xlsx",".xlsm"}:
        from openpyxl import load_workbook
        wb=load_workbook(str(path),keep_vba=ext==".xlsm"); p=wb.properties
        if title:p.title=title
        if author:p.creator=author
        if subject:p.subject=subject
        if keywords:p.keywords=keywords
        _atomic(path, lambda tmp: wb.save(str(tmp))); wb.close()
    elif ext in {".pptx",".pptm"}:
        from pptx import Presentation
        prs=Presentation(str(path)); p=prs.core_properties
        if title:p.title=title
        if author:p.author=author
        if subject:p.subject=subject
        if keywords:p.keywords=keywords
        _atomic(path, lambda tmp: prs.save(str(tmp)))
    elif ext in {".jpg",".jpeg",".tif",".tiff",".png",".webp"}:
        from PIL import Image
        with Image.open(path) as im:
            exif=im.getexif()
            if title: exif[270]=title
            if author: exif[315]=author
            exif_bytes=exif.tobytes(); fmt=im.format; copy=im.copy()
        def save_img(tmp):
            kw={"exif":exif_bytes} if exif_bytes and fmt in {"JPEG","TIFF","PNG","WEBP"} else {}
            copy.save(tmp,format=fmt,**kw)
        _atomic(path, save_img)
    elif ext == ".mp3":
        from mutagen.id3 import ID3,TIT2,TPE1,TIT3,TCON
        tags=ID3(str(path))
        if title:tags["TIT2"]=TIT2(encoding=3,text=title)
        if author:tags["TPE1"]=TPE1(encoding=3,text=author)
        if subject:tags["TIT3"]=TIT3(encoding=3,text=subject)
        if keywords:tags["TCON"]=TCON(encoding=3,text=keywords)
        def save_mp3(tmp):
            shutil.copy2(path,tmp); tags.save(str(tmp),v2_version=3)
        _atomic(path,save_mp3)

def update_metadata(path_text, created="", modified="", accessed="", title="", author="", subject="", keywords=""):
    p=Path(path_text).expanduser()
    if not p.is_file(): raise MetadataError("File not found or path is not a file.")
    if not os.access(p,os.W_OK): raise MetadataError("File is not writable. Check permissions or close apps using it.")
    c=_parse_time(created,"Created date"); m=_parse_time(modified,"Modified date"); a=_parse_time(accessed,"Accessed date")
    backup=p.with_name(p.name+".backup_"+datetime.now().strftime("%Y%m%d_%H%M%S"))
    shutil.copy2(p,backup)
    _write_internal(p,title,author,subject,keywords)
    st=p.stat()
    os.utime(p,(a if a is not None else st.st_atime, m if m is not None else st.st_mtime))
    if c is not None: _set_creation_time(p,c)
    return str(backup)
