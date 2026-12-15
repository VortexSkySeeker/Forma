from engine import *
import threading, traceback
from PySide6.QtWidgets import QApplication
app=QApplication([])
stop=threading.Event()
p=Path(tempfile.mkdtemp())
out=p/'Готово'
Image.new('RGBA',(121,100),'green').save(p/'тест.png')
(p/'тест.txt').write_text('Привет, мир\nКнига',encoding='utf8')
(p/'тест.csv').write_text('Имя;Номер\nДен;12',encoding='utf8')
(p/'тест.srt').write_text('1\n00:00:00,000 --> 00:00:01,000\nТекст\n',encoding='utf8')
with zipfile.ZipFile(p/'тест.zip','w') as z:
    z.write(p/'тест.txt','тест.txt')
    z.mkdir('dir/')
subprocess.run([ffmpeg(),'-v','error','-f','lavfi','-i','color=blue:s=320x240:d=0.4','-f','lavfi','-i','sine=duration=0.4',str(p/'тест.mp4')],check=True)
total=0
fails=0
def check(src,t):
    global total,fails
    total+=1
    try:
        f=convert(src,t,out,stop)[0]
        if t in packs and t!='zip':
            with tarfile.open(f) as z:
                assert z.extractfile('тест.txt').read()==(p/'тест.txt').read_bytes()
        if t in pictures[:-1]:
            with Image.open(f) as im:
                im.load()
        print(src.suffix,t,'OK',flush=True)
        return f
    except Exception:
        fails+=1
        traceback.print_exc()
for s in ('txt','csv','srt','zip','png','mp4'):
    for t in groups[s][1]:
        f=check(p/('тест.'+s),t)
        if f and (s,t) in [('txt','pdf'),('txt','docx'),('csv','xlsx'),('zip','tar.gz'),('srt','vtt'),('png','heic')]:
            for u in groups[t][1]:
                if t!='heic' or u=='png':
                    check(f,u)
print(total,fails)
sys.exit(bool(fails))
