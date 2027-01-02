"""Application for a single local user. ALA v0.3-base, Anila Çepani."""
import json, os, secrets, shutil, subprocess, sys, tempfile, time, webbrowser, zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from datetime import datetime
from importlib.metadata import version
from urllib.parse import unquote
import ala, korpuse, citim
from ufal.udpipe import Model, Pipeline, ProcessingError

ROOT = Path(__file__).resolve().parent
LIMIT = 32 * 1024 * 1024
def read_txt(data, requested='auto'):
    """Strict decoding. Prefer Unicode, then Windows text for Albanian."""
    import codecs, re
    options={'auto','utf-8-sig','utf-16-le','utf-16-be','cp1252','cp1250','iso8859-1','iso8859-2','mac_roman'}
    if requested not in options:
        raise ValueError('Kodim i panjohur.')
    if data.startswith((b'PK\x03\x04',b'%PDF-',b'\xd0\xcf\x11\xe0',b'{\\rtf')):
        raise ValueError('Ky dokument nuk është tekst i thjeshtë. Ruajeni si TXT.')
    encoding=requested
    if requested=='auto':
        if data.startswith((codecs.BOM_UTF32_LE,codecs.BOM_UTF32_BE)):
            encoding='utf-32'
        elif data.startswith((codecs.BOM_UTF16_LE,codecs.BOM_UTF16_BE)):
            encoding='utf-16'
        elif data.startswith(codecs.BOM_UTF8):
            encoding='utf-8-sig'
        else:
            sample=data[:4096]
            if len(sample)>=4 and len(data)%2==0:
                even,odd=(sample[n::2].count(0)/len(sample[n::2]) for n in (0,1))
                if odd>.65 and even<.06:encoding='utf-16-le'
                if even>.65 and odd<.06:encoding='utf-16-be'
    candidates=['utf-8','cp1252','cp1250'] if encoding=='auto' else [encoding]
    for enc in candidates:
        try:
            text=data.decode(enc,errors='strict').removeprefix('\ufeff')
        except UnicodeDecodeError:
            continue
        if not text.strip():
            raise ValueError('Teksti është bosh ose nuk është TXT.')
        if re.search(r'[\x00-\x08\x0e-\x1f\x7f-\x9f\ufffd\ufffe\uffff]', text):
            raise ValueError('Teksti përmban shenja të palexueshme. Kontrolloni kodimin dhe formatin TXT.')
        return text.replace('\x0c','\n').replace('\x0b','\n'),enc
    raise ValueError('Teksti nuk u lexua. Provoni një kodim tjetër te Skedarë ose dosje.')

def engine():
    if version('ufal.udpipe') != '1.3.1.1':
        raise RuntimeError('Kërkohet ufal.udpipe 1.3.1.1.')
    cfg = ala.selected()
    path = ROOT/'MODELI_UDPIPE'/cfg['model']
    fingerprint = ala.sha(path)
    if fingerprint != ala.MANIFEST['models'][path.name]:
        raise RuntimeError('Modeli nuk përputhet me ALA v0.3-base.')
    ala.PROFILE = cfg['profile']
    # Use an ASCII relative path for the native Windows loader in portable mode.
    model = Model.load(str(path.relative_to(ROOT) if os.name=='nt' and Path.cwd()==ROOT else path))
    if not model:
        raise RuntimeError('Modeli nuk u hap.')
    return model, Pipeline(model,'tokenizer=normalized_spaces','','','conllu'), fingerprint

def lemmatize(source, target):
    with target.open('w', encoding='utf-8') as output:
        for _, rows in ala.blocks(source):
            line = []
            for graphic, parts in ala.surface(rows):
                line.append(' '.join(w[2] if w[2] not in ('_', '') else w[1] for w in parts))
                if 'SpaceAfter=No' not in graphic[9].split('|'):
                    line.append(' ')
            output.write(''.join(line).rstrip()+'\n')

class Project:
    def __init__(self, base, runtime, formats, full=True):
        self.model,self.pipe,self.sha = runtime
        self.formats = set(formats)
        if self.formats != {'lemma'} and (not self.formats or self.formats-{'conllu','xml','excel','vert','tsv'}):
            raise ValueError('Zgjidhni formatin e rezultatit.')
        self.full = bool(full)
        base.mkdir(parents=True,exist_ok=True)
        self.folder=Path(tempfile.mkdtemp(prefix=datetime.now().strftime('ALA_%Y%m%d_%H%M%S_'),dir=base))
        self.records=[]; self.failed=[]; self.preview=[]
        self.work=self.folder/'CoNLL-U'
        self.work.mkdir()
        self.meta={'ALA':'0.3-base','Autore':ala.AUTHOR,'UDPipe':version('ufal.udpipe'),
                   'Model SHA-256':self.sha,'Profili':ala.pipeline_signature()}
        self.archive=None
    def add(self, name, data, encoding='auto'):
        if self.archive:raise ValueError('Kjo punë ka përfunduar.')
        if len(data)>LIMIT:raise ValueError('Ndajeni skedarin në pjesë më të vogla se 32 MiB.')
        if not name.lower().endswith('.txt'):raise ValueError('Zgjidhni skedar TXT.')
        text,codec=read_txt(data,encoding)
        meta={'id':name,'title':Path(name).stem,'source':name}
        ident='D%05d_'%(len(self.records)+1)+ala.id_for(meta)
        error=ProcessingError()
        raw=self.pipe.process(text,error)
        if error.occurred():raise ValueError(error.message)
        with tempfile.TemporaryDirectory(dir=self.folder) as tmp:
            tmp=Path(tmp);src=tmp/'baza.conllu';dest=tmp/'ala.conllu';log=tmp/'rregulla.tsv'
            src.write_text(raw,encoding='utf-8')
            ala.validate_syntax(src)
            dest=src
            ns,nt=ala.xml_write(dest,tmp/'ala.xml',meta,self.sha)
            if 'xml' in self.formats:korpuse.verify_xml(dest,tmp/'ala.xml')
            sample=[]
            if 'lemma' not in self.formats and not self.preview:
                for j,(_,rows) in enumerate(ala.blocks(dest),1):
                    for r in rows:
                        if r[0].isdigit():sample.append([j,r[0],r[1],r[2],r[3],r[5],r[6],r[7]])
                        if len(sample)>=100:break
                    if len(sample)>=100:break
            files=[(dest,self.work/(ident+'.conllu'))]
            if 'lemma' in self.formats:
                lemmatize(dest,tmp/'lema.txt')
                files=[(tmp/'lema.txt',self.folder/'LEMA_TXT'/(ident+'.txt'))]
            if 'xml' in self.formats:files.append((tmp/'ala.xml',self.folder/'XML'/(ident+'.xml')))
            for source,path in files:
                path.parent.mkdir(parents=True,exist_ok=True);os.replace(source,path)
        self.records.append(dict(id=ident,meta=meta,input_encoding=codec,requested_encoding=encoding,sentences=ns,tokens=nt))
        if sample:self.preview=sample
        return dict(sentences=ns,tokens=nt,codec=codec,sample=text[:220])
    def finish(self):
        if not self.records:raise ValueError('Asnjë tekst nuk u anotua. Kontrolloni skedarët.')
        if self.archive:raise ValueError('Puna është mbyllur.')
        if 'excel' in self.formats:
            ala.export_excel(self.work,self.folder/'Excel',self.records,self.full,self.meta)
        citim.write(self.folder)
        self.meta.update(Citation=citim.APA, ORCID=citim.ORCID, formats=sorted(self.formats))
        if 'lemma' not in self.formats:korpuse.export(self.work,self.folder,self.records,self.formats)
        if 'conllu' not in self.formats:shutil.rmtree(self.work)
        result={'meta':self.meta,'documents':self.records,'errors':self.failed}
        (self.folder/'Raporti.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        archive=self.folder/'ALA.zip'
        with zipfile.ZipFile(archive,'w',compression=8,allowZip64=True) as z:
            for p in sorted(self.folder.rglob('*')):
                if p.is_file() and p!=archive:z.write(p,p.relative_to(self.folder))
        self.archive=archive
        return dict(folder=str(self.folder),preview=self.preview,documents=len(self.records),
                    sentences=sum(r['sentences'] for r in self.records),tokens=sum(r['tokens'] for r in self.records))
class Server(HTTPServer):
    def get_request(self):
        sock,addr=super().get_request();sock.settimeout(30);return sock,addr
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,body,typ='application/json',status=200):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',typ)
        self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'")
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers();self.wfile.write(body)
    def valid(self):
        return self.headers.get('Host')==self.server.host and self.path.startswith(self.server.secret)
    def do_GET(self):
        s=self.server
        if not self.valid():return self.send_error(404)
        action=self.path[len(s.secret):]
        if not action:return self.reply((ROOT/'ala_local.html').read_bytes(),'text/html; charset=utf-8')
        if action=='citation':
            return self.reply(dict(apa=citim.APA,bib=citim.BIB,info=citim.INFO,status=citim.STATUS))
        if action in s.downloads:
            path=s.downloads[action]
            self.send_response(200);self.send_header('Content-Type','text/plain; charset=utf-8' if action.endswith('.txt') else 'application/zip')
            self.send_header('Content-Disposition','attachment; filename="ALA.zip"' if action.endswith(".zip") else 'attachment; filename="ALA_lema.txt"')
            self.send_header('Content-Length',str(path.stat().st_size));self.end_headers()
            with path.open('rb') as f:shutil.copyfileobj(f,self.wfile)
        else:self.send_error(404)
    def do_POST(self):
        s=self.server
        if not self.valid() or self.headers.get('Origin')!='http://'+s.host or self.headers.get('X-ALA')!='1':
            return self.send_error(403)
        action=self.path[len(s.secret):]
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<0 or n>LIMIT:raise ValueError('Madhësia e lejuar është 32 MiB për skedar.')
            data=self.rfile.read(n)
            if action=='start':
                o=json.loads(data)
                key=secrets.token_hex(10)
                s.jobs[key]=Project(s.base,s.runtime,o['formats'],o['full'])
                return self.reply({'key':key})
            if action=='exit':
                s.running=False;return self.reply({})
            kind,key=action.split('/',1)
            if kind=='open':
                archive=s.downloads.get(key+'.zip')
                if archive is None or not archive.parent.is_dir():
                    raise ValueError('Dosja nuk u gjet. Kontrolloni shtegun te rezultatet.')
                path=archive.parent
                if os.name=='nt':os.startfile(str(path))
                else:subprocess.Popen(['open' if sys.platform=='darwin' else 'xdg-open',str(path)])
                return self.reply({})
            job=s.jobs[key]
            if kind=='file':
                name=unquote(self.headers['X-Name'])
                try:answer=job.add(name,data,self.headers.get('X-Encoding','auto'))
                except Exception as exc:
                    job.failed.append({'file':name,'error':str(exc)});raise
            elif kind=='finish':
                answer=job.finish();s.downloads[key+'.zip']=job.archive
                if 'lemma' in job.formats:
                    first=job.folder/'LEMA_TXT'/(job.records[0]['id']+'.txt')
                    with first.open(encoding='utf-8') as f:
                        sample=f.read(2001)
                    answer['lemmas']=sample[:2000]+('…' if len(sample)>2000 else '')
                    if len(job.records)==1:s.downloads[key+'.txt']=first
                del s.jobs[key]
            elif kind=='cancel':
                del s.jobs[key];answer={'folder':str(job.folder)}
            else:return self.send_error(404)
            self.reply(answer)
        except Exception as exc:self.reply({'error':str(exc)},status=400)
def main():
    runtime=engine()
    with Server(('127.0.0.1',0),Handler) as s:
        s.host='127.0.0.1:'+str(s.server_port);s.secret='/'+secrets.token_urlsafe(24)+'/'
        s.base=(ROOT.parent if (ROOT/'Python'/'python.exe').is_file() and ROOT.name=='Programi' else ROOT)/'REZULTATE_ALA';s.runtime=runtime;s.jobs={};s.downloads={};s.running=True
        url='http://'+s.host+s.secret
        print('ALA v0.3-base | Anila Çepani\n'+url+'\nMbajeni hapur këtë dritare gjatë punës.',flush=True)
        if '--no-browser' not in sys.argv:webbrowser.open(url)
        while s.running:s.handle_request()
if __name__=='__main__':main()
