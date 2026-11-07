# Bond storage: next candidate design

V5 reboot persistence fails because the donor Bluetooth code requests a VaultKeeper key/IV from an unavailable donor service. Neither its cached bond list nor same-session RFCOMM success proves durable key storage.

The donor APK contains an Android Keystore AES/GCM implementation, but enables its key-protection policy under Common Criteria mode. Enabling the whole device's Common Criteria policy would affect unrelated functions. The alternative under investigation is a Bluetooth-local native ABI adapter backed by actual Android Keystore operations.

The adapter would wrap the stack's 32-byte key/IV with a non-exportable, hardware-backed Android Keystore AES/GCM key scoped to UID1002. Only the authenticated ciphertext and its public IV would be stored in Bluetooth's private data directory. Read/write must reject wrong UID, unsupported slots, malformed files, missing keys, software-only protection and authentication failure. A success return requires actual crypto and a durable atomic file write. No Samsung VaultKeeper service or capability would be registered.

This is an implementation proposal, **not an installed or verified backend**. The existing V5 native code and original APEX remain installed. The rejected October5 Trustonic VaultKeeper write trial must not be revived as a successful protected-store implementation.
