// SPDX-License-Identifier: AGPL-3.0-or-later
// Read-only preflight for PDF Matrix. Never shuts down another process.
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <tlhelp32.h>
#include <restartmanager.h>
#include <shellapi.h>
#include <wchar.h>
#include <stdio.h>
#define TITLE L"PDF Matrix 3.14  •  Sprawdzanie instalacji"
static const WCHAR *suffix[] = {L"PDFMatrix.exe",L"runtime\\pythonw.exe",
    L"runtime\\python313.dll",L"runtime\\python.exe",L"runtime\\tk86t.dll"};
static WCHAR path[5][MAX_PATH],info[1800],image[32768];
static LPCWSTR files[5];
static DWORD pid;
static BOOL visible;
static BOOL CALLBACK window(HWND h,LPARAM unused){
    DWORD owner=0;
    GetWindowThreadProcessId(h,&owner);
    if(owner==pid && IsWindowVisible(h)){visible=TRUE;return FALSE;}
    return TRUE;
}
static BOOL own_process(void){
    HANDLE s=CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS,0);
    if(s==INVALID_HANDLE_VALUE)return FALSE;
    PROCESSENTRY32W e={0};e.dwSize=sizeof(e);
    BOOL found=FALSE;
    for(BOOL ok=Process32FirstW(s,&e);ok;ok=Process32NextW(s,&e)){
        if(_wcsicmp(e.szExeFile,L"PDFMatrix.exe") && _wcsicmp(e.szExeFile,L"pythonw.exe")
            && _wcsicmp(e.szExeFile,L"python.exe"))continue;
        HANDLE p=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION|SYNCHRONIZE,FALSE,e.th32ProcessID);
        if(!p)continue;
        DWORD n=32768;
        if(QueryFullProcessImageNameW(p,0,image,&n) && (!_wcsicmp(image,path[0]) ||
            !_wcsicmp(image,path[1]) || !_wcsicmp(image,path[3])) && WaitForSingleObject(p,200)==WAIT_TIMEOUT){
            pid=e.th32ProcessID;
            visible=FALSE;
            EnumWindows(window,0);
            swprintf(info,1800,L"%ls  (PID %lu)\n%ls\n\n%ls\n\nPo zamknięciu procesu kliknij „Ponów próbę”.",
                e.szExeFile,pid,image,visible ?
                L"Zapisz dokumenty i zamknij okno aplikacji." :
                L"Nie widać okna procesu na tym pulpicie. Poczekaj na zakończenie pracy. Jeśli proces pozostaje w tle, zapisz otwarte dokumenty i uruchom ponownie Windows.");
            found=TRUE;
        }
        CloseHandle(p);
        if(found)break;
    }
    CloseHandle(s);
    return found;
}
static BOOL resource_users(UINT count){
    DWORD session,why=0;
    WCHAR key[CCH_RM_SESSION_KEY+1]={0};
    if(!count || RmStartSession(&session,0,key)!=ERROR_SUCCESS)return FALSE;
    RM_PROCESS_INFO users[32]={0};
    UINT need=0,n=32;
    DWORD result=RmRegisterResources(session,count,files,0,NULL,0,NULL);
    if(!result)result=RmGetList(session,&need,&n,users,&why);
    RmEndSession(session);
    if(result==ERROR_MORE_DATA){
        swprintf(info,1800,L"Windows zgłasza %u procesów korzystających z plików. Zapisz pracę i uruchom ponownie komputer.",need);
        return TRUE;
    }
    if(result || !n)return FALSE;
    WCHAR list[1200]={0};
    for(UINT i=0;i<n && i<6;i++){
        WCHAR line[190];
        swprintf(line,190,L"• %.135ls  (PID %lu)\n",users[i].strAppName,users[i].Process.dwProcessId);
        wcscat(list,line);
    }
    swprintf(info,1800,L"Windows wskazał procesy korzystające z plików PDF Matrix.\n\n%ls\nZapisz pracę i zamknij powiązane aplikacje. Jeśli na liście jest proces systemowy, uruchom ponownie komputer.",list);
    return TRUE;
}
static int check(BOOL machine){
    UINT count=0;
    if(own_process())return 1;
    for(int i=0;i<5;i++)if(GetFileAttributesW(path[i])!=INVALID_FILE_ATTRIBUTES)files[count++]=path[i];
    if(resource_users(count))return 1;
    for(int i=0;i<5;i++){
        DWORD a=GetFileAttributesW(path[i]);
        if(a==INVALID_FILE_ATTRIBUTES){
            DWORD err=GetLastError();
            if(err==ERROR_FILE_NOT_FOUND || err==ERROR_PATH_NOT_FOUND)continue;
        }else if(a&FILE_ATTRIBUTE_READONLY){
            swprintf(info,1800,L"Plik ma atrybut „Tylko do odczytu”.\n%ls\n\nOtwórz Właściwości tego pliku i odznacz „Tylko do odczytu”.",path[i]);
            return 1;
        }
        // Request DELETE access only. No disposition, truncation or delete-on-close.
        HANDLE f=CreateFileW(path[i],DELETE,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,
                             NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
        if(f!=INVALID_HANDLE_VALUE){CloseHandle(f);continue;}
        DWORD err=GetLastError();
        if(err==ERROR_FILE_NOT_FOUND||err==ERROR_PATH_NOT_FOUND)continue;
        if(err==ERROR_ACCESS_DENIED && machine)continue; // original machine uninstaller requests UAC
        WCHAR reason[400]={0};
        FormatMessageW(FORMAT_MESSAGE_FROM_SYSTEM|FORMAT_MESSAGE_IGNORE_INSERTS,NULL,err,0,reason,400,NULL);
        swprintf(info,1800,L"%ls\n\nWindows • kod %lu\n%ls\n%ls",path[i],err,reason,
            err==ERROR_ACCESS_DENIED ?
              L"Brak dostępu do usunięcia. Jeśli poprzednią wersję zainstalowano jako administrator w Program Files, uruchom jej oryginalny Uninstall.exe jako administrator z tego samego konta." :
              L"Nie udało się potwierdzić dostępu do pliku. Odczekaj chwilę i spróbuj ponownie.");
        return 1;
    }
    return 0;
}
int WINAPI wWinMain(HINSTANCE me,HINSTANCE prev,LPWSTR cmd,int mode){
    int argc=0;
    WCHAR **argv=CommandLineToArgvW(GetCommandLineW(),&argc);
    if(!argv||argc!=3||wcslen(argv[1])>180||wcslen(argv[1])<4)return 2;
    for(int i=0;i<5;i++)swprintf(path[i],MAX_PATH,L"%ls\\%ls",argv[1],suffix[i]);
    BOOL machine=!wcscmp(argv[2],L"machine");
    LocalFree(argv);
    if(!check(machine))return 0;
    Sleep(700);
    while(check(machine)){
        if(MessageBoxW(NULL,info,TITLE,MB_RETRYCANCEL|MB_ICONEXCLAMATION|MB_SETFOREGROUND)!=IDRETRY)return 1;
    }
    return 0;
}
