from pathlib import Path
import json,hashlib
W=Path('/home/mkla1111/s9-port-build/port-kit/workspace/un1ca/out/target/star2lte/work_dir')
paths=['system/system/app/TEEgrisTuiService/TEEgrisTuiService.apk','system/system/priv-app/imsservice/imsservice.apk','system/system/priv-app/ImsLogger/ImsLogger.apk','system/system/app/ImsSettings/ImsSettings.apk','system/system/app/BluetoothAgent/BluetoothAgent.apk','system/system/app/BluetoothMidiService/BluetoothMidiService.apk','system/system/priv-app/SecureFolder/SecureFolder.apk','system/system/priv-app/SKMSAgent/SKMSAgent.apk','system/system/priv-app/KnoxMposAgent/KnoxMposAgent.apk','system/system/priv-app/TasManager/TasManager.apk']
a=[dict(build_path=p,sha256=hashlib.sha256((W/p).read_bytes()).hexdigest()) for p in paths]
R=Path('/home/mkla1111/s9-port-build/port-kit/inspect/phonefarm-consistency');(R/'build-remove-apks.json').write_text(json.dumps(a,indent=2));print('REVIEWED_CONSUMER_APKS='+str(len(a)))
