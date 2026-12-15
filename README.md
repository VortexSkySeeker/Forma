<div align="center">
  <img src="assets/forma.png" width="92" alt="Логотип Forma">
  <h1>Forma</h1>
  <p><strong>Русский</strong> &nbsp; · &nbsp; <a href="README.en.md">English</a></p>
  <p><strong>Локальный конвертер файлов для Windows</strong></p>
  <p>🖼️ Фото &nbsp; · &nbsp; 🎬 Видео &nbsp; · &nbsp; 🎧 Аудио &nbsp; · &nbsp; 📄 Документы &nbsp; · &nbsp; 📊 Таблицы &nbsp; · &nbsp; 📦 Архивы &nbsp; · &nbsp; 💬 Субтитры</p>
  <p><strong>100</strong> входных расширений &nbsp; / &nbsp; <strong>48</strong> форматов вывода</p>
  <p><a href="https://github.com/VortexSkySeeker/Forma/releases/latest"><strong>Скачать для Windows x64</strong></a> &nbsp; · &nbsp; <a href="#formats">Форматы</a> &nbsp; · &nbsp; <a href="#build">Сборка</a></p>
</div>

![Очередь Forma с четырьмя файлами и разными форматами вывода](assets/preview.png)

## 🚀 Первый запуск

В правом верхнем углу выбери **Русский** или **English**. Язык меняется сразу и сохраняется для следующих запусков. Очередь и выбранные форматы остаются на месте.

1. Скачай `Forma.exe` из [последнего релиза](https://github.com/VortexSkySeeker/Forma/releases/latest) и запусти его. Устанавливать Python не нужно.
2. Перетащи файлы в окно. Для каждого можно выбрать свой формат. Если у файлов есть общий вариант, появится меню **Формат для всех**.
3. Выбери папку и нажми **Конвертировать**. По умолчанию результат появится в папке **Загрузки → Forma**.

Все файлы обрабатываются на компьютере. Оригиналы остаются на месте. Если имя уже занято, Forma добавит номер, например `Побережье (2).jpg`.

> [!IMPORTANT]
> Для видео и аудио нужен **FFmpeg**. Положи `ffmpeg.exe` рядом с `Forma.exe` или добавь его в `PATH`. Остальные разделы работают без FFmpeg.

<a id="formats"></a>
## 🔄 Что можно конвертировать

| Тип | Примеры | Особенности |
| :--- | :--- | :--- |
| 🖼️ Изображения | HEIC → JPG, SVG → PNG, PNG → ICO | Для анимаций используется первый кадр |
| 🎬 Видео | MOV → MP4, MKV → GIF, MP4 → MP3 | Можно извлечь звуковую дорожку |
| 🎧 Аудио | WAV → FLAC, M4A → MP3 | При сжатии с потерями качество может снизиться |
| 📄 Документы | DOCX → PDF, PDF → PNG, EPUB → TXT | Каждая страница PDF сохраняется отдельной картинкой |
| 📊 Таблицы | XLSX → CSV, JSON → XLSX | Берутся сохранённые значения первого листа |
| 📦 Архивы | ZIP → TAR.GZ, TAR.XZ → ZIP | Права доступа и даты файлов не переносятся |
| 💬 Субтитры | SRT → VTT, ASS → TXT | В TXT остаются реплики без таймкодов |

Список входных расширений доступен по кнопке **Форматы**. Варианты вывода зависят от выбранного файла. При извлечении текста из документов вёрстка может измениться. Для сканов PDF требуется отдельное распознавание текста.

## ⌨️ Командная строка

Преобразовать два изображения в WebP из PowerShell и дождаться завершения можно одной командой.

```powershell
.\Forma.exe --convert webp .\result .\photo.jpg .\picture.png | Out-Null
```

Код выхода `0` означает успех, `1` — ошибку обработки хотя бы одного файла, `2` — нехватку аргументов.

<a id="build"></a>
## 🛠️ Сборка из исходников

Проверено на Windows x64 с Python 3.14. Выполни команды в PowerShell из корня репозитория.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python forma.py
```

После закрытия окна можно запустить тесты и собрать `dist\Forma.exe`. Для тестов конвертации нужен FFmpeg.

```powershell
python tests.py
python check.py
python test_languages.py
.\build.ps1
```

| Файл | Назначение |
| --- | --- |
| [forma.py](forma.py) | Интерфейс PySide6, очередь и запуск из командной строки |
| [languages.py](languages.py) | Переводы интерфейса и сохранение выбранного языка |
| [engine.py](engine.py) | Форматы и обработка файлов |
| [tests.py](tests.py) | 66 сценариев конвертации |
| [check.py](check.py) | Пакетная обработка и проверка совпадающих имён |
| [build.ps1](build.ps1) | Сборка через PyInstaller |
