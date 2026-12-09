Var UninstallFailed

; Shared by the real installer and a Windows integration probe. Never recurse
; into unknown files or reparse points, and accept older forward-slash lists.
Function un.SafeRelative
  ${UnStrRep} $RelativePath $RelativePath "/" "\"
  ${UnStrStr} $0 $RelativePath ".."
  StrCmp $0 "" 0 invalid
  ${UnStrStr} $0 $RelativePath ":"
  StrCmp $0 "" 0 invalid
  StrCpy $0 $RelativePath 1
  StrCmp $0 "\" invalid
  StrCmp $RelativePath "" invalid
  StrCpy $1 "$PayloadFolder\$RelativePath"
  StrCpy $2 64
  check_parent:
    StrLen $0 $1
    IntCmp $0 3 valid valid
    System::Call 'kernel32::GetFileAttributesW(w r1) i.r0'
    IntOp $0 $0 & 0x400
    IntCmp $0 0 0 invalid invalid
    ${un.GetParent} "$1" $1
    IntOp $2 $2 - 1
    IntCmp $2 0 invalid invalid check_parent
  valid:
  Push 1
  Return
  invalid:
  Push 0
FunctionEnd

Function un.RemoveVersion
  StrCpy $RelativePath "install-files.txt"
  Call un.SafeRelative
  Pop $0
  StrCmp $0 1 0 done_all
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
      ClearErrors
      Delete "$PayloadFolder\$RelativePath"
      ${If} ${Errors}
        StrCpy $UninstallFailed 1
      ${EndIf}
    ${EndIf}
    Goto loop_files
  close_files:
  FileClose $FileHandle
  done_files:
  StrCpy $RelativePath "install-dirs.txt"
  Call un.SafeRelative
  Pop $0
  StrCmp $0 1 0 done_all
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
  StrCmp $UninstallFailed 1 done_all
  Delete "$PayloadFolder\install-files.txt"
  Delete "$PayloadFolder\install-dirs.txt"
  RMDir "$PayloadFolder"
  done_all:
FunctionEnd
