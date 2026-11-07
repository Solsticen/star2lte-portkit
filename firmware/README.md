# Firmware staging

Put the three original, unmodified Samsung firmware ZIPs in this directory:

1. `EUX-S731BXXU1AYIB-20250925082821.zip` — S25 FE core.
2. `EUX-S947BXXS4AZHA-20260814073341.zip` — S26+ feature and identity donor.
3. `PHN-G965FXXUHFVG4-20220822172600.zip` — S9+ target/vendor donor.

| File | Expected bytes | Published MD5 | Samfrew archive | Faster SamFW mirror |
|---|---:|---|---|---|
| `EUX-S731BXXU1AYIB-20250925082821.zip` | 19,838,755,719 | `676e68b2de2a9d729ab41b3e6e95cf29` | [S25 FE EUX](https://samfrew.com/download/Galaxy__S25__FE__/xhze/EUX/S731BXXU1AYIB/S731BOXM1AYIB) | [S25 FE EUX](https://samfw.com/firmware/SM-S731B/EUX/S731BXXU1AYIB) |
| `EUX-S947BXXS4AZHA-20260814073341.zip` | 23,686,065,926 | `f69185436672cc97116662e53d9d24e3` | [S26+ EUX](https://samfrew.com/download/Galaxy__S26%2B__/pfnj/EUX/S947BXXS4AZHA/S947BOXM4AZHA) | [S26+ EUX](https://samfw.com/firmware/SM-S947B/EUX/S947BXXS4AZHA) |
| `PHN-G965FXXUHFVG4-20220822172600.zip` | 5,060,798,418 | `0d38363c56d0bb0a0da6af6e5af8ecda` | [S9+ PHN](https://samfrew.com/download/Galaxy__S9%2B__/leso/PHN/G965FXXUHFVG4/G965FOXMHFVB4) | [S9+ PHN](https://samfw.com/firmware/SM-G965F/PHN/G965FXXUHFVG4) |

On SamFW, download the single **Full Files** package above the child-file table. Prefer **Google Drive server**, then **Download SamFw server**, then **Download on Browser**. Do not download only the separate AP/BL/CP/CSC child ZIPs. If SamFW saves the full archive under another filename, rename it to the exact filename in the first column; the sealing gate still requires the published byte count, MD5, internal Odin layout and a newly calculated SHA-256.

The locked S25 FE and S9+ byte counts include SamFW's 719-byte `_FirmwareInfo_Samfw.com.txt` member and its ZIP metadata. That member is ignored while seeding Odin payloads. The seal streams every member to verify ZIP CRC, checks the `md5sum` trailer embedded in every `.tar.md5`, and records a SHA-256 for each member as well as the complete outer archive.

The standard download pages may require a human-verification step. Complete that step in the browser; do not use a CAPTCHA bypass or a third-party repack.

The build never accepts a filename alone as proof. Run:

```bash
./scripts/00-preflight.sh --seal-firmware
```

That verifies the expected build names, every ZIP member CRC, every embedded Odin TAR MD5, outer MD5/SHA-256 and per-member SHA-256, then writes `manifests/firmware-sealed.json`. The sealed manifest must travel with the same files to the VPS.

Do not unpack or recompress these ZIPs manually. `04-seed-firmware.sh` creates the exact `out/odin/<MODEL>_<CSC>` layout expected by UN1CA and writes the pinned `.downloaded` marker, so the build never asks FUS for a newer release.
