from pathlib import Path
import gzip,json
K=Path('/home/mkla1111/s9-port-build/port-kit');O=K/'inspect/bluetooth-restore-20261008'
P=O/'com.android.bt-dbfwplus-unsupported.apex'
with P.open('rb') as src,gzip.GzipFile(filename=str(P)+'.gz',mode='wb',mtime=0,compresslevel=9) as out:
 while chunk:=src.read(1024*1024):out.write(chunk)
print('COMPRESSED_BYTES',Path(str(P)+'.gz').stat().st_size)
