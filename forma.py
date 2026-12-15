from languages import Language, notes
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
    update=Signal(int,str,object)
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
            self.update.emit(i,'running',None)
            try:
                paths=convert(src,t,self.folder,self.stop)
                self.success+=1
                self.update.emit(i,'done',paths[0].name if len(paths)==1 else len(paths))
            except InterruptedError:
                self.update.emit(i,'canceled',None)
                break
            except Exception as e:
                self.errors.append((src.name,str(e)))
                self.update.emit(i,'error',str(e))

class Window(QWidget):
    def __init__(self,settings=None):
        super().__init__()
        self.t=Language(settings)
        self.messages={}
        self.summary=None
        self.current=0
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
        self.language=QComboBox()
        self.language.addItem('Русский','ru')
        self.language.addItem('English','en')
        self.language.setCurrentIndex(self.language.findData(self.t.code))
        self.language.currentIndexChanged.connect(self.switch_language)
        header.addWidget(self.language)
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
        self.static_text=[(w,w.text()) for cls in (QLabel,QPushButton) for w in self.findChildren(cls) if w.text() and w!=self.go]
        self.showpath()
        self.refresh()
    def switch_language(self,index):
        self.t.select(self.language.itemData(index))
        self.translate()
    def translate(self):
        self.setWindowTitle('Forma  ·  '+self.t('Конвертер файлов'))
        for widget,source in self.static_text:
            widget.setText(self.t(source))
        self.count.setText(self.t('Файлы  ·  {}',len(self.rows)))
        self.all.setItemText(0,self.t('Формат для всех'))
        self.go.setText(self.t('Отменить' if self.worker else 'Конвертировать'))
        for p in self.rows:
            self.render_row(p)
        self.render_info()
    def render_info(self):
        if self.worker:
            text=self.t('Остановка…') if self.worker.stop.is_set() else self.t('Обработка файла {} из {}',self.current+1,len(self.rows))
        elif self.summary:
            stopped,count=self.summary
            text=(self.t('Остановлено  ·  ') if stopped else '')+self.t('Успешно обработано {} из {}',count,len(self.rows))
        else:
            text=self.t('Оригиналы сохранятся. Совпадающие имена получат номер.')
        self.info.setText(text)
    def render_row(self,p):
        _,_,status,size=self.rows[p]
        state,value=self.messages.get(p,('ready',None))
        if state=='done':
            msg=self.t('Готово  ·  Страниц {}' if isinstance(value,int) else 'Готово  ·  {}',value)
        elif state=='error':
            msg=self.t('Ошибка  ·  {}',self.t(value))
        elif state=='canceled':
            msg=self.t('Отменено')
        elif state=='running':
            msg=self.t('Обработка…')
        else:
            msg=self.t('{}  ·  {:.2f} МБ',self.t(groups[ext(p)][0]),size)
        color={'done':'#79e5bc','error':'#ffa993','canceled':'#ffa993'}.get(state)
        status.setStyleSheet('color:'+color if color else '')
        status.setText(status.fontMetrics().elidedText(msg.splitlines()[0],Qt.ElideRight,305))
        status.setToolTip(msg)
    def formats(self):
        data={}
        for s,(kind,_) in groups.items():
            data.setdefault(self.t(kind),[]).append(s.upper())
        msg='\n\n'.join(k+'  ·  '+', '.join(sorted(v)) for k,v in data.items())
        QMessageBox.information(self,self.t('Входные форматы'),msg+'\n\n'+notes[self.t.code])
    def showpath(self):
        self.path.setText(self.path.fontMetrics().elidedText(str(self.folder),Qt.ElideMiddle,390))
        self.path.setToolTip(str(self.folder))
    def choose(self):
        d=QFileDialog.getExistingDirectory(self,self.t('Папка результата'),str(self.folder.parent))
        if d:
            self.folder=Path(d)
            self.showpath()
    def open(self):
        try:
            self.folder.mkdir(exist_ok=True,parents=True)
            os.startfile(str(self.folder))
        except OSError as e:
            QMessageBox.warning(self,self.t('Папка недоступна'),str(e))
    def pick(self):
        self.add(QFileDialog.getOpenFileNames(self,self.t('Добавить файлы'))[0])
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
            status=label('','muted')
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
            self.rows[p]=(row,combo,status,p.stat().st_size/1048576)
        self.refresh()
        if skipped:
            QMessageBox.information(self,self.t('Пропущено файлов — {}',len(skipped)),self.t('Неподдерживаемый тип файла или папка')+'\n\n'+'\n'.join(skipped[:8]))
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
        self.messages.clear()
        self.summary=None
        self.current=0
        self.all.setCurrentIndex(0)
        self.bar.hide()
        self.translate()
    def refresh(self):
        self.drop.setVisible(not self.rows)
        self.queue.setVisible(bool(self.rows))
        self.go.setEnabled(bool(self.rows))
        self.all.clear()
        self.all.addItem('')
        if self.rows:
            common=set.intersection(*(set(groups[ext(p)][1]) for p in self.rows))
            self.all.addItems(sorted(t.upper() for t in common))
            self.all.setVisible(len(self.rows)>1 and bool(common))
        self.reset_status()
    def start(self):
        if self.worker:
            self.worker.stop.set()
            self.go.setEnabled(False)
            self.render_info()
            return
        self.reset_status()
        jobs=[(p,row[1].currentText().lower()) for p,row in self.rows.items()]
        self.worker=Worker(jobs,self.folder)
        self.worker.update.connect(self.progress)
        self.worker.finished.connect(self.done)
        self.queue.setEnabled(False)
        self.change.setEnabled(False)
        self.go.setText(self.t('Отменить'))
        self.render_info()
        self.bar.show()
        self.bar.setRange(0,0)
        self.worker.start()
    def progress(self,i,state,value):
        self.current=i
        p=list(self.rows)[i]
        self.messages[p]=(state,value)
        self.render_row(p)
        if state!='running':
            self.bar.setRange(0,len(self.rows))
            self.bar.setValue(i+1)
        self.render_info()
    def done(self):
        w=self.worker
        self.worker=None
        self.queue.setEnabled(True)
        self.change.setEnabled(True)
        self.go.setText(self.t('Конвертировать'))
        self.go.setEnabled(True)
        self.summary=(w.stop.is_set(),w.success)
        self.render_info()
        if w.stop.is_set():
            self.bar.hide()
        w.deleteLater()
        if w.errors:
            details='\n\n'.join(name+'\n'+self.t(message) for name,message in w.errors[:5])
            QMessageBox.warning(self,self.t('Ошибка конвертации'),details[:1700])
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
