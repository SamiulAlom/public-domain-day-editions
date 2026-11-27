"""File and checksum functions for the analysis notebooks. Loaded in each notebook namespace."""
from contextlib import contextmanager
from tempfile import NamedTemporaryFile

_owned_stages = {}

def require_writable(path):
    if not Path(path).resolve().is_relative_to(ROOT):
        raise ValueError('Write outside the reproduction directory')

def check_stage(tmp, path):
    require_writable(path)
    require_writable(tmp)
    assert tmp.resolve()!=path.resolve(), 'Staging path equals destination'
    assert tmp in _owned_stages, 'Unowned staging path'
    dest, identity = _owned_stages[tmp]
    st = tmp.lstat()
    assert (dest==path.resolve() and (st.st_dev, st.st_ino)==identity and
            st.st_nlink==1), 'Staging ownership changed'

@contextmanager
def staging(path):
    require_writable(path)
    with NamedTemporaryFile(dir=path.parent, prefix='.part-', suffix=path.suffix, delete=False) as f:
        tmp=Path(f.name)
        st=tmp.stat()
    _owned_stages[tmp]=(path.resolve(), (st.st_dev, st.st_ino))
    try:
        check_stage(tmp,path)
        yield tmp
    finally:
        try:
            if tmp.exists():
                check_stage(tmp,path)
                tmp.unlink()
        finally:
            del _owned_stages[tmp]

def now():
    return datetime.now(timezone.utc).isoformat()

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20), b''):
            h.update(chunk)
    return h.hexdigest()

def atomic(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with staging(path) as tmp:
        tmp.write_text(content, encoding='utf-8')
        if path.is_relative_to(OUT) and path.relative_to(OUT).as_posix() in globals().get('RECORDS',{}):
            validate_pending(tmp,path,artifact_rows(tmp,path))
        check_stage(tmp,path)
        tmp.replace(path)

def safe(base, rel):
    path = (base/rel).resolve()
    assert path.is_relative_to(base.resolve()), 'Path escapes project'
    return path


# Read the release inventory and any stages already produced in this run.
PRIOR = ROOT / 'prior_outputs'
MANIFEST = OUT / 'MANIFEST.md'
run_manifest = OUT / 'full' / 'manifests' / (RUN + '.json')
release = json.loads((REPO / 'data/files.json').read_text())
INDEX = {}
locations = {}
for rel, meta in release.items():
    if RAW and not meta.get('source_input'):
        continue
    INDEX[rel] = meta
    locations[rel] = REPO / meta['path']
RECORDS = {}
for path in sorted((OUT/'full/manifests').glob('*.json')):
    doc = json.loads(path.read_text())
    INDEX.update(doc['files'])
    locations.update({rel: OUT/rel for rel in doc['files']})
    if path == run_manifest:
        assert doc['config'] == CONFIG_SHA, 'Different configuration in this run directory'
        RECORDS.update(doc['files'])
def input_file(rel):
    key = rel.removeprefix('outputs/')
    path = locations.get(key)
    pin = INDEX.get(key, {}).get('sha256')
    if path is None:
        path = next((base/key for base in (OUT, PRIOR) if (base/key).is_file()), None)
        pin = JOB.get('inputs', {}).get(rel)
    if path is None or not pin or sha(path) != pin:
        raise ValueError('Missing input or SHA-256 mismatch: ' + rel)
    return path

def frame_digest():
    # The released frame retains the source row order and the order of author blocks.
    # Historical coverage records identify its full-field parent by digest.
    meta = INDEX['full/frame/frame.jsonl.gz']
    input_file('outputs/full/frame/frame.jsonl.gz')
    return meta.get('source_sha256',meta['sha256'])

def check_comparison_labels(path):
    with path.open('rb') as stream:
        if any(b'famous_yes' in line or b'famous_no' in line for line in stream):
            raise ValueError('Unexpected fame comparison in '+str(path))
def artifact_rows(tmp, path):
    if path.suffix=='.json':
        value=json.loads(tmp.read_text(encoding='utf-8'))
        return len(value) if isinstance(value,list) else 1
    if path.suffix in ('.csv','.tsv'):
        with tmp.open(encoding='utf-8',newline='') as f:
            return sum(1 for _ in csv.reader(f))-1
    raise AssertionError('Explicit row count required: '+str(path))

def validate_pending(tmp,path,rows):
    rel=Path(path).relative_to(OUT).as_posix()
    expected=RECORDS.get(rel)
    if expected:
        assert sha(tmp)==expected['sha256'] and rows==expected['rows'], 'Immutable artifact mismatch: '+rel
        assert tmp.stat().st_size==expected['bytes'], 'Immutable artifact size mismatch: '+rel

def publish(tmp,path,rows,description='derived artifact'):
    check_stage(tmp,path)
    if path.suffix in ('.csv','.json'):
        check_comparison_labels(tmp)
    validate_pending(tmp,path,rows)
    tmp.replace(path)
    return track(path,rows,description)

def track(path, rows, description='derived artifact'):
    path = Path(path)
    rel = path.relative_to(OUT).as_posix()
    assert isinstance(rows, int) and rows >= 0
    meta = {'sha256':sha(path), 'rows':rows, 'bytes':path.stat().st_size,
            'notebook':NOTEBOOK, 'description':description}
    locations[rel] = path
    RECORDS[rel] = meta
    INDEX[rel] = meta
    atomic(run_manifest, json.dumps({'build':BUILD,'config':CONFIG_SHA,'files':RECORDS},sort_keys=True,indent=2))
    # Keep all prior notebook rows. Each run has unique paths, so no collision.
    old = MANIFEST.read_text(encoding='utf-8') if MANIFEST.exists() else '| file | notebook | cell | description | sha256 | rows |\n|---|---|---|---|---|---|\n'
    old = '\n'.join(line for line in old.splitlines() if not line.startswith('| '+rel+' |') and not line.startswith('| '+run_manifest.relative_to(OUT).as_posix()+' |'))+'\n'
    old += f'| {rel} | {NOTEBOOK} | runtime | {description} | {meta["sha256"]} | {rows} |\n'
    mr = run_manifest.relative_to(OUT).as_posix()
    old += f'| {mr} | {NOTEBOOK} | runtime | per-run manifest (self hash in MANIFEST.md) | {sha(run_manifest)} | {len(RECORDS)} |\n'
    atomic(MANIFEST, old)
    cp = CHECK/'full'/RUN
    cp.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(run_manifest, cp/'manifest.json')
    return meta

def putjson(rel, value):
    path = safe(OUT, rel)
    path.parent.mkdir(parents=True,exist_ok=True)
    with staging(path) as tmp:
        tmp.write_text(json.dumps(value,sort_keys=True,indent=2,allow_nan=False),encoding='utf-8')
        publish(tmp,path,len(value) if isinstance(value,list) else 1)
    return path

def writegz(rel, rows):
    path = safe(OUT, rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    with staging(path) as tmp:
        n = 0
        with tmp.open('wb') as raw:
            with gzip.GzipFile(fileobj=raw, mode='wb', mtime=0, filename='') as z:
                for r in rows:
                    z.write((json.dumps(r, sort_keys=True, ensure_ascii=False, allow_nan=False)+'\n').encode())
                    n += 1
        return dict(file=rel, **publish(tmp,path,n))

def readgz(rel):
    with gzip.open(input_file('outputs/'+rel), 'rt', encoding='utf-8') as f:
        for line in f:
            yield json.loads(line)

def putcsv(rel, rows, fields=None):
    rows = list(rows)
    fields = fields or (list(rows[0]) if rows else ['empty'])
    path = safe(OUT, rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    with staging(path) as tmp:
        with tmp.open('w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
        publish(tmp,path,len(rows))

PROVENANCE = []
def stage(name, function, scaling=None):
    marker = OUT/f'full/frame/resume/{name}.json'
    if marker.exists():
        m = json.loads(input_file(marker.relative_to(ROOT).as_posix()).read_text())
        assert m['config'] == CONFIG_SHA
        for rel in m['files']:
            input_file('outputs/'+rel)
        PROVENANCE.extend(m.get('provenance',[]))
        return m['payload']
    before = set(RECORDS)
    provenance_start=len(PROVENANCE)
    start = time.monotonic()
    result = function()  # no exception swallowing, no retry of failed scientific stages
    # Legacy functions use atomic for some JSON/list files; register all of them.
    for folder in ('full/frame',):
        for p in (OUT/folder).rglob('*'):
            if p.is_file() and not p.name.endswith('.part') and p.relative_to(OUT).as_posix() not in RECORDS:
                suffix = p.suffix
                if suffix in ('.csv','.tsv'):
                    count = len(p.read_text(encoding='utf-8').splitlines())-1
                elif suffix=='.json':
                    value=json.loads(p.read_text(encoding='utf-8'))
                    count=len(value) if isinstance(value,list) else 1
                else:
                    raise RuntimeError('Unregistered stage artifact requires explicit row count: '+str(p))
                track(p,max(0,count))
    putjson(marker.relative_to(OUT).as_posix(), {'config':CONFIG_SHA,'payload':result,
        'files':sorted(set(RECORDS)-before),'seconds':time.monotonic()-start,
        'provenance':PROVENANCE[provenance_start:]})
    return result

def finish():
    for rel in RECORDS:
        input_file('outputs/'+rel)
    putjson(PREFIX+'/complete.json', {'complete':True,'run':RUN,'config':CONFIG_SHA})
    print('COMPLETE', RUN, 'verified artifacts:', len(RECORDS))
