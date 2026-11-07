# Phonefarm consistency

Target star2lte, trust profile only. Payload hashes and known source/build
baselines are checked before writes. System/product/system_ext share one custom
Android16 build identity for real SM-G965F/star2lte. Vendor lineage remains
legacy stock-origin; retained secure-key OS/patch inputs are not patch claims.

Face/Bluetooth/cellular/eSE/UICC/donor AICore capabilities unsupported. Public
phone/telephony/providers/Bluetooth API classes retained. Product RRO disables
voice/SMS/mobile-data capabilities. Original SystemUI certificate retained;
null FaceManager is gated. Factory SAT consumer not constructed. Genuine KM3
and builtin Android compat replace an unsupported KM4 sharing advertisement;
there is no fake shared secret or crypto result. Eleven reviewed unused donor
APKs omitted in fresh builds. Current-user IMS/EasySetup removal uses keep-data.
Security decisions, keys, enrollment and EFS are not reset. Earlier validated
KG/Keystore code pair is persisted by the preceding build module.

Runtime acceptance is recorded separately. This module is not a tested
fresh-flash release ZIP. Temporary test/soak init services are not included.
