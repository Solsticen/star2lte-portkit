from pathlib import Path
import re,hashlib,json
k=Path('/home/mkla1111/s9-port-build/port-kit')
s=k/'workspace/un1ca/out/target/star2lte/work_dir/system/system/etc/floating_feature.xml'
t=s.read_text()
pattern=r'(<SEC_FLOATING_FEATURE_SYSTEM_CONFIG_SIOP_POLICY_FILENAME>)ssrm_default(</SEC_FLOATING_FEATURE_SYSTEM_CONFIG_SIOP_POLICY_FILENAME>)'
t,n=re.subn(pattern,r'\1siop_default\2',t)
assert n==1,n
out=k/'inspect/floating-feature-siop-default.xml'
out.write_text(t)
r={'source_sha256':hashlib.sha256(s.read_bytes()).hexdigest(),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'one_feature_change':'SIOP_POLICY_FILENAME ssrm_default -> siop_default','reason':'Donor SDHMS rewrites ssrm_default to siop_r13s_s5e9945, whose NPUStateMax requests are unsupported on Exynos9810. Select the app genuine generic profile; retain CPU/GPU/charging/overheat controls.','status':'OFFLINE_CONFIG_CANDIDATE_NOT_INSTALLED'}
(k/'inspect/siop-default-candidate.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))
