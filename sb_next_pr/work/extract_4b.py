import zipfile,io,sys,pathlib
src=sys.argv[1]; D=pathlib.Path(sys.argv[2])
def bad(n): return n.startswith('/') or '..' in pathlib.PurePosixPath(n).parts
z=zipfile.ZipFile(src)
names=z.namelist()
print(len(names),'entries; bad:',[n for n in names if bad(n)])
tot=sum(i.file_size for i in z.infolist()); print('uncompressed',tot)
for n in names:
    if n.endswith('.zip') and not n.startswith('__MACOSX') and not bad(n):
        zz=zipfile.ZipFile(io.BytesIO(z.read(n)))
        if any(bad(m) for m in zz.namelist()): print('BAD nested',n); continue
        zz.extractall(D/n[:-4]); print('extracted',n,len(zz.namelist()))
    else: print('top-level non-zip:',n)
