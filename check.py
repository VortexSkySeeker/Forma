from forma import *
from PIL import Image
import tempfile
app=QApplication([])
app.setStyle('Fusion')
app.setStyleSheet(style)
w=Window()
w.setAttribute(Qt.WA_DontShowOnScreen); w.show()
app.processEvents()
w.grab().save('start.png')
p=Path(tempfile.mkdtemp())
w.folder=p
for i in ('a','b'):
    Image.new('RGB',(16,16)).save(p/(i+'.jpg'))
w.add([p/'a.jpg',p/'b.jpg'])
w.apply_all(w.all.findText('PNG'))
app.processEvents()
w.grab().save('queue.png')
w.start()
def poll():
    if w.worker:
        QTimer.singleShot(100,poll)
    elif not (p/'a (2).png').exists():
        assert (p/'a.png').exists()
        w.start()
        QTimer.singleShot(100,poll)
    else:
        print(w.info.text(),list(p.iterdir()))
        w.close()
QTimer.singleShot(100,poll)
QTimer.singleShot(8000,app.quit)
app.exec()

