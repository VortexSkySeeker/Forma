from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtCore import QSettings, Qt, QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
from PIL import Image
from forma import Window, style
from unittest.mock import patch
import ast
import re
from languages import english

app=QApplication([])
app.setStyle('Fusion')
app.setStyleSheet(style)
with TemporaryDirectory() as tmp:
    folder=Path(tmp)
    ini=str(folder/'settings.ini')
    settings=QSettings(ini,QSettings.IniFormat)
    settings.setValue('language','ru')
    w=Window(settings)
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.show()
    w.folder=folder
    w.showpath()
    paths=[folder/'first.jpg',folder/'second.jpg']
    for p in paths:
        Image.new('RGB',(16,16)).save(p)
    w.add(paths)
    w.apply_all(w.all.findText('PNG'))
    w.language.setCurrentIndex(w.language.findData('en'))
    app.processEvents()
    assert w.go.text()=='Convert'
    assert w.folder==folder and list(w.rows)==paths
    assert w.all.itemText(0)=='Format for all'
    assert all(c.currentText()=='PNG' and s.text().startswith('Images') for _,c,s,_ in w.rows.values())
    assert Window(QSettings(ini,QSettings.IniFormat)).t.code=='en'
    with patch.object(QMessageBox,'information') as dialog:
        w.formats()
        assert 'Spreadsheets' in dialog.call_args.args[2]
        assert not re.search('[А-Яа-я]',dialog.call_args.args[2])
    w.start()
    loop=QEventLoop()
    w.worker.finished.connect(loop.quit)
    w.language.setCurrentIndex(w.language.findData('ru'))
    assert w.go.text()=='Отменить'
    QTimer.singleShot(10000,loop.quit)
    loop.exec()
    app.processEvents()
    assert w.worker is None and w.info.text()=='Успешно обработано 2 из 2'
    w.language.setCurrentIndex(w.language.findData('en'))
    assert w.info.text()=='Converted 2 of 2 files'
    for p in paths:
        assert p.with_suffix('.png').is_file()
        assert w.rows[p][2].text().startswith('Done')
    w.progress(0,'error','Таблица пуста')
    assert w.rows[paths[0]][2].text()=='Error  ·  The spreadsheet is empty'
    w.language.setCurrentIndex(w.language.findData('ru'))
    assert w.rows[paths[0]][2].text()=='Ошибка  ·  Таблица пуста'
    assert Window(QSettings(ini,QSettings.IniFormat)).t.code=='ru'
    w.close()
for file in ['engine.py','forma.py']:
    tree=ast.parse(Path(file).read_text(encoding='utf8'))
    for node in ast.walk(tree):
        if isinstance(node,ast.Constant) and isinstance(node.value,str) and re.search('[А-Яа-я]',node.value):
            assert node.value in english or node.value=='Русский', node.value
print('Language checks passed')
