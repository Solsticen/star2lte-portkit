from pathlib import Path
import urllib.request,xml.etree.ElementTree as E,zipfile
R=Path('/home/mkla1111/s9-port-build/port-kit/inspect/phonefarm-consistency')
x=E.fromstring(urllib.request.urlopen('https://dl.google.com/android/repository/repository2-3.xml',timeout=20).read())
for p in x:
 if p.attrib.get('path')=='platforms;android-36':
  for n in p.iter():
   if n.tag.endswith('url') and n.text and n.text.endswith('.zip'):
    url='https://dl.google.com/android/repository/'+n.text
    print('OFFICIAL_PLATFORM_URL='+url,flush=True)
    z=R/'android-platform-36.zip'
    urllib.request.urlretrieve(url,z)
    with zipfile.ZipFile(z) as f:
     jar=next(n for n in f.namelist() if n.endswith('/android.jar'))
     (R/'android-36.jar').write_bytes(f.read(jar))
    print('ANDROID_SDK_JAR_READY',flush=True)
    raise SystemExit(0)
raise SystemExit('Platform36 not found')
