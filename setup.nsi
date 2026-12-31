; SPDX-License-Identifier: AGPL-3.0-or-later
Unicode true
RequestExecutionLevel user
SetCompressor lzma
SetCompressorDictSize 8
SetCompress auto
CRCCheck force
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "FileFunc.nsh"
!include "nsDialogs.nsh"
Var Machine
Var Elevated
Var AllRadio
Var UserRadio
Var ScopePage
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\PDFMatrix"
Name "PDF Matrix 3.14"
Caption "Instalacja PDF Matrix 3.14"
UninstallCaption "Odinstalowywanie PDF Matrix 3.14"
BrandingText "Win98 Reborn   •   Artur Bogacz"
OutFile "../PDF_Matrix_3.14_Setup_x64_R4.exe"
InstallDir "$LOCALAPPDATA\Programs\PDFMatrix"
VIProductVersion "3.14.0.8"
VIAddVersionKey /LANG=1045 "ProductName" "PDF Matrix 3.14"
VIAddVersionKey /LANG=1045 "FileDescription" "Instalator PDF Matrix 3.14 (x64)"
VIAddVersionKey /LANG=1045 "FileVersion" "3.14.0.8"
VIAddVersionKey /LANG=1045 "ProductVersion" "3.14"
VIAddVersionKey /LANG=1045 "CompanyName" "Artur Bogacz"
VIAddVersionKey /LANG=1045 "LegalCopyright" "© 2026 Artur Bogacz"
!define MUI_ICON "setup.ico"
!define MUI_UNICON "setup.ico"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "banner.bmp"
!define MUI_HEADERIMAGE_UNBITMAP "banner.bmp"
!define MUI_WELCOMEFINISHPAGE_BITMAP "monitor.bmp"
!define MUI_BGCOLOR "FFFFFF"
!define MUI_TEXTCOLOR "073E27"
!define MUI_ABORTWARNING
Page custom ChooseScope LeaveScope
!define MUI_DIRECTORYPAGE_TEXT_TOP "Wybierz nowy lub pusty folder. Aby zmienić lokalizację, kliknij „Przeglądaj…”.$\r$\n$\r$\nInstalacja obejmuje polski i angielski OCR, kod źródłowy i licencje."
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE CheckDirectory
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "PDF Matrix 3.14 jest gotowy"
!define MUI_FINISHPAGE_TEXT "Skrót znajdziesz w menu Start. Aby ustawić domyślny czytnik PDF, w programie wybierz Plik → Aplikacje domyślne Windows.$\r$\n$\r$\nKliknij „Zakończ”, aby zamknąć instalator."
!define MUI_FINISHPAGE_RUN "$INSTDIR\PDFMatrix.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Uruchom PDF Matrix 3.14"
!define MUI_FINISHPAGE_SHOWREADME
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Utwórz skrót na pulpicie"
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION MakeDesktopShortcut
!define MUI_PAGE_CUSTOMFUNCTION_SHOW FinishOptions
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Polish"
XPStyle off

!macro CheckLocks folder scope failed cancelled
  InitPluginsDir
  ClearErrors
  File /oname=$PLUGINSDIR\check.exe "check.exe"
  IfErrors ${failed}
  ExecWait '"$PLUGINSDIR\check.exe" "${folder}" ${scope}' $R6
  IfErrors ${failed}
  StrCmp $R6 1 ${cancelled}
  StrCmp $R6 0 +2
  Goto ${failed}
!macroend

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK|MB_ICONSTOP "PDF Matrix wymaga 64-bitowego systemu Windows." /SD IDOK
    Abort
  ${EndIf}
  SetRegView 64
  StrCpy $Machine 0
  SetShellVarContext current
  System::Call 'shell32::IsUserAnAdmin()i.r0'
  StrCpy $Elevated $0
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/AllUsers" $1
  ${IfNot} ${Errors}
    ${If} $Elevated == 0
      MessageBox MB_OK|MB_ICONSTOP "Instalacja dla wszystkich użytkowników wymaga zgody administratora." /SD IDOK
      Abort
    ${EndIf}
    StrCpy $Machine 1
    SetShellVarContext all
    StrCpy $INSTDIR "$PROGRAMFILES64\PDFMatrix"
  ${EndIf}
  System::Call 'kernel32::CreateMutexW(p0,i0,w "Local\PDFMatrix314Setup$Machine")p.r0 ?e'
  Pop $1
  ${If} $1 == 183
    MessageBox MB_OK|MB_ICONSTOP "Instalator jest już uruchomiony." /SD IDOK
    Abort
  ${EndIf}
  StrCpy $R8 "machine"
  ReadRegStr $R9 HKLM "${ARP}" "InstallLocation"
  ReadRegStr $R7 HKLM "${ARP}" "UninstallString"
  ${If} $R9 != ""
  ${AndIf} ${FileExists} "$R9\PDFMatrix.exe"
    Goto existing
  ${EndIf}
  StrCpy $R8 "user"
  ReadRegStr $R9 HKCU "${ARP}" "InstallLocation"
  ReadRegStr $R7 HKCU "${ARP}" "UninstallString"
  ${If} $R9 != ""
  ${AndIf} ${FileExists} "$R9\PDFMatrix.exe"
    Goto existing
  ${EndIf}
  Return
existing:
  IfSilent cancel_old
  StrCmp $R7 '"$R9\Uninstall.exe"' 0 old_manual
  IfFileExists "$R9\Uninstall.exe" 0 old_manual
  IfFileExists "$R9\app\reader.py" 0 old_manual
  IfFileExists "$R9\runtime\python313.dll" 0 old_manual
  ; Do not launch an existing user installation with elevated privileges.
  StrCmp $Elevated 0 +2
  Goto old_manual
  !insertmacro CheckLocks "$R9" "$R8" old_check_error cancel_old
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Znaleziono PDF Matrix 3.14 w folderze:$\r$\n$R9$\r$\n$\r$\nNie wykryto blokady podczas sprawdzania. Czy uruchomić deinstalator tej wersji?$\r$\n$\r$\nPo zakończeniu odinstalowywania uruchom instalator R4 jeszcze raz." /SD IDNO IDNO cancel_old
  ClearErrors
  ExecShell "open" "$R9\Uninstall.exe"
  IfErrors old_manual
  Quit
old_check_error:
  MessageBox MB_OK|MB_ICONEXCLAMATION "Nie udało się uruchomić diagnostyki. Instalacja pozostała bez zmian." /SD IDOK
  Goto cancel_old
old_manual:
  MessageBox MB_OK|MB_ICONINFORMATION "Znaleziono PDF Matrix w folderze $R9.$\r$\nUruchom instalator R4 bez opcji „Uruchom jako administrator” lub odinstaluj poprzednie wydanie w Ustawieniach Windows." /SD IDOK
cancel_old:
  SetErrorLevel 1
  Abort
FunctionEnd

Function ChooseScope
  ${If} $Machine == 1
    Abort
  ${EndIf}
  !insertmacro MUI_HEADER_TEXT "Wybierz rodzaj instalacji" "Kto będzie korzystać z programu PDF Matrix 3.14?"
  nsDialogs::Create 1018
  Pop $ScopePage
  ${If} $ScopePage == error
    Abort
  ${EndIf}
  ${NSD_CreateFirstRadioButton} 4u 10u 288u 14u "Dla &wszystkich użytkowników"
  Pop $AllRadio
  ${NSD_CreateLabel} 16u 27u 275u 30u "Program Files • Wymaga zgody administratora.$\r$\nSkróty i program będą dostępne na wszystkich kontach."
  Pop $0
  ${NSD_CreateAdditionalRadioButton} 4u 65u 288u 14u "&Tylko dla mnie"
  Pop $UserRadio
  ${NSD_CreateLabel} 16u 82u 275u 30u "AppData • Instalacja bez uprawnień administratora.$\r$\nSkróty i program będą dostępne tylko na Twoim koncie."
  Pop $0
  ${NSD_CreateLabel} 4u 119u 288u 20u "W następnym kroku możesz zmienić folder docelowy."
  Pop $0
  ${NSD_Check} $AllRadio
  nsDialogs::Show
FunctionEnd

Function LeaveScope
  ${NSD_GetState} $AllRadio $0
  ${If} $0 == ${BST_CHECKED}
    ${If} $Elevated == 0
      ClearErrors
      ExecShell "runas" "$EXEPATH" "/AllUsers" SW_SHOWNORMAL
      ${If} ${Errors}
        MessageBox MB_OK|MB_ICONINFORMATION "Nie uzyskano zgody administratora. Spróbuj ponownie lub wybierz „Tylko dla mnie”."
        ${NSD_Check} $UserRadio
        ${NSD_Uncheck} $AllRadio
        Abort
      ${EndIf}
      Quit
    ${EndIf}
    StrCpy $Machine 1
    SetShellVarContext all
    StrCpy $INSTDIR "$PROGRAMFILES64\PDFMatrix"
  ${Else}
    SetShellVarContext current
  ${EndIf}
FunctionEnd

Function FinishOptions
  ; Do not launch the reader with the installer's administrative permissions.
  ${If} $Elevated != 0
    SendMessage $mui.FinishPage.Run ${BM_SETCHECK} ${BST_UNCHECKED} 0
    ShowWindow $mui.FinishPage.Run ${SW_HIDE}
  ${EndIf}
FunctionEnd

Function ValidateFolder
  StrLen $0 $INSTDIR
  ${If} $0 > 155
  ${OrIf} $0 < 4
    MessageBox MB_OK|MB_ICONEXCLAMATION "Wybierz osobny folder o ścieżce do 155 znaków." /SD IDOK
    Return
  ${EndIf}
  ClearErrors
  CreateDirectory "$INSTDIR"
  IfErrors denied
  System::Call 'shlwapi::PathIsDirectoryEmptyW(w "$INSTDIR")i.r0'
  ${If} $0 == 0
    MessageBox MB_OK|MB_ICONEXCLAMATION "Ten folder zawiera już pliki. Wybierz pusty folder lub dopisz na końcu ścieżki \PDFMatrix." /SD IDOK
    Return
  ${EndIf}
  ClearErrors
  GetTempFileName $0 "$INSTDIR"
  IfErrors denied
  Delete "$0"
  IfErrors denied
  StrCpy $9 "OK"
  Return
denied:
  ${If} $Machine == 0
    MessageBox MB_OK|MB_ICONEXCLAMATION "Nie można zapisać plików w tym folderze. Aby użyć Program Files, kliknij Wstecz i wybierz „Dla wszystkich użytkowników”." /SD IDOK
  ${Else}
    MessageBox MB_OK|MB_ICONEXCLAMATION "Sprawdź dostęp do wybranego folderu, wolne miejsce lub wybierz inną lokalizację." /SD IDOK
  ${EndIf}
FunctionEnd

Function CheckDirectory
  StrCpy $9 ""
  Call ValidateFolder
  ${If} $9 != "OK"
    Abort
  ${EndIf}
FunctionEnd

Function MakeDesktopShortcut
  IfFileExists "$DESKTOP\PDF Matrix 3.14.lnk" done
  ClearErrors
  CreateShortcut "$DESKTOP\PDF Matrix 3.14.lnk" "$INSTDIR\PDFMatrix.exe"
  IfErrors done
  WriteRegDWORD SHCTX "${ARP}" "DesktopLink" 1
done:
FunctionEnd

!macro Unregister
  ReadRegDWORD $1 SHCTX "${ARP}" "DesktopLink"
  ${If} $1 == 1
    Delete "$DESKTOP\PDF Matrix 3.14.lnk"
  ${EndIf}
  ReadRegDWORD $1 SHCTX "${ARP}" "StartLink"
  ${If} $1 == 1
    Delete "$SMPROGRAMS\PDF Matrix 3.14.lnk"
  ${EndIf}
  DeleteRegValue SHCTX "Software\RegisteredApplications" "PDFMatrix"
  DeleteRegValue SHCTX "Software\Classes\.pdf\OpenWithProgids" "PDFMatrix.Document"
  DeleteRegKey SHCTX "Software\Classes\PDFMatrix.Document"
  DeleteRegKey SHCTX "Software\Classes\Applications\PDFMatrix.exe"
  DeleteRegKey SHCTX "Software\PDFMatrix\Capabilities"
  DeleteRegKey /ifempty SHCTX "Software\PDFMatrix"
  DeleteRegKey SHCTX "${ARP}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000,i 0,p 0,p 0)'
!macroend

Section "PDF Matrix 3.14"
  StrCpy $9 ""
  Call ValidateFolder
  ${If} $9 != "OK"
    SetErrorLevel 1
    Abort
  ${EndIf}
  ClearErrors
  SetOutPath "$INSTDIR"
  IfErrors failed
  SetOverwrite on
  File /r /x "*.tar.xz" "stage\*.*"
  IfErrors failed
  SetOutPath "$INSTDIR\Source"
  SetCompress off
  File "stage\Source\*.tar.xz"
  SetCompress auto
  IfErrors failed
  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  IfErrors failed
  IfFileExists "$INSTDIR\PDFMatrix.exe" 0 failed
  IfFileExists "$INSTDIR\runtime\python313.dll" 0 failed
  IfFileExists "$INSTDIR\app\reader.py" 0 failed
  IfFileExists "$INSTDIR\app\assets\tessdata\pol.traineddata" 0 failed
  IfFileExists "$INSTDIR\app\assets\tessdata\eng.traineddata" 0 failed
  StrCmp $Elevated 0 +2
  Goto passed
  DetailPrint "Sprawdzanie interfejsu, czcionek i odczytu PDF…"
  ClearErrors
  ExecWait '"$INSTDIR\PDFMatrix.exe" --self-test' $0
  IfErrors failed
  StrCmp $0 0 passed failed
passed:
  ClearErrors
  !include "register.nsh"
  IfErrors registration_failed
  IfFileExists "$SMPROGRAMS\PDF Matrix 3.14.lnk" registered
  CreateShortcut "$SMPROGRAMS\PDF Matrix 3.14.lnk" "$INSTDIR\PDFMatrix.exe"
  IfErrors registration_failed
  WriteRegDWORD SHCTX "${ARP}" "StartLink" 1
registered:
  System::Call 'shell32::SHChangeNotify(i 0x08000000,i 0,p 0,p 0)'
  Goto done
registration_failed:
  !insertmacro Unregister
failed:
  SetOutPath "$TEMP"
  !include "remove.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  MessageBox MB_OK|MB_ICONSTOP "Instalacja nie powiodła się. Sprawdź dostęp do wybranego folderu oraz wcześniejsze komunikaty." /SD IDOK
  SetErrorLevel 1
  Abort
done:
SectionEnd

Function un.onInit
  SetRegView 64
  ReadRegStr $0 HKLM "${ARP}" "InstallLocation"
  ${If} $0 == $INSTDIR
    System::Call 'shell32::IsUserAnAdmin()i.r1'
    ${If} $1 == 0
      ${GetParameters} $2
      ClearErrors
      ${GetOptions} $2 "/AllUsers" $3
      ${IfNot} ${Errors}
        Abort
      ${EndIf}
      ClearErrors
      ExecShell "runas" "$INSTDIR\Uninstall.exe" "/AllUsers" SW_SHOWNORMAL
      ${If} ${Errors}
        MessageBox MB_OK|MB_ICONINFORMATION "Zmiany anulowano. Odinstalowanie wymaga zgody administratora." /SD IDOK
      ${EndIf}
      Quit
    ${EndIf}
    SetShellVarContext all
    Return
  ${EndIf}
  SetShellVarContext current
  ReadRegStr $0 HKCU "${ARP}" "InstallLocation"
  ${If} $0 != $INSTDIR
    MessageBox MB_OK|MB_ICONSTOP "Ścieżka instalacji jest inna. Uruchom deinstalator z Ustawień Windows na koncie użytym podczas instalacji." /SD IDOK
    Abort
  ${EndIf}
FunctionEnd

Section "Uninstall"
  SetOutPath "$TEMP"
  IfSilent try_delete
  DetailPrint "Sprawdzanie plików PDF Matrix i procesów OCR…"
  !insertmacro CheckLocks "$INSTDIR" user check_failed cancelled
try_delete:
  StrCpy $2 4
again:
  StrCpy $3 "$INSTDIR\PDFMatrix.exe"
  System::Call 'kernel32::DeleteFileW(w r3)i.r0 ?e'
  Pop $1
  StrCmp $0 0 +2
  Goto clean
  StrCmp $1 2 clean
  StrCmp $1 3 clean
  IntOp $2 $2 - 1
  IntCmp $2 0 give_reason
  Sleep 350
  Goto again
give_reason:
  StrCpy $4 "Windows nie pozwolił usunąć pliku."
  ${If} $1 == 5
    StrCpy $4 "Odmowa dostępu. Sprawdź uprawnienia, atrybut „Tylko do odczytu” i to, czy plik jest używany."
  ${ElseIf} $1 == 32
  ${OrIf} $1 == 33
    StrCpy $4 "Inny proces blokuje plik. Zapisz pracę i zamknij powiązaną aplikację."
  ${EndIf}
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "$4$\r$\n$3$\r$\nKod Windows: $1" /SD IDCANCEL IDRETRY try_delete
  Goto cancelled
check_failed:
  MessageBox MB_OK|MB_ICONSTOP "Nie udało się uruchomić diagnostyki. Nie usunięto żadnego pliku." /SD IDOK
cancelled:
  SetErrorLevel 1
  Abort
clean:
  ClearErrors
  !include "remove.nsh"
  IfFileExists "$INSTDIR\runtime\python313.dll" incomplete
  IfFileExists "$INSTDIR\runtime\pythonw.exe" incomplete
  IfFileExists "$INSTDIR\app\reader.py" incomplete
  !insertmacro Unregister
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Goto finished
incomplete:
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Nie udało się usunąć wszystkich głównych plików programu. Zamknij aplikacje korzystające z tego folderu i ponów próbę. Wpis deinstalatora pozostanie w systemie." /SD IDCANCEL IDRETRY clean
  Goto cancelled
finished:
SectionEnd
