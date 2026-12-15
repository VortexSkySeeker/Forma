from engine import groups,ext,convert,Path,sys,os
from threading import Event
from PySide6.QtWidgets import QApplication,QWidget,QLabel,QFrame,QVBoxLayout,QHBoxLayout,QPushButton,QComboBox,QScrollArea,QFileDialog,QMessageBox,QProgressBar
from PySide6.QtCore import QThread,Signal,Qt,QStandardPaths,QTimer
from PySide6.QtGui import QIcon

style="""
QWidget {background:#12141b;color:#f5f6fb;font:10.5pt "Segoe UI";}
QLabel {background:transparent;}
QLabel#logo {font:700 19pt "Segoe UI";}
QLabel#big {font:600 16pt "Segoe UI";}
QLabel#muted {color:#a1a7ba;font-size:10pt;}
QLabel#badge {background:#203932;color:#83ebc7;border-radius:12px;padding:5px 13px;font:600 9pt "Segoe UI";}
QLabel#file {color:#ccc2ff;background:#353052;border-radius:9px;font-weight:700;}
QFrame#row {background:#1d202c;border-radius:13px;}
QFrame#drop {background:#1c1e2b;border:2px dashed #50486f;border-radius:20px;}
QFrame#drop[over="true"] {background:#302951;border-color:#ad95ff;}
QPushButton,QComboBox {border:1px solid #393d50;background:#262938;border-radius:9px;padding:9px 15px;font-weight:600;}
QPushButton:hover,QComboBox:hover {background:#34374b;}
QPushButton#primary {background:#ae98ff;color:#151126;border:0;padding:13px 25px;font:700 11pt "Segoe UI";}
QPushButton#primary:hover {background:#c5b6ff;}
QPushButton:disabled,QPushButton#primary:disabled {background:#262839;color:#74778d;}
QComboBox QAbstractItemView {selection-background-color:#504479;padding:4px;}
QScrollArea {border:0;}
QScrollBar:vertical {width:8px;background:transparent;}
QScrollBar::handle:vertical {background:#45485e;border-radius:4px;min-height:32px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
QProgressBar {background:#303344;border:0;border-radius:3px;}
QProgressBar::chunk {background:#a98dff;border-radius:3px;}
"""
def label(text,name=''):
    w=QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(name)
    return w

def button(text,slot,name=''):
    b=QPushButton(text)
    b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(slot)
    return b

class Worker(QThread):
    update=Signal(int,str,str)
    def __init__(self,jobs,folder):
        super().__init__()
        self.jobs=jobs
        self.folder=folder
        self.stop=Event()
        self.success=0
        self.errors=[]
    def run(self):
        for i,(src,t) in enumerate(self.jobs):
            if self.stop.is_set():
                break
            self.update.emit(i,'Обработка…','')
            try:
                paths=convert(src,t,self.folder,self.stop)
                self.success+=1
                self.update.emit(i,'Готово  ·  '+(paths[0].name if len(paths)==1 else f'Страниц {len(paths)}'),'#79e5bc')
            except InterruptedError:
                self.update.emit(i,'Отменено','#ffa993')
                break
            except Exception as e:
                self.errors.append(src.name+'\n'+str(e))
                self.update.emit(i,'Ошибка  ·  '+str(e).split('\n')[0],'#ffa993')

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Forma  ·  Конвертер файлов')
        self.setWindowIcon(QIcon(str(Path(__file__).with_name('forma.ico'))))
        self.resize(880,630)
        self.setMinimumSize(750,530)
        self.setAcceptDrops(True)
        self.rows={}
        self.worker=None
        self.folder=Path(QStandardPaths.writableLocation(QStandardPaths.DownloadLocation))/'Forma'
        root=QVBoxLayout(self)
        root.setContentsMargins(32,23,32,25)
        root.setSpacing(17)
        header=QHBoxLayout()
        logo=QLabel()
        logo.setPixmap(self.windowIcon().pixmap(38,38))
        header.addWidget(logo)
        header.addWidget(label('Forma','logo'))
        header.addSpacing(8)
        header.addWidget(label('Конвертер файлов','muted'))
        header.addStretch()
        header.addWidget(label('●   Локально','badge'))
        header.addSpacing(8)
        header.addWidget(button('Форматы',self.formats))
        root.addLayout(header)
        self.drop=QFrame(objectName='drop')
        center=QVBoxLayout(self.drop)
        center.setAlignment(Qt.AlignCenter)
        center.setSpacing(13)
        for text,name in [('⇅','logo'),('Перетащите файлы сюда','big'),('Фото, видео, музыка, документы, таблицы, архивы и субтитры','muted')]:
            l=label(text,name)
            l.setAlignment(Qt.AlignCenter)
            center.addWidget(l)
        center.addSpacing(7)
        center.addWidget(button('＋   Выбрать файлы',self.pick,'primary'),0,Qt.AlignHCenter)
        root.addWidget(self.drop,1)
        self.queue=QWidget()
        q=QVBoxLayout(self.queue)
        q.setContentsMargins(0,0,0,0)
        q.setSpacing(12)
        top=QHBoxLayout()
        self.count=label('','big')
        top.addWidget(self.count)
        top.addStretch()
        self.all=QComboBox()
        self.all.activated.connect(self.apply_all)
        top.addWidget(self.all)
        top.addWidget(button('＋  Добавить',self.pick))
        top.addWidget(button('Очистить',self.clear))
        q.addLayout(top)
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        container=QWidget()
        self.items=QVBoxLayout(container)
        self.items.setContentsMargins(0,0,6,0)
        self.items.setAlignment(Qt.AlignTop)
        self.items.setSpacing(8)
        scroll.setWidget(container)
        q.addWidget(scroll)
        root.addWidget(self.queue,1)
        self.bar=QProgressBar()
        self.bar.setFixedHeight(6)
        self.bar.setTextVisible(False)
        root.addWidget(self.bar)
        line=QHBoxLayout()
        pathbox=QVBoxLayout()
        pathbox.addWidget(label('Папка результата','muted'))
        self.path=label('')
        pathbox.addWidget(self.path)
        line.addLayout(pathbox,1)
        self.change=button('Изменить',self.choose)
        line.addWidget(self.change)
        line.addWidget(button('Открыть папку',self.open))
        root.addLayout(line)
        bottom=QHBoxLayout()
        self.info=label('','muted')
        self.info.setWordWrap(True)
        bottom.addWidget(self.info,1)
        self.go=button('Конвертировать',self.start,'primary')
        bottom.addWidget(self.go)
        root.addLayout(bottom)
        self.showpath()
        self.refresh()
    def formats(self):
        data={}
        for s,(kind,_) in groups.items():
            data.setdefault(kind,[]).append(s.upper())
        msg='\n\n'.join(k+'  ·  '+', '.join(sorted(v)) for k,v in data.items())
        QMessageBox.information(self,'Входные форматы',msg+'\n\nВарианты вывода зависят от файла. Видео и аудио требуют FFmpeg.\n\nДокументы и презентации передают в основном текст. Сканы без OCR. Таблицы используют значения первого листа. У анимаций и многостраничных изображений берётся первый кадр.')
    def showpath(self):
        self.path.setText(self.path.fontMetrics().elidedText(str(self.folder),Qt.ElideMiddle,390))
        self.path.setToolTip(str(self.folder))
    def choose(self):
        d=QFileDialog.getExistingDirectory(self,'Папка результата',str(self.folder.parent))
        if d:
            self.folder=Path(d)
            self.showpath()
    def open(self):
        try:
            self.folder.mkdir(exist_ok=True,parents=True)
            os.startfile(str(self.folder))
        except OSError as e:
            QMessageBox.warning(self,'Папка недоступна',str(e))
    def pick(self):
        self.add(QFileDialog.getOpenFileNames(self,'Добавить файлы')[0])
    def dragEnterEvent(self,e):
        if not self.worker and e.mimeData().hasUrls():
            e.acceptProposedAction()
            self.highlight(True)
    def highlight(self,value):
        self.drop.setProperty('over',value)
        self.drop.style().polish(self.drop)
    def dragLeaveEvent(self,e):
        self.highlight(False)
    def dropEvent(self,e):
        self.highlight(False)
        if not self.worker:
            self.add([u.toLocalFile() for u in e.mimeData().urls()])
            e.acceptProposedAction()
    def add(self,files):
        skipped=[]
        for f in files:
            p=Path(f)
            s=ext(p)
            if p in self.rows:
                continue
            if s not in groups or not p.is_file():
                skipped.append(p.name)
                continue
            kind,targets=groups[s]
            row=QFrame(objectName='row')
            h=QHBoxLayout(row)
            h.setContentsMargins(14,12,14,12)
            h.setSpacing(14)
            tag=label(s.upper(),'file')
            tag.setAlignment(Qt.AlignCenter)
            tag.setFixedSize(78,48)
            h.addWidget(tag)
            desc=QVBoxLayout()
            name=label('')
            name.setText(name.fontMetrics().elidedText(p.name,Qt.ElideMiddle,305))
            name.setToolTip(str(p))
            desc.addWidget(name)
            status=label(kind+f'  ·  {p.stat().st_size/1048576:.2f} МБ','muted')
            desc.addWidget(status)
            h.addLayout(desc,1)
            h.addWidget(label('→','big'))
            combo=QComboBox()
            combo.addItems([t.upper() for t in targets])
            combo.setFixedWidth(134)
            combo.activated.connect(self.reset_status)
            h.addWidget(combo)
            h.addWidget(button('×',lambda checked=False,path=p:self.remove(path)))
            self.items.addWidget(row)
            self.rows[p]=(row,combo,status,status.text())
        self.refresh()
        if skipped:
            QMessageBox.information(self,'Пропущено файлов — '+str(len(skipped)),'Неподдерживаемый тип файла или папка\n\n'+'\n'.join(skipped[:8]))
    def remove(self,p):
        self.rows.pop(p)[0].deleteLater()
        self.refresh()
    def clear(self):
        for row,*_ in self.rows.values():
            row.deleteLater()
        self.rows.clear()
        self.refresh()
    def apply_all(self,index):
        if index:
            for _,combo,*_ in self.rows.values():
                combo.setCurrentText(self.all.currentText())
            self.reset_status()
    def reset_status(self):
        for _,combo,status,initial in self.rows.values():
            status.setText(initial)
            status.setStyleSheet('')
            status.setToolTip('')
        self.all.setCurrentIndex(0)
        self.bar.hide()
        self.info.setText('Оригиналы сохранятся. Совпадающие имена получат номер.')
    def refresh(self):
        self.drop.setVisible(not self.rows)
        self.queue.setVisible(bool(self.rows))
        self.go.setEnabled(bool(self.rows))
        self.count.setText(f'Файлы  ·  {len(self.rows)}')
        self.all.clear()
        self.all.addItem('Формат для всех')
        if self.rows:
            common=set.intersection(*(set(groups[ext(p)][1]) for p in self.rows))
            self.all.addItems(sorted(t.upper() for t in common))
            self.all.setVisible(len(self.rows)>1 and bool(common))
        self.reset_status()
    def start(self):
        if self.worker:
            self.worker.stop.set()
            self.go.setEnabled(False)
            self.info.setText('Остановка…')
            return
        self.reset_status()
        jobs=[(p,row[1].currentText().lower()) for p,row in self.rows.items()]
        self.worker=Worker(jobs,self.folder)
        self.worker.update.connect(self.progress)
        self.worker.finished.connect(self.done)
        self.queue.setEnabled(False)
        self.change.setEnabled(False)
        self.go.setText('Отменить')
        self.bar.show()
        self.bar.setRange(0,0)
        self.worker.start()
    def progress(self,i,msg,color):
        status=list(self.rows.values())[i][2]
        status.setText(status.fontMetrics().elidedText(msg,Qt.ElideRight,305))
        status.setToolTip(msg)
        if color:
            status.setStyleSheet('color:'+color)
            self.bar.setRange(0,len(self.rows))
            self.bar.setValue(i+1)
        else:
            self.info.setText(f'Обработка файла {i+1} из {len(self.rows)}')
    def done(self):
        w=self.worker
        self.worker=None
        self.queue.setEnabled(True)
        self.change.setEnabled(True)
        self.go.setText('Конвертировать')
        self.go.setEnabled(True)
        self.info.setText(('Остановлено  ·  ' if w.stop.is_set() else '')+f'Успешно обработано {w.success} из {len(self.rows)}')
        if w.stop.is_set():
            self.bar.hide()
        w.deleteLater()
        if w.errors:
            QMessageBox.warning(self,'Ошибка конвертации','\n\n'.join(w.errors[:5])[:1700])
    def closeEvent(self,event):
        if self.worker:
            self.worker.stop.set()
            event.ignore()
            QTimer.singleShot(200,self.close)

if __name__=='__main__':
    app=QApplication(sys.argv)
    if len(sys.argv)>1 and sys.argv[1]=='--convert':
        if len(sys.argv)<5:
            sys.exit(2)
        failed=False
        for file in sys.argv[4:]:
            try:
                convert(Path(file).resolve(),sys.argv[2].lower(),Path(sys.argv[3]).resolve(),Event())
            except Exception:
                failed=True
        sys.exit(int(failed))
    app.setStyle('Fusion')
    app.setStyleSheet(style)
    window=Window()
    window.show()
    window.add(sys.argv[1:])
    sys.exit(app.exec())

