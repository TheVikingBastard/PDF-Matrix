import tarfile, pathlib
name='pymupdf-1.28.2'
with tarfile.open(f'downloads/{name}.tar.gz') as src,tarfile.open(f'{name}.tar.xz','w:xz') as out:
 for e in src:
  if e.name.startswith(name+'/tests/'):continue
  out.addfile(e,src.extractfile(e) if e.isfile() else None)
