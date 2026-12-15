from pathlib import Path
import csv, io, json, os, shutil, subprocess, sys, tarfile, tempfile, zipfile
from contextlib import ExitStack
from html import escape
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener
from PySide6.QtCore import QSize, QUrl, QMarginsF
from PySide6.QtGui import QTextDocument, QPdfWriter, QPageSize, QPageLayout, QImage
from PySide6.QtPdf import QPdfDocument, QPdfDocumentRenderOptions
from docx import Document
from striprtf.striprtf import rtf_to_text
import pysubs2
import openpyxl, xlrd
from defusedxml.ElementTree import fromstring

register_heif_opener()
Image.MAX_IMAGE_PIXELS = 60000000
pictures = 'png jpg webp avif heic bmp tiff gif ico tga ppm pdf'.split()
movies = 'mp4 mkv mov webm avi m4v mpeg flv ts'.split()
sound = 'mp3 wav flac m4a ogg opus aac aiff wma ac3'.split()
tables = 'xlsx csv tsv json'.split()
docs = 'pdf txt docx html md'.split()
packs = 'zip tar tar.gz tar.bz2 tar.xz'.split()
subs = 'srt vtt ass ssa'.split()
groups = {}
def group(title, sources, targets):
    for key in sources.split():
        groups[key] = (title, [t for t in targets if t != key])

group('Изображения',' '.join(pictures[:-1])+' jpeg tif heif jfif jpe psd pcx dds blp pbm pgm pnm icns cur dib qoi svg',pictures)
group('Видео',' '.join(movies)+' 3gp 3g2 mts m2ts vob wmv asf ogv rm rmvb f4v mxf divx',movies+['gif']+sound)
group('Аудио',' '.join(sound)+' aif ape alac mka amr au oga caf wv dts mp2',sound)
group('Документы','txt docx html htm md markdown rtf odt pptx epub log',docs)
group('PDF','pdf',['png','jpg','webp','txt','docx'])
group('Таблицы','csv tsv json xlsx xls',tables)
group('Архивы',' '.join(packs)+' tgz tbz2 txz',packs)
group('Субтитры',' '.join(subs),subs+['txt'])
def ext(p):
    name=p.name.lower()
    return next((e for e in packs[2:] if name.endswith('.'+e)),p.suffix.lower()[1:])

def ffmpeg():
    for folder in (Path(sys.executable).parent,Path(__file__).parent):
        if (folder/'ffmpeg.exe').is_file():
            return str(folder/'ffmpeg.exe')
    return shutil.which('ffmpeg') or next((str(p) for p in (Path.home()/'AppData/Local/Microsoft/WinGet/Packages').glob('Gyan.FFmpeg_*/ffmpeg-*/bin/ffmpeg.exe')),None)

def media(src,dst,t,stop):
    exe=ffmpeg()
    if not exe:
        raise ValueError('Поместите ffmpeg.exe рядом с Forma.exe')
    args=[exe,'-nostdin','-v','error','-protocol_whitelist','file,pipe','-i',str(src),'-map_metadata','-1']
    if t in sound:
        codec={'mp3':'libmp3lame','wav':'pcm_s16le','flac':'flac','m4a':'aac','ogg':'libvorbis','opus':'libopus','aac':'aac','aiff':'pcm_s16be','wma':'wmav2','ac3':'ac3'}[t]
        args+=['-map','0:a:0','-vn','-c:a',codec]
        if t not in ('flac','wav','aiff'):
            args+=['-ac','2','-ar','48000','-b:a','192k']
    elif t=='gif':
        args+=['-an','-filter_complex'," [0:v:0]fps=12,scale='min(720,iw)':-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse"]
    else:
        vc,ac={'webm':('libvpx-vp9','libopus'),'avi':('mpeg4','libmp3lame'),'mpeg':('mpeg2video','mp2')}.get(t,('libx264','aac'))
        args+=['-map','0:v:0','-map','0:a:0?','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-pix_fmt','yuv420p','-c:v',vc,'-c:a',ac,'-ac','2','-ar','48000']
        if vc=='libx264':
            args+=['-preset','veryfast','-crf','20']
        elif t=='webm':
            args+=['-cpu-used','4','-row-mt','1','-crf','31','-b:v','0']
        else:
            args+=['-q:v','3']
            if t=='mpeg':
                args+=['-r','25']
    with tempfile.TemporaryFile() as log:
        with subprocess.Popen(args+[str(dst)],stderr=log,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            while proc.poll() is None:
                if stop.wait(.15):
                    proc.kill()
                    raise InterruptedError()
            if proc.returncode:
                log.seek(0)
                msg=log.read(2000).decode('utf8','replace')
                raise ValueError('Нет звуковой дорожки' if 'matches no streams' in msg else msg or 'Ошибка FFmpeg')

def flat(im):
    x=im.convert('RGBA')
    bg=Image.new('RGB',x.size,'white')
    bg.paste(x,mask=x.getchannel('A'))
    return bg

def picture(src,dst,s,t):
    if s=='svg':
        from PySide6.QtSvg import QSvgRenderer
        from PySide6.QtGui import QPainter
        svg=QSvgRenderer(src.read_bytes())
        size=svg.defaultSize()
        if not svg.isValid() or size.isEmpty() or size.width()*size.height()>60000000:
            raise ValueError('Проверьте размер и содержимое SVG')
        q=QImage(size,QImage.Format_RGBA8888)
        q.fill(0)
        painter=QPainter(q)
        svg.render(painter)
        painter.end()
        im=Image.frombytes('RGBA',(q.width(),q.height()),bytes(q.constBits()))
    else:
        with Image.open(src) as f:
            im=ImageOps.exif_transpose(f)
    if t in ('jpg','pdf','ppm','bmp'):
        im=flat(im)
    else:
        im=im.convert('RGBA')
    if t=='ico':
        im=ImageOps.pad(im,(256,256))
    im.save(dst,quality=92 if t!='heic' else 85)

def decode(data):
    if data.startswith((b'\xff\xfe',b'\xfe\xff')):
        return data.decode('utf16')
    try:
        return data.decode('utf-8-sig')
    except UnicodeError:
        return data.decode('cp1251',errors='replace')

class OfflineText(QTextDocument):
    def loadResource(self,kind,url):
        return None

def document(src,dst,s,t,stop):
    doc=OfflineText()
    doc.setDefaultStyleSheet('body {font-family: Arial; font-size: 11pt}')
    if s=='pdf':
        pdf=QPdfDocument()
        if pdf.load(str(src))!=QPdfDocument.Error.None_ or not pdf.pageCount():
            raise ValueError('PDF повреждён или защищён паролем')
        if t in ('png','jpg','webp'):
            for i in range(pdf.pageCount()):
                if stop.is_set():
                    raise InterruptedError()
                size=pdf.pagePointSize(i)*2
                if size.width()*size.height()>60000000:
                    raise ValueError('Слишком большая страница PDF')
                path=dst if pdf.pageCount()==1 else dst.with_name(f'{dst.stem} — {i+1:03}.{t}')
                if not pdf.render(i,size.toSize()).save(str(path),None,94):
                    raise ValueError('Не удалось сохранить страницу')
            return
        text='\n\n'.join(pdf.getAllText(i).text() for i in range(pdf.pageCount()))
        if not text.strip():
            raise ValueError('В PDF нет текстового слоя. Для сканов требуется OCR')
    elif s=='docx':
        d=Document(src)
        text='\n'.join([p.text for p in d.paragraphs]+['\t'.join(c.text for c in r.cells) for table in d.tables for r in table.rows])
    elif s in ('pptx','odt','epub'):
        with zipfile.ZipFile(src) as z:
            if s=='odt':
                names=['content.xml']
            elif s=='pptx':
                names=sorted([n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')],key=lambda n:int(Path(n).stem[5:]))
            else:
                names=[n for n in z.namelist() if n.endswith(('.html','.xhtml','.htm'))]
            parts=[]
            for n in names:
                if s=='epub':
                    doc.setHtml(decode(z.read(n)))
                    parts.append(doc.toPlainText())
                else:
                    parts.extend(''.join(p.itertext()) for p in fromstring(z.read(n)).iter() if p.tag.split('}')[-1] in ('p','h'))
            text='\n'.join(parts)
    else:
        text=decode(src.read_bytes())
        if s=='rtf':
            text=rtf_to_text(text)
    if s in ('html','htm'):
        doc.setHtml(text)
    elif s in ('md','markdown'):
        doc.setMarkdown(text)
    else:
        doc.setPlainText(text)
    text=doc.toPlainText()
    text="".join(c for c in text if c in "\t\r\n" or ord(c)>=32 and ord(c) not in (65534,65535))
    if t=='pdf':
        writer=QPdfWriter(str(dst))
        writer.setPageSize(QPageSize(QPageSize.A4))
        writer.setPageMargins(QMarginsF(18,18,18,18),QPageLayout.Millimeter)
        doc.print_(writer)
        del writer
    elif t=='docx':
        d=Document()
        for line in text.splitlines():
            d.add_paragraph(line)
        d.save(dst)
    else:
        dst.write_text(doc.toHtml() if t=='html' else doc.toMarkdown() if t=='md' else text,encoding='utf8')



def sheet(src,dst,s,t):
    if s=='xlsx':
        book=openpyxl.load_workbook(src,read_only=True,data_only=True)
        try:
            rows=list(book.worksheets[0].values)
        finally:
            book.close()
    elif s=='xls':
        book=xlrd.open_workbook(str(src)).sheet_by_index(0)
        rows=[book.row_values(i) for i in range(book.nrows)]
    elif s=='json':
        data=json.loads(decode(src.read_bytes()))
        if isinstance(data,dict):
            data=[data]
        if not isinstance(data,list) or not data:
            raise ValueError('Нужен массив объектов или строк таблицы')
        if all(isinstance(r,dict) for r in data):
            keys=list(dict.fromkeys(k for r in data for k in r))
            rows=[keys]+[[r.get(k) for k in keys] for r in data]
        elif all(isinstance(r,list) for r in data):
            rows=data
        else:
            raise ValueError('Ожидается массив объектов или массив массивов')
    else:
        text=decode(src.read_bytes())
        sep='\t' if s=='tsv' else ','
        if s=='csv':
            try:
                sep=csv.Sniffer().sniff(text[:8192],delimiters=',;\t|').delimiter
            except csv.Error:
                pass
        rows=list(csv.reader(io.StringIO(text),delimiter=sep))
    if not rows:
        raise ValueError('Таблица пуста')
    def value(x):
        return json.dumps(x,ensure_ascii=False) if isinstance(x,(dict,list)) else x
    if t=='xlsx':
        book=openpyxl.Workbook()
        ws=book.active
        for i,row in enumerate(rows,1):
            for j,x in enumerate(row,1):
                cell=ws.cell(i,j,value(x))
                if isinstance(value(x),str):
                    cell.data_type='s'
        book.save(dst)
    elif t=='json':
        keys=[str(k) if k is not None else '' for k in rows[0]]
        if len(set(keys))!=len(keys) or '' in keys or any(len(r)>len(keys) for r in rows):
            raise ValueError('В первой строке нужны уникальные заголовки всех столбцов')
        dst.write_text(json.dumps([dict(zip(keys,r)) for r in rows[1:]],default=str,ensure_ascii=False,indent=2),encoding='utf8')
    else:
        with dst.open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f,delimiter='\t' if t=='tsv' else ',').writerows([value(x) for x in r] for r in rows)

def archive(src,dst,s,t,stop):
    with ExitStack() as stack:
        if s=='zip':
            z=stack.enter_context(zipfile.ZipFile(src))
            items=((m.filename,m.file_size,m.is_dir(),m) for m in z.infolist())
            read=z.open
        else:
            z=stack.enter_context(tarfile.open(src))
            items=((m.name,m.size,m.isdir(),m) for m in z)
            read=z.extractfile
        if t=='zip':
            out=stack.enter_context(zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED))
        else:
            out=stack.enter_context(tarfile.open(dst,'w:'+t[4:]))
        for name,size,folder,m in items:
            if stop.is_set():
                raise InterruptedError()
            name=name.replace('\\','/')
            if name.startswith('/') or ':' in name or '..' in name.split('/') or (s!='zip' and not (folder or m.isfile())):
                raise ValueError('Архив содержит ссылки или недопустимые пути')
            if t=='zip':
                if folder:
                    out.mkdir(name.rstrip('/')+'/')
                else:
                    with read(m) as a,out.open(name,'w',force_zip64=size>=2**31) as b:
                        shutil.copyfileobj(a,b)
            else:
                info=tarfile.TarInfo(name)
                if folder:
                    info.type=tarfile.DIRTYPE
                    info.mode=0o755
                    out.addfile(info)
                else:
                    info.size=size
                    with read(m) as a:
                        out.addfile(info,a)

def convert(src,t,folder,stop):
    s=ext(src)
    kind,options=groups[s]
    if t not in options:
        raise ValueError('Недоступная пара форматов')
    folder.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        dst=Path(temp)/('result.'+t)
        if kind in ('Видео','Аудио'):
            media(src,dst,t,stop)
        elif kind=='Изображения':
            picture(src,dst,s,t)
        elif kind=='Таблицы':
            sheet(src,dst,s,t)
        elif kind=='Архивы':
            archive(src,dst,s,t,stop)
        elif kind=='Субтитры':
            f=pysubs2.SSAFile.from_string(decode(src.read_bytes()),format_=s)
            dst.write_text('\n'.join(e.plaintext for e in f) if t=='txt' else f.to_string(t),encoding='utf8')
        else:
            document(src,dst,s,t,stop)
        if stop.is_set():
            raise InterruptedError()
        files=sorted(Path(temp).iterdir())
        if not files or any(not p.stat().st_size for p in files):
            raise ValueError('Получился пустой файл')
        result=[]
        for p in files:
            base=src.name[:-len(s)-1]+p.name[6:-len(t)-1]
            n=1
            while True:
                suffix='' if n==1 else f' ({n})'
                dest=folder/f'{base}{suffix}.{t}'
                try:
                    p.rename(dest)
                    result.append(dest)
                    break
                except FileExistsError:
                    n+=1
        return result


