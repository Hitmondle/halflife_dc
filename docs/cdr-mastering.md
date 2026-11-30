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
- **Format boundary:** the control GDI is created by `make-gdi.ps1` using the Half-Life DC high-density layout and its `utils/ip.bin`; the CDI is a separately authored ISO converted with `cdi4dc` and the SDK `ip_drago.bin` recipe. A GDI desktop pass establishes the control OS image and that GDI layout boot in Flycast, but does not validate the CDI/CD-R boot path. See [`make-gdi.ps1`](https://github.com/maximqaxd/wince-dc/blob/master/toolchain/make-gdi.ps1) and [`make-disc.ps1`](https://github.com/maximqaxd/wince-dc/blob/master/toolchain/make-disc.ps1).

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
- The capture shows the Sega license screen with Windows CE branding, followed by a return to BIOS. Dreamcast boot references describe this screen as part of IP.BIN execution; therefore the capture does **not** prove that IP.BIN found or started `0WINCEOS.BIN`, much less that Windows CE itself booted. This narrows the next check to boot-file discovery/launch and CDI session layout. Hitmondle independently reported the same screen sequence. No hardware run. See [Dreamcast boot process](https://dreamcast.wiki/Boot_process) and [IP.BIN](https://dreamcast.wiki/IP.BIN).
- Earlier screenshots labeled as the CDI clock/lock screen conflict with this deterministic sequence and are not used to claim a successful CDI boot. Their process/profile attribution remains unresolved.
- Hitmondle's separate report that the CE ROM runs perfectly is retained; the exact image format/session for that successful run is not yet known.
- C: has 0 GiB free. PowerShell helpers that compile `Add-Type` need `TEMP` and `TMP` set to `E:\hldc-gold-2001\work\powershell-temp`.

## SDK IP.BIN comparison (static)

The control project’s `toolchain/make-disc.ps1` defaults to its vendored SDK `ip_drago.bin`. It is 32,768 bytes, SHA-256 `95F18D105E3145B24A417FAD6F5BB036B811908F708C05B41B06B5713822F1CB`. The HL `utils/ip.bin` reused in the first CDI is also 32,768 bytes, SHA-256 `586F3F8916CC7CB191B80D8031BBB364127CDE72E32B4EC4E86E328C7768ADAF`. Both have the boot-file field `0WINCEOS.BIN` at offset `0x60`, but differ in 37 bytes. This establishes that the first CDI did not use the control project’s exact IP.BIN; it does not establish that this difference caused the reset.

The runner failure was resolved for this check by using the elevated local execution path. The existing SDK-IP ISO/CDI files and conversion logs were verified; the emulator run is recorded below.

## SDK IP.BIN CDI retest — emulator

- SDK IP.BIN: 32,768 bytes; SHA-256 95F18D105E3145B24A417FAD6F5BB036B811908F708C05B41B06B5713822F1CB.
- ISO: 8,706,048 bytes, 4,251 sectors; SHA-256 5DEEBD849A729A4EBB8E78E0262CBF7C7B6D6D862012EB629BE1F4CA5719C5E4.
- CDI: 11,349,407 bytes; SHA-256 1F4923E5DE6B992FC9929501358251C45BC73F2FDB4703B8A49CF77ED366EAAC. xorriso logged 4,251 sectors and cdi4dc completed successfully.
- ISO9660 PVD is at sector 16 relative to the intended session start 11702. The root directory extent is absolute LBA 11721 / relative sector 19. The 0WINCEOS.BIN entry is absolute LBA 11729 / relative sector 27, size 2,105,344 bytes. Its contents match the GDI control file exactly, SHA-256 9C3883C74D5C674F03E0AAB00AB0E9DCC078A5170FCBA056E124DD2591DD3BB8.
- Loading the 4,251-sector ISO as a standalone image fails to read the root extent because its addresses include the 11702-sector session offset. This is consistent with the mkisofs -C 0,11702 recipe; it does not prove that the CDI converter placed the track incorrectly.
- Flycast v2.7-1-g44e4c7b50, BIOS hash as above, isolated reference profile, Sh4Clock=200, UseReios=no, enhancements off, Maple keyboard disabled, no input. t012 shows the Sega / Windows CE-branded IP.BIN display; t015 and t075 show the BIOS menu. Captures: E:/hldc-gold-2001/work/boot-control-sdk-ip. No CDI desktop or hardware pass. The SDK IP.BIN swap did not change the startup outcome.

## Next actions

1. Completed: build and boot the Data/Data CDI; it also returns to BIOS after the CE-branded IP.BIN display.
2. Completed at static evidence level: reconstruct CDI track views and verify ISO9660 extents and recovered file hashes. The local parser is diagnostic, not independently validated.
3. Identify and reproduce the exact CE image/format/session Hitmondle reports as working.
4. Compare the control CDI with an independently known-good WinCE CDI or retail self-boot image.
5. Only after the control boot path is understood, test the Half-Life CD candidate. Do not recompress assets or burn CD-Rs to work around this boot issue.
Co-authored-by: Codex <codex@openai.com>


## CDI track reconstruction check - 2026-11-30T21:37:48Z - static

A local diagnostic parser read the CDI v3.5 descriptors and reconstructed 2048-byte sector views for the two control candidates. The parser is an investigation aid, not an independently validated mastering tool. In both reconstructed views, ISO9660 records and all four root file extents are readable; the 0WINCEOS.BIN bytes hash to `9C3883C74D5C674F03E0AAB00AB0E9DCC078A5170FCBA056E124DD2591DD3BB8`, matching the control GDI.

- SDK-IP Audio/Data CDI: data track starts at LBA 11702; PVD at 11718, root at 11721, and 0WINCEOS.BIN at 11729 (2,105,344 bytes). Reconstructed tree includes the expected four files.
- SDK-IP Data/Data CDI: first data track starts at LBA 0; PVD at 16, root at 19, and 0WINCEOS.BIN at 33 (same size/hash). Its second-session view begins at LBA 15659 and contains another PVD whose directory records point back to the first-session extents.
- The Data/Data CDI still returns to BIOS after the CE-branded IP.BIN display in the recorded Flycast run.

This confirms internally consistent ISO extents and recovered file bytes in the diagnostic views, but does not establish that Flycast's CDI reader or a physical CD drive presents the intended session to the BIOS. It also does not identify why the WinCE boot file is not launched. No hardware evidence.

## Next investigation

Compare the control project's official CDI recipe and the generated CDI session/track geometry against an independently known-good WinCE CDI or a bootable retail self-boot image. Reproduce the exact CE image and format Hitmondle observed working. Keep the Half-Life content unchanged until this control-path discrepancy is understood.


## IP.BIN field comparison - 2026-11-30T21:40:15Z - static

Compared the SDK `ip_drago.bin` with the HL `utils/ip.bin` using local byte reads and the bundled SDK IP Maker / GDWorkshop documentation. Both are 32,768 bytes; both name `0WINCEOS.BIN` in the first-read-file field at offset `0x60`. Both have the expected `SEGA SEGAKATANA` system identifier. The SDK IP Maker manual says the first-read file must use 8.3, begin with a digit, live in the GD root, and sort first alphabetically; the reconstructed CDI roots do list `0WINCEOS.BIN` first.

There are 37 differing bytes. They are in metadata / embedded display text regions: bytes at `0x30`, `0x38`, release-date bytes `0x50-0x53` (`19990830` SDK vs `20260303` HL), and bytes around `0x3704-0x371F`. The boot-file field itself is identical. This narrows the simple filename/placement hypothesis but does not prove the metadata differences are harmless or explain the BIOS reset. Both candidates were already booted with the SDK IP.BIN and returned to BIOS. Evidence: static; no new boot test.


## Same-profile GDI control retest - 2026-11-30T21:45:05Z - compiled artifact + emulator

Re-ran the existing control GDI in the same isolated Flycast copy/profile and BIOS used for both CDI tests (Flycast v2.7-1-g44e4c7b50, Sh4Clock=200, Reios disabled, enhancements off). The GDI reached the DCWin Loader. I sent Enter as requested by the on-screen prompt; about 20 seconds later it showed the DCWin desktop. No changes were made to the GDI or BIOS, and only the isolated Flycast process was stopped afterward.

- GDI SHA-256: `6B7D6D8B646A5C10DCC1DE8E20E20FAEF0E7AFE417F253650AD41E6A519C250A`.
- Loader capture: `E:\hldc-gold-2001\work\boot-control-gdi-same-profile-20261130\manual-screen.png`, SHA-256 `CA181720A1A9D2B9F246677CEBFD7E5FB9292054E586C4F1433CB6E02089B3B7`.
- Desktop capture after Enter: `E:\hldc-gold-2001\work\boot-control-gdi-same-profile-20261130\after-enter.png`, SHA-256 `8591974E767727FCC5460795609E01A03B2C2B8CE5BC5A79059E3C502B90A89A`.

This resolves the control GDI question in this isolated profile: the GDI starts WinCE/DCWin and reaches its desktop after the loader selection. Both CDI candidates still return to BIOS after the CE-branded IP.BIN display. The remaining differential is therefore in CDI/CD-R presentation or boot behavior, not a general failure of this Flycast profile or the control OS image. Hardware remains untested.


## Control GDI/CDI payload comparison - 2026-11-30T21:46:25Z - static

Compared every root file in both reconstructed CDI ISO views with the control GDI's `disc/data` tree. All four files match byte-for-byte in both variants: `0WINCEOS.BIN` (2,105,344 bytes), `0WINCEOSHTML.BIN` (6,189,056 bytes), `dcwplay.exe` (46,080 bytes), and `put_your_files_here.txt` (673 bytes). The file hashes are recorded in the local analysis output; `0WINCEOS.BIN` SHA-256 is `9C3883C74D5C674F03E0AAB00AB0E9DCC078A5170FCBA056E124DD2591DD3BB8`.

This removes a simple control-tree payload mismatch from the current differential. It does not show that the boot ROM or WinCE reads the same tree through CDI session semantics as through the GDI layout.


## CDI Data/Data source cross-check - 2026-11-30T21:49:41Z - static

Read IMG4DC's upstream `cdidata.c` and `main.c` implementation. Its `-d` recipe writes the full ISO as the first data track, then a short second-session boot track. That boot track copies IP.BIN and the opening ISO sectors, pads to 300 sectors, and adds two gap sectors; its declared start is `data_sector_count + 11400`. For this 4,259-sector ISO, that predicts LBA 15,659 and a 302-sector boot track, exactly matching the local CDI descriptor inspection. The second-session PVD's extents back into the first track are therefore expected for this recipe, not evidence of a duplicated full filesystem or a parser defect.

Sources: [IMG4DC cdidata.c](https://github.com/sizious/img4dc/blob/master/cdi4dc/src/cdidata.c), [IMG4DC main.c](https://github.com/sizious/img4dc/blob/master/cdi4dc/src/main.c). No source code was copied into the project. This validates the authored Data/Data geometry against the converter's implementation; it still does not explain why BIOS/WinCE resets after the IP.BIN splash.

Next: establish whether the same WinCE image is expected to boot from CD-R with this session layout, preferably by reproducing a known-good WinCE CDI or using an independent mastering implementation.


## IMG4DC version-label caveat - 2026-11-30T21:53:05Z - static

The local `cdi4dc.exe` (SHA-256 `D8FBC76D7B9765B709AB262F6654F9488F2C3A956D0A5FC953A30FAB70CBF41F`) prints version 0.3b. The cloned upstream tag `v20120512` labels the README, source-file comments, and changes list 0.3b, but `main.c` defines the console version as 0.4b and `version.rc` says 0.4.0. Treat the source read as a geometry cross-check, not proof the local executable was built from those exact source bytes. The local CDI descriptors independently match the source's stated Data/Data formula (4,259 + 11,400 = LBA 15,659; 302-sector boot track). No source build was run.


## Original WinCE SDK CD assembly boundary — static

The local control clone's vendored `vendor/wcesdk/tools/makecd.bat` only stages `0winceos.bin` at the root and copies the selected OS modules into `WinCE`. It does not create an ISO/CDI or define a CD-R session layout. The adjacent GD Workshop readme describes a GD-ROM workflow: set `ip_drago.bin` in both System Area File slots for the high-density area, use KABUTO BootRom 0.81 with GD Workshop 2.4.11a, then run through CodeScape/SET5. It does not document the `mkisofs -C 0,11702` plus `cdi4dc` path as a tested WinCE CD-R recipe.

This establishes a limit on the control claim: the successful GDI proves this OS image reaches DCWin through the tested GD-layout pipeline, while the failing CDI proves only that these locally authored CDI variants return to BIOS. The SDK's GD-R instructions do not establish that the image or loader supports this CDI/CD-R presentation. Next, reproduce the exact format/image from Hitmondle's successful report or obtain an independently known-good WinCE-aware CDI; keep Half-Life assets unchanged. Evidence: static; no new build, emulator run, or hardware test.
