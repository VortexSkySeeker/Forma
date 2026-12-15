<div align="center">
  <img src="assets/forma.png" width="92" alt="Forma logo">
  <h1>Forma</h1>
  <p><a href="README.md">Русский</a> &nbsp; · &nbsp; <strong>English</strong></p>
  <p><strong>Offline file converter for Windows</strong></p>
  <p>🖼️ Images &nbsp; · &nbsp; 🎬 Video &nbsp; · &nbsp; 🎧 Audio &nbsp; · &nbsp; 📄 Documents &nbsp; · &nbsp; 📊 Spreadsheets &nbsp; · &nbsp; 📦 Archives &nbsp; · &nbsp; 💬 Subtitles</p>
  <p><strong>100</strong> input extensions &nbsp; / &nbsp; <strong>48</strong> output formats</p>
  <p><a href="https://github.com/VortexSkySeeker/Forma/releases/latest"><strong>Download for Windows x64</strong></a> &nbsp; · &nbsp; <a href="#formats">Formats</a> &nbsp; · &nbsp; <a href="#build">Build from source</a></p>
</div>

![Forma showing four files in the queue, each with a different output format](assets/preview-en.png)

## 🚀 Quick start

Use the menu in the upper-right corner to switch between **English** and **Русский**. Forma remembers your choice. Switching languages keeps your queue and selected formats intact.

1. Download `Forma.exe` from the [latest release](https://github.com/VortexSkySeeker/Forma/releases/latest) and run it. You don’t need Python to use the app.
2. Drag files into the window. Choose an output format for each file or use **Format for all** when the files share an output format.
3. Choose a destination folder and click **Convert**. By default, Forma saves the results in **Downloads → Forma**.

Forma processes files on your computer and keeps the originals intact. If a filename is already taken, Forma adds a number, such as `Coast (2).jpg`.

> [!IMPORTANT]
> Audio and video conversion requires **FFmpeg**. Place `ffmpeg.exe` next to `Forma.exe` or add its folder to `PATH`. All other conversions work without FFmpeg.

<a id="formats"></a>
## 🔄 Supported conversions

| Type | Examples | What to expect |
| :--- | :--- | :--- |
| 🖼️ Images | HEIC → JPG, SVG → PNG, PNG → ICO | Forma uses the first frame of an animated image |
| 🎬 Video | MOV → MP4, MKV → GIF, MP4 → MP3 | Choose an audio format to extract the soundtrack |
| 🎧 Audio | WAV → FLAC, M4A → MP3 | Lossy compression can reduce audio quality |
| 📄 Documents | DOCX → PDF, PDF → PNG, EPUB → TXT | Converting a PDF to images creates one file per page |
| 📊 Spreadsheets | XLSX → CSV, JSON → XLSX | Forma reads the saved values from the first sheet |
| 📦 Archives | ZIP → TAR.GZ, TAR.XZ → ZIP | Repacking discards permissions and timestamps |
| 💬 Subtitles | SRT → VTT, ASS → TXT | TXT output contains dialogue without timestamps |

Click **Formats** to see all supported input extensions. Output options depend on the input file. Extracting text may change the document layout. Scanned PDFs require a separate OCR tool to extract text.

## ⌨️ Command line

Run this PowerShell command to convert two images to WebP and wait for both conversions to finish.

```powershell
.\Forma.exe --convert webp .\result .\photo.jpg .\picture.png | Out-Null
```

Exit code `0` means all files succeeded, `1` means at least one conversion failed, and `2` means a required argument is missing.

<a id="build"></a>
## 🛠️ Build from source

Tested on Windows x64 with Python 3.14. Run these commands in PowerShell from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python forma.py
```

Close the app, then run the tests and build `dist\Forma.exe`. The conversion tests require FFmpeg.

```powershell
python tests.py
python check.py
python test_languages.py
.\build.ps1
```

| File | Purpose |
| --- | --- |
| [forma.py](forma.py) | PySide6 interface, conversion queue, and command line |
| [languages.py](languages.py) | Interface translations and saved language preference |
| [engine.py](engine.py) | Supported formats and conversion logic |
| [tests.py](tests.py) | 66 conversion scenarios |
| [check.py](check.py) | Batch processing and duplicate filename checks |
| [build.ps1](build.ps1) | PyInstaller build script |
