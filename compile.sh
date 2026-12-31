#!/bin/sh
set -eu
mkdir -p stage
x86_64-w64-mingw32-windres --preprocessor=x86_64-w64-mingw32-gcc-posix --preprocessor-arg=-E --preprocessor-arg=-xc --preprocessor-arg=-DRC_INVOKED -i launcher.rc -o launcher.o
x86_64-w64-mingw32-gcc-posix -Os -municode -mwindows -s -static -Wl,--nxcompat,--dynamicbase -o stage/PDFMatrix.exe launcher.c launcher.o -lshell32 -luser32
x86_64-w64-mingw32-gcc-posix -Os -Wall -municode -mwindows -s -static -Wl,--nxcompat,--dynamicbase -o check.exe check.c -lrstrtmgr -lshell32 -luser32
