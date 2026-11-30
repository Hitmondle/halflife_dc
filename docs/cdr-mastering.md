# CD-R mastering and CDI boot isolation

This log separates the generated control-disc formats and the observed boot stages. Image files remain in the local work directory and are not committed.

## Control source and tools

- Source: `maximqaxd/wince-dc`, commit `c929784ba13226cc36b024e016ada099a6b71232`, local clone `E:\hldc-gold-2001\work\wince-control-src`.
- Native Windows CMake/Ninja build output: `E:\hldc-gold-2001\work\wince-control-build-win`.
- `xorriso` 1.5.2 Windows build (`xorriso -as mkisofs`), executable SHA-256 `3E10699612E9151E911D5B66AE0A2B197B7600813389183E28674F091B6EE218`; downloaded package SHA-256 `B556DF0E51E3A9177B3B895A4A7AA713938BB7FEE7BB6C2C44B32FB7D7482DEB` from `PeyTy/xorriso-exe-for-windows`.
- IMG4DC `cdi4dc` 0.3b, executable SHA-256 `D8FBC76D7B9765B709AB262F6654F9488F2C3A956D0A5FC953A30FAB70CBF41F`, from release `https://github.com/sizious/img4dc/releases/tag/v20120512`.
- Both tools are local-only dependencies under `E:\hldc-gold-2001\work`; neither executable nor any disc image is in this repo.
- IP.BIN was copied from the local HL tool directory into the isolated control staging directory. It is 32,768 bytes, its boot-file field at offset `0x60` is `0WINCEOS.BIN`, SHA-256 `586F3F8916CC7CB191B80D8031BBB364127CDE72E32B4EC4E86E328C7768ADAF`.

## GDI control

- Image: `E:\hldc-gold-2001\work\wince-control-build-win\disc\disc.gdi`.
- SHA-256: `6B7D6D8B646A5C10DCC1DE8E20E20FAEF0E7AFE417F253650AD41E6A519C250A`.
- Track LBAs: 0, 756, 45000, 544926.
- Flycast screenshot at 75 seconds shows the DCWin desktop: `E:\hldc-gold-2001\work\boot-wince-control-gdi\t075.0.png`.
- Evidence: compiled + emulator. No hardware run.

## CDI controls

The project recipe was run with `xorriso -as mkisofs -C 0,11702 -V WINCE -G IP.BIN -joliet -rock -l`, followed by IMG4DC `cdi4dc <iso> <cdi>`.

### Minimal staged tree

- ISO: 1,205 sectors, 2,467,840 bytes; SHA-256 `C8D44048B92D46356595B6913B51C171D484C7EC9203DD67475284AB089620F5`.
- CDI: 4,233,909 bytes; SHA-256 `996EEE0E483A4125D15A841C5430BCBC8551F95BD3229F293ACE90EFB36CBDF1`.
- Staged only `0WINCEOS.BIN` plus IP.BIN.
- Captures at 20 and 75 seconds show the WinCE clock/lock screen: `E:\hldc-gold-2001\work\boot-wince-control-cdi\`.

### Full GDI data tree

- Included `0WINCEOS.BIN`, `0WINCEOSHTML.BIN`, `dcwplay.exe`, and `put_your_files_here.txt`.
- ISO: 4,251 sectors, 8,706,048 bytes; SHA-256 `2ACE8DD8F409326EE591731A8D067658CEFE385AFB740786A3C736C655B7BA57`.
- CDI: 11,349,395 bytes; SHA-256 `1871A0490701943439E3B07746B5250740FF9BF91779B9A703EBF9F4C6D10118`.
- Captures at 20 and 75 seconds again show the WinCE clock/lock screen: `E:\hldc-gold-2001\work\boot-wince-control-cdi-full\`.
- Separate cold boots sent Return and Space at 85 seconds. At 120 seconds the screen remained on the clock/lock screen. The helper logged a transient screen-capture handle error at 90 seconds; later 120-second captures completed. No wake or desktop pass is claimed.

## Emulator profile and interpretation

- Flycast `v2.7-1-g44e4c7b50`, `D:\Flycast\flycast.exe`.
- BIOS `D:\Flycast\bios\dc_boot.bin`, SHA-256 `88D6A666495AD14AB5988D8CB730533CFC94EC2CFD53A7EEDA14642AB0D4ABF9`.
- `Sh4Clock=200`, `UseReios=no`, `Dynarec.Enabled=yes`, `maple_sdl_keyboard=1`.
- The installed `D:\Flycast\emu.cfg` has `rend.TextureUpscale=1`, `rend.TextureUpscale2=1`, `rend.AnisotropicFiltering=1`, and `rend.ThreadedRendering=yes`. Both formats used this same config, but the run deviated from the strict no-enhancements reference profile. Repeat with a separate strict profile before treating the comparison as final.
- C: currently reports 0 GiB free. The first helper run failed compiling Add-Type; setting TEMP and TMP to E:\hldc-gold-2001\work\powershell-temp allowed subsequent capture helpers to compile.
- GDI reaches the DCWin desktop; CDI reaches a WinCE clock/lock screen. This narrows the difference to CDI presentation/boot or screen interaction, but does not yet identify the cause. The human reports that the CE ROM is running perfectly; the exact image and boot format for that observation are not established here.
- Do not burn CD-Rs until the control CDI reaches its expected desktop under a documented reference profile. Do not change asset compression to address this boot difference.

## Next actions

1. Determine the WinCE clock-screen interaction and verify whether keyboard or mouse events reach the shell.
2. Repeat the GDI/CDI comparison with a separate Flycast config that disables enhancements, without editing the config used by the active testmod process.
3. Once the control CDI reaches the expected desktop, cold-boot the Half-Life CD-R candidate and compare its IP.BIN, track layout, session offset, and ISO filesystem.
4. Keep all ISO/CDI/GDI binaries, BIOS files, and SDK tools outside Git.