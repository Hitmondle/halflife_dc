# CD-R mastering and CDI boot isolation

This log records the local WinCE control images and the actual boot stage reached in Flycast. Disc images, BIOS files and mastering tools remain outside Git.

## Control source and tools

- Source: `maximqaxd/wince-dc`, commit `c929784ba13226cc36b024e016ada099a6b71232`, local clone `E:\hldc-gold-2001\work\wince-control-src`.
- Native Windows CMake/Ninja output: `E:\hldc-gold-2001\work\wince-control-build-win`.
- `xorriso` 1.5.2 Windows build (`xorriso -as mkisofs`), executable SHA-256 `3E10699612E9151E911D5B66AE0A2B197B7600813389183E28674F091B6EE218`; package SHA-256 `B556DF0E51E3A9177B3B895A4A7AA713938BB7FEE7BB6C2C44B32FB7D7482DEB` from `PeyTy/xorriso-exe-for-windows`.
- IMG4DC `cdi4dc` 0.3b, executable SHA-256 `D8FBC76D7B9765B709AB262F6654F9488F2C3A956D0A5FC953A30FAB70CBF41F`, from release `https://github.com/sizious/img4dc/releases/tag/v20120512`.
- These tools are local-only under `E:\hldc-gold-2001\work`.
- IP.BIN copied from the HL tool directory into the isolated control staging directory: 32,768 bytes; boot-file field at offset `0x60` names `0WINCEOS.BIN`; SHA-256 `586F3F8916CC7CB191B80D8031BBB364127CDE72E32B4EC4E86E328C7768ADAF`.

## GDI control

- `E:\hldc-gold-2001\work\wince-control-build-win\disc\disc.gdi`, SHA-256 `6B7D6D8B646A5C10DCC1DE8E20E20FAEF0E7AFE417F253650AD41E6A519C250A`.
- Track LBAs: 0, 756, 45000, 544926.
- In an earlier default-profile run, Flycast reached the DCWin desktop by 75 seconds (`work\boot-wince-control-gdi\t075.0.png`). This is compiled + emulator evidence only; no hardware run.
- Later runs with an isolated Flycast copy showed a WinCE clock/lock screen at 75 seconds. The discrepancy is unresolved; retain the screenshot as a separate observation, not as the canonical GDI result.

## CDI control build

The project recipe was run with `xorriso -as mkisofs -C 0,11702 -V WINCE -G IP.BIN -joliet -rock -l`, followed by IMG4DC `cdi4dc <iso> <cdi>`.

### Minimal tree

- ISO: 1,205 sectors, 2,467,840 bytes; SHA-256 `C8D44048B92D46356595B6913B51C171D484C7EC9203DD67475284AB089620F5`.
- CDI: 4,233,909 bytes; SHA-256 `996EEE0E483A4125D15A841C5430BCBC8551F95BD3229F293ACE90EFB36CBDF1`.
- Included only `0WINCEOS.BIN` plus IP.BIN. Retained as an early, incomplete-content experiment.

### Full GDI data tree

- Included `0WINCEOS.BIN`, `0WINCEOSHTML.BIN`, `dcwplay.exe`, and `put_your_files_here.txt`.
- ISO: 4,251 sectors, 8,706,048 bytes; SHA-256 `2ACE8DD8F409326EE591731A8D067658CEFE385AFB740786A3C736C655B7BA57`.
- CDI: 11,349,395 bytes; SHA-256 `1871A0490701943439E3B07746B5250740FF9BF91779B9A703EBF9F4C6D10118`.

## Current startup result - emulator

- Flycast: `v2.7-1-g44e4c7b50`; BIOS `D:\Flycast\bios\dc_boot.bin`, SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`.
- Exact current test profile: isolated copy `E:\hldc-gold-2001\work\flycast-reference-clean\flycast.exe`; `Sh4Clock=200`, `UseReios=no`, `Dynarec.Enabled=yes`, texture upscaling off, anisotropic filtering off, threaded rendering on, and Maple keyboard device off. No keyboard or mouse input was sent during the sampled sequence. Original `D:\Flycast\emu.cfg` and the active testmod instance were left unchanged.
- Captures under `E:\hldc-gold-2001\work\boot-control-full-startup-sequence`:
  - `t001.0.png` through `t008.0.png`: Dreamcast boot animation.
  - `t012.0.png`: Sega / “Powered by Microsoft Windows CE” splash.
  - `t015.0.png`: Dreamcast system menu has returned.
  - `t075.0.png`: still at the system menu.
- This confirms a Windows CE boot splash followed by a return to BIOS. It does not show the WinCE desktop from CDI. Hitmondle independently reported the same splash-to-BIOS behavior. No hardware run.
- Earlier screenshots labeled as the CDI clock/lock screen conflict with this deterministic sequence and are not used to claim a successful CDI boot. Their process/profile attribution remains unresolved.
- Hitmondle's separate report that the CE ROM runs perfectly is retained; the exact image format/session for that successful run is not yet known.
- C: has 0 GiB free. PowerShell helpers that compile `Add-Type` need `TEMP` and `TMP` set to `E:\hldc-gold-2001\work\powershell-temp`.

## Next actions

1. Compare this CDI's IP.BIN against the WinCE SDK `ip_drago.bin` that `wince-dc/toolchain/make-disc.ps1` expects. Check flags, boot filename and session offset; keep all SDK assets local.
2. Inspect cdi4dc's track/session layout and compare the created CDI with the known-good GDI mastering path. Do not infer the root cause from the splash alone.
3. Identify the exact CE image/format/session Hitmondle says works, then reproduce it in Flycast with the same BIOS/profile.
4. After the control path is understood, test the Half-Life CD candidate. Do not recompress assets or burn CD-Rs to work around this boot issue.