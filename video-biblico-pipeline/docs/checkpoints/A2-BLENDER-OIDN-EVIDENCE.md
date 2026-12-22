# A2 CPU OIDN evidence
Run 51142124829, main b4799242a08d6ec844ff0bfbb1a77a473d3d33d6, Blender 4.5.17 LTS build 2f5ec98689b8, CPU 2 threads, 1280x720. Vendor checksum passed; archive digest b7d09d1aa7c346fed1e56390e815dbf1589d47324734fbad9e2007fe75ca0b8d. Artifact 17581469152 ZIP SHA256 695ba528d0098012e3acbd0abcf072922c62460928fd225837731a83466c106e verified, all six PNG hashes and dimensions verified.
| Samples | OIDN | Render s | Wall s | RSS KiB |
|---:|---|---:|---:|---:|
|8|off|8.12|8.53|358816|
|8|on|14.37|14.80|1085012|
|16|off|15.87|16.29|358948|
|16|on|21.84|22.26|1087668|
|32|off|31.76|32.19|358820|
|32|on|37.75|38.18|1087064|
All exit zero. Preliminary assistant contact sheet inspection: OIDN substantially reduces visible grain even at 8 samples; geometry/shadows preserved at contact-sheet scale, black window persists. 8+OIDN provisional candidate for next scene experiment, 16+OIDN challenger. No human review, detail preservation or temporal consistency qualified. Compared to prior 4.0.2 64 sample still, 8+OIDN render time 64.8% lower; cross-version/run comparison not controlled. OIDN RSS ~3x same-version off. Next improve scene separately, then bounded camera motion sample; no full animation or production approval. Billing not audited; no new dispatch. ZIP and contact sheet delivered in chat.
