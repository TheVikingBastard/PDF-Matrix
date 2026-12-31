// SPDX-License-Identifier: AGPL-3.0-or-later
#define _WIN32_WINNT 0x0A00
#define UNICODE 1
#include <windows.h>
#include <shellapi.h>
#include <wchar.h>
typedef int (__cdecl *py_entry)(int, wchar_t **);
static wchar_t runtime[32768], library[32768];
static int failed(void) {
    wchar_t error[512];
    swprintf(error,512,L"Nie udało się uruchomić PDF Matrix (kod %lu).\nSprawdź kompletność instalacji.",GetLastError());
    MessageBoxW(NULL,error,L"PDF Matrix 3.14",MB_ICONERROR|MB_OK);
    return 1;
}
int WINAPI wWinMain(HINSTANCE me,HINSTANCE prev,LPWSTR cmd,int mode){
    DWORD n=GetModuleFileNameW(NULL,runtime,32768);
    if(!n || n>=32720)return failed();
    wchar_t *base=wcsrchr(runtime,L'\\');
    if(!base)return failed();
    wcscpy(base,L"\\runtime");
    wcscpy(library,runtime);
    wcscat(library,L"\\python313.dll");
    if(!SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_DEFAULT_DIRS) || !AddDllDirectory(runtime))return failed();
    HMODULE dll=LoadLibraryExW(library,NULL,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
    if(!dll)return failed();
    py_entry py=(py_entry)GetProcAddress(dll,"Py_Main");
    if(!py)return failed();
    int argc;
    wchar_t **argv=CommandLineToArgvW(GetCommandLineW(),&argc);
    if(!argv || !argc)return failed();
    wchar_t **args=calloc(argc+5,sizeof(wchar_t *));
    if(!args)return failed();
    args[0]=argv[0];args[1]=L"-I";args[2]=L"-B";args[3]=L"-c";
    args[4]=L"import pm_start; pm_start.run()";
    for(int i=1;i<argc;i++)args[i+4]=argv[i];
    int result=py(argc+4,args);
    LocalFree(argv); free(args);
    return result;
}
