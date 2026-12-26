; =============================================================================
; Tsevel Mongolian Explanatory Dictionary v2.0.0 (StarDict / GoldenDict-ng)
; Non-admin Windows NSIS Installer (compiles on Linux via `makensis` in GitLab CI)
; =============================================================================
Unicode true
SetCompressor /SOLID lzma

!define APP_NAME "Tsevel Mongolian Explanatory Dictionary (StarDict)"
!define APP_VERSION "2.0.0"
!define DICT_BASE "mongolian-tsevel-explanatory"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "../../dist/Mongolian-Tsevel-Explanatory-StarDict-v${APP_VERSION}-Setup.exe"
InstallDir "$LOCALAPPDATA\Dictionaries\Tsevel"
RequestExecutionLevel user

Page directory
Page instfiles

Section "Install Tsevel StarDict Dictionary"
    SetOutPath "$INSTDIR"
    File "../../dist/stardict/${DICT_BASE}.ifo"
    File "../../dist/stardict/${DICT_BASE}.idx"
    File "../../dist/stardict/${DICT_BASE}.dict"
    File "../../build/Mongolian-Tsevel-Explanatory/DefaultStyle.css"

    CreateDirectory "$SMPROGRAMS\Tsevel Dictionary"
    CreateShortcut "$SMPROGRAMS\Tsevel Dictionary\Open Dictionary Folder.lnk" "$INSTDIR"
    WriteUninstaller "$INSTDIR\Uninstall.exe"

    DetailPrint "Installed to $INSTDIR"
    DetailPrint "Open GoldenDict-ng -> Edit -> Dictionaries -> Sources -> Files -> Add: $INSTDIR"
SectionEnd

Section "Uninstall"
    Delete "$INSTDIR\${DICT_BASE}.ifo"
    Delete "$INSTDIR\${DICT_BASE}.idx"
    Delete "$INSTDIR\${DICT_BASE}.dict"
    Delete "$INSTDIR\DefaultStyle.css"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir "$INSTDIR"
    Delete "$SMPROGRAMS\Tsevel Dictionary\Open Dictionary Folder.lnk"
    RMDir "$SMPROGRAMS\Tsevel Dictionary"
SectionEnd
