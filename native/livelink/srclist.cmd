@echo off
rem srclist.cmd <response file> <object folder> <source folder>...
rem Appends every source of each folder's sources.lst to the compiler's response file, as <folder>\<name> in the
rem list's order. An .asm is assembled into the object folder at once, and its object goes into the file instead.
rem One list per folder is the one place a source is named; every build reads the lists, none repeats them.
setlocal
set "RSP=%~1"
set "OBJ=%~2"
shift
shift
:next
if "%~1"=="" exit /b 0
if not exist "%~1\sources.lst" (echo srclist: %~1\sources.lst is missing & exit /b 1)
for /f "usebackq eol=# tokens=*" %%F in ("%~1\sources.lst") do (
  call :one "%~1\%%F"
  if errorlevel 1 exit /b 1
)
shift
goto next

:one
if /i "%~x1"==".asm" goto asm
>>"%RSP%" echo %1
exit /b 0
:asm
ml64 /nologo /c /Fo"%OBJ%\%~n1.obj" %1
if errorlevel 1 exit /b 1
>>"%RSP%" echo "%OBJ%\%~n1.obj"
exit /b 0
