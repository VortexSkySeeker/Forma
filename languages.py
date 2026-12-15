from PySide6.QtCore import QLocale, QSettings

english = {
    'Конвертер файлов': 'File converter',
    '●   Локально': '●   Offline',
    'Форматы': 'Formats',
    'Перетащите файлы сюда': 'Drop files here',
    'Фото, видео, музыка, документы, таблицы, архивы и субтитры': 'Images, video, audio, documents, spreadsheets, archives and subtitles',
    '＋   Выбрать файлы': '＋   Choose files',
    '＋  Добавить': '＋  Add files',
    'Очистить': 'Clear',
    'Папка результата': 'Output folder',
    'Изменить': 'Change',
    'Открыть папку': 'Open folder',
    'Конвертировать': 'Convert',
    'Отменить': 'Cancel',
    'Отменено': 'Canceled',
    'Остановка…': 'Stopping…',
    'Обработка…': 'Converting…',
    'Готово  ·  {}': 'Done  ·  {}',
    'Готово  ·  Страниц {}': 'Done  ·  Pages exported: {}',
    'Ошибка  ·  {}': 'Error  ·  {}',
    'Ошибка конвертации': 'Conversion failed',
    'Входные форматы': 'Input formats',
    'Папка недоступна': 'Folder unavailable',
    'Добавить файлы': 'Add files',
    'Пропущено файлов — {}': 'Files skipped: {}',
    'Неподдерживаемый тип файла или папка': 'Unsupported file type or folder',
    'Оригиналы сохранятся. Совпадающие имена получат номер.': 'Originals are preserved. Duplicate names get a number.',
    'Файлы  ·  {}': 'Files  ·  {}',
    'Формат для всех': 'Format for all',
    'Обработка файла {} из {}': 'Converting file {} of {}',
    'Остановлено  ·  ': 'Stopped  ·  ',
    'Успешно обработано {} из {}': 'Converted {} of {} files',
    '{}  ·  {:.2f} МБ': '{}  ·  {:.2f} MB',
    'Изображения': 'Images',
    'Видео': 'Video',
    'Аудио': 'Audio',
    'Документы': 'Documents',
    'Таблицы': 'Spreadsheets',
    'Архивы': 'Archives',
    'Субтитры': 'Subtitles',
    'Поместите ffmpeg.exe рядом с Forma.exe': 'Place ffmpeg.exe next to Forma.exe',
    'Нет звуковой дорожки': 'No audio track found',
    'Ошибка FFmpeg': 'FFmpeg error',
    'Проверьте размер и содержимое SVG': 'Check the SVG dimensions and contents',
    'PDF повреждён или защищён паролем': 'The PDF is damaged or password-protected',
    'Слишком большая страница PDF': 'The PDF page is too large',
    'Не удалось сохранить страницу': 'Could not save the page',
    'В PDF нет текстового слоя. Для сканов требуется OCR': 'The PDF has no text layer. Scans require OCR.',
    'Нужен массив объектов или строк таблицы': 'Expected an array of objects or table rows',
    'Ожидается массив объектов или массив массивов': 'Expected an array of objects or arrays',
    'Таблица пуста': 'The spreadsheet is empty',
    'В первой строке нужны уникальные заголовки всех столбцов': 'The first row must contain a unique header for each column',
    'Архив содержит ссылки или недопустимые пути': 'The archive contains links or invalid paths',
    'Недоступная пара форматов': 'Unsupported conversion',
    'Получился пустой файл': 'The output file is empty',
}

notes = {
    'ru': 'Варианты вывода зависят от файла. Видео и аудио требуют FFmpeg.\n\nИз документов и презентаций извлекается в основном текст. Распознавание сканов недоступно. Для таблиц используются значения первого листа. Для анимаций и многостраничных изображений берётся первый кадр.',
    'en': 'Output formats depend on the input file. Audio and video require FFmpeg.\n\nDocuments and presentations are converted mainly as text. Scans require a separate OCR tool. Spreadsheets use the first sheet. Animated and multipage images use the first frame.'
}

class Language:
    def __init__(self, settings=None):
        self.settings = settings if settings is not None else QSettings('Forma', 'Forma')
        default = 'ru' if QLocale.system().language() == QLocale.Russian else 'en'
        saved = self.settings.value('language', default)
        self.code = saved if saved in notes else default

    def select(self, code):
        if code not in notes:
            raise ValueError(code)
        self.code = code
        self.settings.setValue('language', code)
        self.settings.sync()

    def __call__(self, source, *args):
        template = english.get(source, source) if self.code == 'en' else source
        return template.format(*args) if args else template
