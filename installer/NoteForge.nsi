Unicode true
SetCompressor /SOLID zlib
RequestExecutionLevel user
ManifestDPIAware true
ManifestLongPathAware true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "TextFunc.nsh"
!include "StrFunc.nsh"
!include "x64.nsh"
!include "WinVer.nsh"
${UnStrStr}
!ifndef APP_VERSION
  !error "APP_VERSION required"
!endif
!ifndef PACKAGE_DIR
  !error "PACKAGE_DIR required"
!endif
!ifndef OUTPUT_FILE
  !error "OUTPUT_FILE required"
!endif
Name "NoteForge ${APP_VERSION} — Bred Studio"
OutFile "${OUTPUT_FILE}"
InstallDir "$LOCALAPPDATA\Programs\BredStudio\NoteForge"
InstallDirRegKey HKCU "Software\BredStudio\NoteForge" "InstallRoot"
BrandingText "Bred Studio"
Icon "..\assets\NoteForge.ico"
UninstallIcon "..\assets\NoteForge.ico"
InstallColors EDF0FA 20232D
ShowInstDetails show
ShowUninstDetails show
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchNoteForge
!define MUI_FINISHPAGE_RUN_TEXT "Запустить NoteForge"
!define MUI_WELCOMEPAGE_TEXT "Установщик подготовит приложение, модели и средство создания нот автоматически.$\r$\n$\r$\nДля первой установки требуется Интернет. После подготовки обработка работает локально. Пользовательские проекты сохраняются при обновлении и удалении."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH
!insertmacro MUI_LANGUAGE "Russian"

Var PayloadFolder
Var RelativePath
Var FileHandle
Var FolderHandle
Var FolderName

!macro CheckRunning PREFIX
Function ${PREFIX}CheckRunning
  retry:
  System::Call 'kernel32::OpenMutexW(i 0x100000, i 0, w "Local\BredStudio.NoteForge") p.r0'
  ${If} $0 P<> 0
    System::Call 'kernel32::CloseHandle(p r0)'
    IfSilent blocked
    MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Закройте NoteForge, сохранив работу, и нажмите «Повторить»." IDRETRY retry
    blocked:
    SetErrorLevel 1
    Abort
  ${EndIf}
FunctionEnd
!macroend
!insertmacro CheckRunning ""
!insertmacro CheckRunning "un."

Function .onInit
  SetShellVarContext current
  SetRegView 64
  ${IfNot} ${RunningX64}
  ${OrIfNot} ${AtLeastWin10}
    MessageBox MB_OK|MB_ICONSTOP "Требуется 64-разрядная Windows 10 или Windows 11." /SD IDOK
    SetErrorLevel 1
    Abort
  ${EndIf}
  Call CheckRunning
FunctionEnd

Function un.onInit
  SetShellVarContext current
  SetRegView 64
  Call un.CheckRunning
FunctionEnd

Section "NoteForge и необходимые компоненты" Main
  SectionIn RO
  ${GetRoot} "$INSTDIR" $0
  ${DriveSpace} "$0\" "/D=F /S=M" $1
  ${If} ${Errors}
  ${OrIf} $1 < 1200
    MessageBox MB_OK|MB_ICONSTOP "Для установки требуется не менее 1,2 ГБ свободного места." /SD IDOK
    SetErrorLevel 1
    Abort
  ${EndIf}
  InitPluginsDir
  SetOutPath "$PLUGINSDIR\payload"
  File /r "${PACKAGE_DIR}\*"
  DetailPrint "Подготовка компонентов и проверка локальной обработки…"
  StrCpy $0 -1
  ClearErrors
  IfSilent prepare_silent
  ExecWait '"$PLUGINSDIR\payload\NoteForge.exe" prepare-runtime' $0
  Goto prepare_done
  prepare_silent:
  ExecWait '"$PLUGINSDIR\payload\NoteForge.exe" prepare-runtime --silent' $0
  prepare_done:
  ${If} ${Errors}
  ${OrIf} $0 != 0
    DetailPrint "Подготовка не завершена. Прежняя установка сохранена."
    SetErrorLevel $0
    Abort
  ${EndIf}
  CreateDirectory "$INSTDIR\versions"
  GetTempFileName $PayloadFolder "$INSTDIR\versions"
  Delete "$PayloadFolder"
  CreateDirectory "$PayloadFolder"
  ClearErrors
  CopyFiles /SILENT "$PLUGINSDIR\payload\*" "$PayloadFolder"
  ${If} ${Errors}
    DetailPrint "Не удалось скопировать приложение. Прежняя установка сохранена."
    SetErrorLevel 1
    Abort
  ${EndIf}
  ; Verify execution at the final location before changing shortcuts/registration.
  StrCpy $0 -1
  ClearErrors
  ExecWait '"$PayloadFolder\NoteForge.exe" prepare-runtime --silent' $0
  ${If} ${Errors}
  ${OrIf} $0 != 0
    DetailPrint "Проверка установленного приложения не пройдена. Прежняя установка сохранена."
    SetErrorLevel 1
    Abort
  ${EndIf}
  ClearErrors
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ${If} ${Errors}
    DetailPrint "Не удалось записать средство удаления. Установка не завершена."
    SetErrorLevel 1
    Abort
  ${EndIf}
  CreateDirectory "$SMPROGRAMS\Bred Studio"
  CreateShortcut "$SMPROGRAMS\Bred Studio\NoteForge.lnk" "$PayloadFolder\NoteForge.exe"
  CreateShortcut "$SMPROGRAMS\Bred Studio\Удалить NoteForge.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\BredStudio\NoteForge" "InstallRoot" "$INSTDIR"
  WriteRegStr HKCU "Software\BredStudio\NoteForge" "Application" "$PayloadFolder\NoteForge.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "DisplayName" "NoteForge"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "Publisher" "Bred Studio"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "DisplayIcon" "$PayloadFolder\NoteForge.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "QuietUninstallString" '$\"$INSTDIR\Uninstall.exe$\" /S'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge" "NoRepair" 1
SectionEnd

Section /o "Ярлык на рабочем столе" Desktop
  CreateShortcut "$DESKTOP\NoteForge.lnk" "$PayloadFolder\NoteForge.exe"
SectionEnd

Function LaunchNoteForge
  Exec '"$PayloadFolder\NoteForge.exe"'
FunctionEnd

; Paths are data from our per-version file lists. Refuse absolute paths,
; traversal, drive/stream names, and never recursively delete a directory.
Function un.SafeRelative
  ${UnStrStr} $0 $RelativePath ".."
  StrCmp $0 "" 0 invalid
  ${UnStrStr} $0 $RelativePath ":"
  StrCmp $0 "" 0 invalid
  StrCpy $0 $RelativePath 1
  StrCmp $0 "\" invalid
  StrCmp $0 "/" invalid
  StrCmp $RelativePath "" invalid
  Push 1
  Return
  invalid:
  Push 0
FunctionEnd

Function un.RemoveVersion
  ClearErrors
  FileOpen $FileHandle "$PayloadFolder\install-files.txt" r
  IfErrors done_files
  loop_files:
    ClearErrors
    FileReadUTF16LE $FileHandle $RelativePath
    IfErrors close_files
    ${TrimNewLines} $RelativePath $RelativePath
    Call un.SafeRelative
    Pop $0
    ${If} $0 == 1
      Delete "$PayloadFolder\$RelativePath"
    ${EndIf}
    Goto loop_files
  close_files:
  FileClose $FileHandle
  done_files:
  ClearErrors
  FileOpen $FileHandle "$PayloadFolder\install-dirs.txt" r
  IfErrors done_dirs
  loop_dirs:
    ClearErrors
    FileReadUTF16LE $FileHandle $RelativePath
    IfErrors close_dirs
    ${TrimNewLines} $RelativePath $RelativePath
    Call un.SafeRelative
    Pop $0
    ${If} $0 == 1
      RMDir "$PayloadFolder\$RelativePath"
    ${EndIf}
    Goto loop_dirs
  close_dirs:
  FileClose $FileHandle
  done_dirs:
  Delete "$PayloadFolder\install-files.txt"
  Delete "$PayloadFolder\install-dirs.txt"
  RMDir "$PayloadFolder"
FunctionEnd

Section "Uninstall"
  FindFirst $FolderHandle $FolderName "$INSTDIR\versions\*"
  version_loop:
    StrCmp $FolderName "" version_done
    StrCmp $FolderName "." version_next
    StrCmp $FolderName ".." version_next
    StrCpy $PayloadFolder "$INSTDIR\versions\$FolderName"
    ; Do not traverse redirected directories.
    System::Call 'kernel32::GetFileAttributesW(w "$PayloadFolder") i.r0'
    IntOp $0 $0 & 0x400
    ${If} $0 == 0
      IfFileExists "$PayloadFolder\install-files.txt" 0 version_next
      Call un.RemoveVersion
    ${EndIf}
    version_next:
    FindNext $FolderHandle $FolderName
    Goto version_loop
  version_done:
  FindClose $FolderHandle
  RMDir "$INSTDIR\versions"
  Delete "$SMPROGRAMS\Bred Studio\NoteForge.lnk"
  Delete "$SMPROGRAMS\Bred Studio\Удалить NoteForge.lnk"
  RMDir "$SMPROGRAMS\Bred Studio"
  Delete "$DESKTOP\NoteForge.lnk"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NoteForge"
  DeleteRegKey HKCU "Software\BredStudio\NoteForge"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DetailPrint "Пользовательские проекты и данные сохранены."
SectionEnd
