#!/usr/bin/env python3
"""OpenRoot full-text v2: filesystem + SQLite intake, baseline, dossier, private secrets file."""
import argparse, base64, collections, datetime, fcntl, gzip, hashlib, heapq, hmac, io
import json, os, re, sqlite3, stat, sys, time, urllib.request, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

VERSION='fulltext-v2.0'
PODS=('knowledge','system','manual')
PSEUDO=('/proc','/sys','/dev','/run')
MANUALS={
 'tower':'https://dl.dell.com/topicspdf/optiplex-3060-desktop_Service-Manual_en-us.pdf',
 'sff':'https://dl.dell.com/topicspdf/optiplex-3060-desktop_owners-manual3_en-us.pdf',
 'micro':'https://dl.dell.com/topicspdf/optiplex-3060-desktop_Service-Manual3_en-us.pdf'}
RULES=[
 ('private_key',re.compile(r'-----BEGIN (?:[A-Z0-9 ]*PRIVATE KEY)-----[\s\S]*?-----END (?:[A-Z0-9 ]*PRIVATE KEY)-----')),
 ('github_token',re.compile(r'\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})\b')),
 ('aws_access_id',re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b')),
 ('bearer',re.compile(r'(?i)\bBearer[ \t]+[A-Za-z0-9._~+/=-]{12,}')),
 ('jwt_candidate',re.compile(r'\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b'))]
ASSIGN=re.compile(r"""(?im)(["']?\b[A-Z0-9_]*(?:PASSWORD|PASSWD|API_KEY|TOKEN|SECRET|PRIVATE_KEY|ACCESS_KEY)[A-Z0-9_]*["']?\s*[:=]\s*["']?)([^\r\n"']+)""")

def digest(data): return hashlib.sha256(data).hexdigest()
def qi(s): return '"'+s.replace('"','""')+'"'
def tokens(s): return re.findall(r'[^\W_]+',s.casefold())
def dump(path,obj):
    tmp=path.with_name(path.name+'.tmp'); tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)); tmp.replace(path)
def source_db(path):
    c=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=5)
    c.execute('PRAGMA query_only=ON'); return c

class SecretsFile:
    """Private JSONL file; not SQLite, not encrypted, not part of ordinary FTS."""
    def __init__(self,state):
        import uuid
        self.uuid=uuid
        folder=state/'private'
        folder.mkdir(mode=0o700,exist_ok=True)
        if folder.is_symlink(): raise RuntimeError('Private directory must not be a symbolic link.')
        folder.chmod(0o700)
        self.path=folder/'secrets'
        flags=os.O_WRONLY|os.O_CREAT|os.O_APPEND|getattr(os,'O_NOFOLLOW',0)
        fd=os.open(self.path,flags,0o600)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd); raise RuntimeError('secrets must be a regular file.')
        os.fchmod(fd,0o600)
        self.file=os.fdopen(fd,'a',encoding='utf-8')
        self.known={}
        for row in self.records():
            obj={k:row[k] for k in ('candidate','kind','source','part','value') if k in row}
            self.known[json.dumps(obj,sort_keys=True,ensure_ascii=False)]=row['id']
    def records(self):
        with self.path.open(encoding='utf-8') as f:
            for number,line in enumerate(f,1):
                if not line.strip(): continue
                try:
                    row=json.loads(line)
                    if not isinstance(row,dict) or 'id' not in row: raise ValueError()
                    yield row
                except ValueError:
                    raise RuntimeError('Malformed secrets record at line '+str(number)+'. Original file preserved.')
    def store(self,value,kind,locator,part,identity=None):
        obj={'candidate':True,'kind':kind,'source':locator,'part':part,'value':value}
        signature=json.dumps(obj,sort_keys=True,ensure_ascii=False)
        if signature in self.known and identity is None: return self.known[signature]
        if identity and any(r['id']==identity for r in self.records()): return identity
        identity=identity or self.uuid.uuid4().hex
        fcntl.flock(self.file.fileno(),fcntl.LOCK_EX)
        try:
            self.file.write(json.dumps({'id':identity,**obj},ensure_ascii=False)+'\n')
            self.file.flush(); os.fsync(self.file.fileno())
        finally: fcntl.flock(self.file.fileno(),fcntl.LOCK_UN)
        self.known[signature]=identity
        return identity
    def redact(self,text,locator,part,force=False):
        ids=[]
        def hide(value,kind):
            identity=self.store(value,kind,locator,part); ids.append(identity)
            return '[SECRET_REF:'+identity+']'
        if force and text: return hide(text,'restricted_file_segment'),ids
        for kind,pattern in RULES:
            text=pattern.sub(lambda m:hide(m.group(0),kind),text)
        def assignment(m):
            value=m.group(2).strip()
            if 'SECRET_REF' in m.group(1).upper() or value.startswith('[SECRET_REF:') or not value:
                return m.group(0)
            return m.group(1)+hide(value,'assignment_candidate')
        return ASSIGN.sub(assignment,text),ids
    def flush(self):
        self.file.flush(); os.fsync(self.file.fileno())
    def query(self,query,reveal=False,identity=None):
        words=set(tokens(query))
        for row in self.records():
            if identity and row['id']!=identity: continue
            haystack=set(tokens(' '.join(str(row.get(k,'')) for k in ('kind','source','value'))))
            if words and not words.issubset(haystack): continue
            result=dict(row)
            if not reveal: result.pop('value',None)
            yield result


class Index:
    def __init__(self,state):
        self.state=state; self.vault=SecretsFile(state); self.pods={}; self.stats=collections.Counter()
        self.report=state/'coverage.jsonl'; self.pending=0
        for pod in PODS:
            c=sqlite3.connect(state/(pod+'.pod.sqlite3'))
            c.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS sources(id INTEGER PRIMARY KEY,locator TEXT UNIQUE,kind TEXT,metadata TEXT,status TEXT);
            CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY,sha256 TEXT UNIQUE,body TEXT);
            CREATE TABLE IF NOT EXISTS refs(cid INTEGER,sid INTEGER,part INTEGER,secret_refs TEXT,UNIQUE(cid,sid,part));
            CREATE INDEX IF NOT EXISTS refs_cid ON refs(cid);
            CREATE INDEX IF NOT EXISTS refs_sid ON refs(sid);
            CREATE VIRTUAL TABLE IF NOT EXISTS words USING fts5(body,content='chunks',content_rowid='id',tokenize='unicode61 remove_diacritics 0',detail=full);
            CREATE TRIGGER IF NOT EXISTS chunk_ai AFTER INSERT ON chunks BEGIN INSERT INTO words(rowid,body) VALUES(new.id,new.body); END;
            """)
            self.pods[pod]=c
    def event(self,locator,status,**extra):
        self.stats[status]+=1
        with self.report.open('a') as f: f.write(json.dumps({'source':locator,'status':status,**extra})+'\n')
    def add(self,pod,locator,segments,kind,meta,force=False):
        c=self.pods[pod]
        c.execute('INSERT OR IGNORE INTO sources(locator) VALUES(?)',(locator,))
        sid=c.execute('SELECT id FROM sources WHERE locator=?',(locator,)).fetchone()[0]
        c.execute('DELETE FROM refs WHERE sid=?',(sid,))
        c.execute('UPDATE sources SET kind=?,metadata=?,status=? WHERE id=?',(kind,json.dumps(meta),'in_progress',sid))
        count=0; text_hash=hashlib.sha256()
        try:
            for part,text in enumerate(segments):
                if not isinstance(text,str): continue
                text_hash.update(text.encode('utf-8',errors='replace'))
                clean,ids=self.vault.redact(text,locator,part,force)
                if not clean: continue
                identity=digest(clean.encode())
                c.execute('INSERT OR IGNORE INTO chunks(sha256,body) VALUES(?,?)',(identity,clean))
                cid=c.execute('SELECT id FROM chunks WHERE sha256=?',(identity,)).fetchone()[0]
                c.execute('INSERT OR IGNORE INTO refs VALUES(?,?,?,?)',(cid,sid,part,json.dumps(ids)))
                count+=1; self.stats['secret_references']+=len(ids)
                if count%100==0: c.commit(); self.vault.flush()
            meta=dict(meta,extracted_text_sha256=text_hash.hexdigest(),segments=count)
            status='indexed' if count else 'indexed_empty'
            c.execute('UPDATE sources SET status=?,metadata=? WHERE id=?',(status,json.dumps(meta),sid))
            self.event(locator,status,pod=pod,segments=count)
        except Exception as exc:
            c.execute('UPDATE sources SET status=? WHERE id=?',('partial',sid))
            self.event(locator,'partial',error=type(exc).__name__,pod=pod)
        self.pending+=1
        if self.pending%256==0:
            for db in self.pods.values(): db.commit()
            self.vault.flush()
    def finish(self):
        for c in self.pods.values(): c.commit()
        self.vault.flush()
        report={'version':VERSION,'counts':dict(self.stats),'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                'scope':'readable persistent regular files and SQLite logical text cells within requested roots',
                'limits':['pseudo filesystems excluded','unsupported binaries not interpreted as documents','no OCR or general archive-member extraction',
                          'secret detection is heuristic, not a guarantee','original secret-bearing sources remain unchanged',
                          'text boundaries and encodings can affect extraction','no synchronized filesystem-wide snapshot'],
                'models_called':0,'trimming_during_build':False,'walk_finished':bool(self.stats['walk_finished'])}
        dump(self.state/'coverage-summary.json',report); print(json.dumps(report,indent=2),flush=True)

def chunks(stream,minimum=65536):
    pending=''
    while True:
        block=stream.read(minimum)
        if not block:
            if pending: yield pending
            return
        pending+=block
        # Keep words intact. A giant no-whitespace run remains one segment.
        if len(pending)>=minimum:
            boundary=pending.rfind('\n')
            begins=list(re.finditer(r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----',pending))
            ends=list(re.finditer(r'-----END [A-Z0-9 ]*PRIVATE KEY-----',pending))
            if begins and (not ends or begins[-1].start()>ends[-1].start()):
                boundary=pending.rfind('\n',0,begins[-1].start())
            if boundary>0:
                yield pending[:boundary+1]; pending=pending[boundary+1:]

def classify(path):
    s=str(path)
    return 'system' if s.startswith(('/usr/','/lib/','/lib64/','/bin/','/sbin/','/etc/','/var/','/boot/','/opt/','/snap/')) else 'knowledge'

def restricted(path):
    return (path.name in {'id_rsa','id_ed25519','id_ecdsa','credentials','.netrc','shadow','gshadow','hosts.yml'}
            or path.suffix.lower() in {'.pem','.key','.p12','.pfx'})

def text_segments(path):
    suffix=path.suffix.lower()
    if suffix=='.pdf':
        from pypdf import PdfReader
        for page in PdfReader(str(path)).pages:
            yield from chunks(io.StringIO(page.extract_text() or ''))
    elif suffix in {'.docx','.odt'}:
        with zipfile.ZipFile(path) as z:
            members=[n for n in z.namelist() if n.startswith('word/') and n.endswith('.xml')] if suffix=='.docx' else ['content.xml']
            for member in members:
                with z.open(member) as f:
                    if suffix=='.odt':
                        root=ET.parse(f).getroot()
                        yield from chunks(io.StringIO(' '.join(root.itertext())))
                    else:
                        for event,el in ET.iterparse(f,events=('end',)):
                            if el.tag.endswith('}t') and el.text: yield el.text+'\n'
                            el.clear()
    else:
        opener=gzip.open if suffix=='.gz' else open
        with opener(path,'rt',encoding='utf-8-sig',errors='replace') as f: yield from chunks(f)

def ingest_file(index,path,locator=None,pod=None):
    locator=locator or str(path); pod=pod or classify(path)
    before=path.stat(); meta={'path':str(path),'bytes':before.st_size,'mtime_ns':before.st_mtime_ns,'mode':stat.S_IMODE(before.st_mode)}
    with path.open('rb') as f: head=f.read(8192)
    if head.startswith(b'SQLite format 3\x00'):
        ingest_sqlite(index,path,pod); return
    force=restricted(path)
    supported=path.suffix.lower() in {'.pdf','.docx','.odt','.gz'}
    binary=(b'\x00' in head or (head and sum(x<9 or 13<x<32 for x in head)>len(head)*.05))
    if binary and not supported and not force:
        index.event(locator,'binary_metadata_only',pod=pod,**meta); return
    if force and binary:
        def encrypted_parts():
            with path.open('rb') as f:
                while True:
                    block=f.read(65536)
                    if not block: break
                    yield 'base64:'+base64.b64encode(block).decode()
        segments=encrypted_parts()
    else: segments=text_segments(path)
    index.add(pod,locator,segments,'file',meta,force)
    after=path.stat()
    if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
        index.event(locator,'changed_during_read')

def ingest_sqlite(index,path,pod):
    c=None
    try:
        c=source_db(path); c.execute('BEGIN')
        tables=c.execute("SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
        virtual={name for name,sql in tables if re.search(r'using\s+fts[345]',sql or '',re.I)}
        for name,sql in tables:
            if name.startswith('sqlite_') or any(name.startswith(v+'_') for v in virtual): continue
            # Logical tables and FTS documents are both scanned; physical FTS internals are not documents.
            try:
                cursor=c.execute('SELECT * FROM '+qi(name)); columns=[x[0] for x in cursor.description]
                for ordinal,row in enumerate(cursor,1):
                    index.stats['sqlite_rows_examined']+=1
                    if index.stats['sqlite_rows_examined']%10000==0:
                        print('SQLITE_ROWS_EXAMINED',index.stats['sqlite_rows_examined'],flush=True)
                    sensitive=re.compile(r'(password|passwd|token|secret|api[_-]?key|private[_-]?key|access[_-]?key)',re.I)
                    row_label=any(isinstance(v,str) and sensitive.search(v) for k,v in zip(columns,row) if k.lower() in {'key','name','setting','label','type'})
                    secret_table=bool(sensitive.search(name))
                    for column,value in zip(columns,row):
                        force=bool(secret_table or sensitive.search(column) or (row_label and column.lower() in {'value','data','content','body'}))
                        loc=f'{path}::table={name}::row={ordinal}::column={column}'
                        if isinstance(value,str):
                            index.add(pod,loc,chunks(io.StringIO(value)),'sqlite_text',{'db':str(path),'table':name,'row_ordinal':ordinal,'column':column},force)
                        elif isinstance(value,bytes):
                            if force:
                                index.add(pod,loc,['base64:'+base64.b64encode(value).decode()],'restricted_blob',{'encoding':'base64'},True)
                            else: index.stats['sqlite_blob_cells_not_decoded']+=1
            except sqlite3.Error as exc:
                index.event(str(path)+'::table='+name,'table_error',error=type(exc).__name__)
    except Exception as exc: index.event(str(path),'database_error',error=type(exc).__name__)
    finally:
        if c is not None: c.close()

def walk(roots,state,index):
    stack=list(reversed(roots)); seen=set()
    while stack:
        path=stack.pop()
        try:
            resolved=path.resolve(strict=True)
            if resolved==state or state in resolved.parents: continue
            if any(str(resolved)==x or str(resolved).startswith(x+'/') for x in PSEUDO):
                index.event(str(path),'pseudo_filesystem_excluded'); continue
            s=resolved.stat()
            if stat.S_ISDIR(s.st_mode):
                key=(s.st_dev,s.st_ino)
                if key in seen:
                    index.event(str(path),'directory_alias_not_rewalked',target=str(resolved)); continue
                seen.add(key)
                try: stack.extend(sorted(path.iterdir(),reverse=True))
                except OSError as exc: index.event(str(path),'unreadable_directory',error=type(exc).__name__)
            elif stat.S_ISREG(s.st_mode): yield path
            else: index.event(str(path),'special_file_excluded')
        except (OSError,RuntimeError) as exc: index.event(str(path),'unreadable_or_broken',error=type(exc).__name__)

def manuals(index,forms):
    folder=index.state/'manual-sources'; folder.mkdir(exist_ok=True)
    for form in forms:
        url=MANUALS[form]; path=folder/(form+'-service-manual.pdf')
        print('DELL_MANUAL',form,flush=True)
        try:
            if not path.exists():
                request=urllib.request.Request(url,headers={'User-Agent':'OpenRoot-local-manual-loader/2'})
                with urllib.request.urlopen(request,timeout=60) as response, path.with_suffix('.part').open('wb') as f:
                    while True:
                        block=response.read(1024*1024)
                        if not block: break
                        f.write(block)
                path.with_suffix('.part').replace(path)
            ingest_file(index,path,locator=url,pod='manual')
        except Exception as exc: index.event(url,'manual_download_or_extract_error',error=type(exc).__name__)

def build(args,state):
    index=Index(state)
    for c in index.pods.values():
        c.execute("UPDATE sources SET status='not_seen_this_scan'"); c.commit()
    try:
        if args.manuals: manuals(index,args.form or list(MANUALS))
        roots=[Path(p).expanduser().absolute() for p in (args.root or ['/'])]
        count=0
        for path in walk(roots,state,index):
            try: ingest_file(index,path)
            except Exception as exc: index.event(str(path),'file_error',error=type(exc).__name__)
            count+=1
            if count%100==0:
                print('FILES_EXAMINED',count,'INDEXED',index.stats['indexed'],'ERRORS',sum(v for k,v in index.stats.items() if 'error' in k),flush=True)
        index.stats['regular_files_examined']=count; index.stats['walk_finished']=1
    finally: index.finish()

def pod_connections(state,selection):
    for pod in PODS:
        if selection!='all' and selection!=pod: continue
        path=state/(pod+'.pod.sqlite3')
        if path.exists(): yield pod,source_db(path)

def refs(c,cid):
    rows=c.execute(
        "SELECT s.locator,r.part,s.status,r.secret_refs,s.kind,s.metadata "
        "FROM refs r JOIN sources s ON s.id=r.sid "
        "WHERE r.cid=? AND s.status IN ('indexed','partial') "
        "ORDER BY s.locator,r.part",
        (cid,)
    )
    return [
        {
            'source': locator,
            'part': part,
            'source_status': status,
            'secret_refs': json.loads(secret_refs),
            'source_kind': kind,
            'metadata': json.loads(metadata) if metadata else {},
        }
        for locator,part,status,secret_refs,kind,metadata in rows
    ]

def search(args,state):
    terms=tokens(args.query)
    if not terms: raise SystemExit('Supply words to search.')
    expression=' AND '.join('"'+x.replace('"','""')+'"' for x in terms)
    start=time.perf_counter(); out=state/('dossier-'+str(time.time_ns())+'.jsonl')
    total=0; chosen=[]; serial=0
    with out.open('w') as f:
        for pod,c in pod_connections(state,args.pod):
            try:
                for cid,identity,body in c.execute('SELECT c.id,c.sha256,c.body FROM words JOIN chunks c ON c.id=words.rowid WHERE words MATCH ? ORDER BY rank',(expression,)):
                    locations=refs(c,cid)
                    if not locations: continue
                    record={'pod':pod,'chunk_sha256':identity,'body':body,'locations':locations}
                    f.write(json.dumps(record,ensure_ascii=False)+'\n'); total+=1
                    if args.trim:
                        score=sum(body.casefold().count(x) for x in terms)
                        serial+=1
                        entry=(score,serial,record)
                        if len(chosen)<args.trim_candidates: heapq.heappush(chosen,entry)
                        elif entry[:2]>chosen[0][:2]: heapq.heapreplace(chosen,entry)
            finally: c.close()
    result={'all_matching_chunks':total,'untrimmed_dossier':str(out),'seconds':time.perf_counter()-start,'trimmed':args.trim}
    if args.trim:
        remaining=args.chars; compact=[]
        for score,serial,r in sorted(chosen,key=lambda x:-x[0]):
            if remaining<=0: break
            # Non-destructive excerpt selection, not executable-code optimization.
            for line in r['body'].splitlines(keepends=True):
                if any(t in line.casefold() for t in terms) and remaining>0:
                    excerpt=line[:remaining]; remaining-=len(excerpt)
                    compact.append({'chunk_sha256':r['chunk_sha256'],'excerpt':excerpt,'locations':r['locations']})
        dest=out.with_suffix('.trimmed.json'); dump(dest,compact); result['trimmed_dossier']=str(dest)
    dump(state/'last-search.json',result); print(json.dumps(result,indent=2))

def baseline(args,state):
    start=time.perf_counter(); rows=chars=matches=locations=0; h=hashlib.sha256()
    terms=tokens(args.query or '')
    for pod,c in pod_connections(state,args.pod):
        try:
            for cid,body in c.execute("SELECT id,body FROM chunks WHERE EXISTS(SELECT 1 FROM refs r JOIN sources s ON s.id=r.sid WHERE r.cid=chunks.id AND s.status IN ('indexed','partial')) ORDER BY id"):
                # Deliberately no MATCH, LIMIT, cache lookup, model call, or dossier trimming.
                rows+=1; chars+=len(body); h.update(body.encode())
                if not terms or all(x in body.casefold() for x in terms):
                    matches+=1
                    locations+=c.execute("SELECT count(*) FROM refs r JOIN sources s ON s.id=r.sid WHERE cid=? AND s.status IN ('indexed','partial')",(cid,)).fetchone()[0]
        finally: c.close()
    report={'mode':'exhaustive_index_body_walk','chunks_read':rows,'characters_read':chars,
            'matching_chunks':matches,'matching_source_segments':locations,'body_walk_sha256':h.hexdigest(),
            'seconds':time.perf_counter()-start,'query':args.query,'match_semantics':'casefolded literal substrings, not FTS token equivalence',
            'models_called':0,'cache_used':False,'trimming':False,'secrets':'only redacted ordinary index; secrets file explicitly separate'}
    dump(state/'baseline-receipt.json',report); print(json.dumps(report,indent=2))

def where_used(args,state):
    needle=args.path; basename=Path(needle).name
    out=state/('where-used-'+str(time.time_ns())+'.jsonl'); count=0
    with out.open('w') as f:
        for pod,c in pod_connections(state,'all'):
            try:
                ids={r[0] for r in c.execute('SELECT id FROM sources WHERE locator=?',(needle,))}
                same={r[0] for sid in ids for r in c.execute('SELECT cid FROM refs WHERE sid=?',(sid,))}
                for cid,body in c.execute("SELECT id,body FROM chunks WHERE EXISTS(SELECT 1 FROM refs r JOIN sources s ON s.id=r.sid WHERE r.cid=chunks.id AND s.status IN ('indexed','partial')) ORDER BY id"):
                    if cid in same or needle in body or (args.basename and basename in body):
                        f.write(json.dumps({'pod':pod,'match':'shared_segment' if cid in same else 'literal_reference',
                                            'locations':refs(c,cid),'body':body},ensure_ascii=False)+'\n'); count+=1
            finally:c.close()
    print(json.dumps({'matches':count,'output':str(out),'meaning':'shared indexed segments or static textual references; not proof of runtime use'},indent=2))

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--state',default=str(Path.home()/'.local/state/openroot-fulltext-v2'))
    s=p.add_subparsers(dest='command',required=True)
    b=s.add_parser('build'); b.add_argument('--root',action='append'); b.add_argument('--manuals',action='store_true'); b.add_argument('--form',action='append',choices=list(MANUALS))
    q=s.add_parser('search'); q.add_argument('query'); q.add_argument('--pod',choices=['all',*PODS],default='knowledge'); q.add_argument('--trim',action='store_true'); q.add_argument('--chars',type=int,default=12000); q.add_argument('--trim-candidates',type=int,default=128)
    b=s.add_parser('baseline'); b.add_argument('query',nargs='?',default=''); b.add_argument('--pod',choices=['all',*PODS],default='all')
    q=s.add_parser('where-used'); q.add_argument('path'); q.add_argument('--basename',action='store_true')
    q=s.add_parser('secrets'); q.add_argument('query',nargs='?',default=''); q.add_argument('--reveal',action='store_true'); q.add_argument('--id')
    s.add_parser('status')
    args=p.parse_args(); state=Path(args.state).expanduser().resolve(); state.mkdir(parents=True,exist_ok=True,mode=0o700)
    if state.stat().st_mode & 0o077: raise SystemExit('State directory permissions must be 700.')
    if args.command=='build':
        lock=(state/'build.lock').open('w')
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: print('An existing build is already using this output directory.'); return
        build(args,state)
    elif args.command=='search': search(args,state)
    elif args.command=='baseline': baseline(args,state)
    elif args.command=='where-used': where_used(args,state)
    elif args.command=='secrets':
        handler=SecretsFile(state)
        for obj in handler.query(args.query,args.reveal,args.id):
            print(json.dumps(obj,ensure_ascii=False))
    else:
        for name in ('coverage-summary.json','baseline-receipt.json','last-search.json'):
            f=state/name
            if f.exists():print(name+'\n'+f.read_text())

if __name__=='__main__':main()
