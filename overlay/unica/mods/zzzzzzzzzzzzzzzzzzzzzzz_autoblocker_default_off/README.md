S9+ phonefarm/trust profile default only. A bounded oneshot helper starts at
zygote startup and retries at boot_completed. It seeds user0 System
rampart_suw_main_on=0 only when absent; existing0/1 values are preserved.
SetupWizard reads this value for its initial Auto Blocker checkbox and saves
the user's choice. Original Rampart handles protected Secure settings and
USB enforcement after setup. No protected Secure switch, blocked flags,
signature check, APK bytes or ADB state is overridden by this module.
Root-owned system code uses existing shell service domain/UID under Enforcing.
No app-data wipe or setup/provisioning reset. Existing device's requested OFF
choice migrated once via normal System setting command. Runtime missing-value
and existing-value behavior tested. Automatic missing-value boot test passed:
init seeded OFF, then preserved0 at boot completed; Secure main/blocked_adb0,
adb_enabled1, Enforcing and original APK hashes preserved. Complete fresh-setup
flow and manual protection ON/OFF were not tested; original enforcement retained.
