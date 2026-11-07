from pathlib import Path
import subprocess,zipfile
K=Path('/home/mkla1111/s9-port-build/port-kit');A=K/'workspace/custom-s947b-u14d-20261007/runtime-fix/probe';A.mkdir(parents=True,exist_ok=True)
for x in ('classes','dex'):(A/x).mkdir(exist_ok=True)
subprocess.run(['javac','-source','8','-target','8','-d',str(A/'classes'),str(K/'scripts/VrrCapabilityProbe.java')],check=True)
subprocess.run(['java','-cp',str(K/'inspect/keystore-probe/r8-8.3.37.jar'),'com.android.tools.r8.D8','--min-api','28','--lib',str(K/'inspect/phonefarm-consistency/android-36.jar'),'--output',str(A/'dex'),str(A/'classes/VrrCapabilityProbe.class')],check=True)
with zipfile.ZipFile(A/'vrr-capability-probe.jar','w') as z:z.write(A/'dex/classes.dex','classes.dex')
