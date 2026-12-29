@echo off
rem The link helper (README.md): version.dll with the live link, built with MSVC for x64.
rem   build.cmd [folder]   version.dll and version.map into the folder (default: out\ beside this file)
rem   build.cmd 1800 [folder] / build.cmd 2205 [folder]   the same for Anno 1800 or Anno 2205 (default: out\anno1800)
rem   build.cmd test       the host tests (no game needed; link\pipe_run.py needs Python 3.12 or later; with LIVELINK_NO_PIPE set the
rem                        runs over a real pipe are left out, for a checkout without the Toolbox's client)
setlocal
cd /d "%~dp0"
where cl >nul 2>nul
if not errorlevel 1 goto msvc_ready
rem no compiler on the path: Visual Studio's own locator finds the newest install with the C++ tools
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%VSWHERE%" goto no_msvc
set "VSDIR="
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSDIR=%%i"
if not defined VSDIR goto no_msvc
call "%VSDIR%\VC\Auxiliary\Build\vcvars64.bat" >nul
where cl >nul 2>nul
if errorlevel 1 goto no_msvc
:msvc_ready
if not exist build117_numbers.h (echo the game build's data pack is not applied: python apply_data.py livelink-data-3.0.2-2.zip, see README.md & exit /b 1)
if "%~1"=="test" goto test

set "GAMEDEF="
set "GAMEDIR="
if "%~1"=="1800" set "GAMEDEF=/DHLIB_GAME_1800"
if "%~1"=="1800" set "GAMEDIR=\anno1800"
if "%~1"=="2205" set "GAMEDEF=/DHLIB_GAME_2205"
if "%~1"=="2205" set "GAMEDIR=\anno2205"
if defined GAMEDEF shift
if "%~1"=="117" shift
set "LOUT=%~1"
if "%LOUT%"=="" set "LOUT=%~dp0out%GAMEDIR%"
if exist "%LOUT%\obj" rmdir /s /q "%LOUT%\obj"
mkdir "%LOUT%\obj"
type nul > "%LOUT%\obj\sources.rsp"
rem the sources of each folder are in its sources.lst; srclist.cmd writes them into the compiler's response file
call "%~dp0srclist.cmd" "%LOUT%\obj\sources.rsp" "%LOUT%\obj" framework link crash
if errorlevel 1 (rmdir /s /q "%LOUT%\obj" 2>nul & echo the link helper build failed: a source list & exit /b 1)
>>"%LOUT%\obj\sources.rsp" echo link\linkonly.c
rem /Brepro and a fixed stamp: the same sources and compiler give the same bytes (no time stamp, no __DATE__)
cl /nologo /MP /I. /Iframework /Ilink /Icrash /O2 /W3 /LD /Brepro %GAMEDEF% /DHLIB_RELEASE=\"0.7.0\" /DHLIB_BUILD_STAMP=\"link-0.7.0\" /Fo"%LOUT%\obj\\" @"%LOUT%\obj\sources.rsp" /Fe:"%LOUT%\version.dll" /link /Brepro /DEF:version.def /MAP:"%LOUT%\version.map" /IMPLIB:"%LOUT%\obj\version.lib" user32.lib kernel32.lib advapi32.lib
set RC=%errorlevel%
rmdir /s /q "%LOUT%\obj" 2>nul
if not %RC%==0 (echo the link helper build failed with %RC% & exit /b 1)
echo the link helper: %LOUT%\version.dll
exit /b 0

:test
rem util.h's parts: what a test that needs one of them builds
set "UTIL=framework\util.c framework\sessrec.c framework\savebuf.c framework\pathtext.c framework\textscan.c framework\shim.c framework\detmath.c framework\modprofiles.c"
call :host crashreport_test "crash\crashreport_test.c crash\mod_crashreport.c crash\crashreport_hang.c crash\crashreport_logic.c %UTIL% advapi32.lib" "/Ilink /Icrash" || exit /b 1
call :host scriptsets_test "framework\scriptsets_test.c framework\script_api.c" "/Ilink /Icrash" || exit /b 1
call :host hooks_test "framework\hooks_test.c" "/Ilink /Icrash /O2" || exit /b 1
call :host framework_test "framework\framework_test.c framework\features_logic.c framework\health_logic.c framework\layercount_logic.c framework\guardedread.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host textscan_test "framework\textscan_test.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host shim_test "framework\shim_test.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host hookpoints_test "framework\hookpoints_test.c" "/Ilink /Icrash" || exit /b 1
call :host unitwalk_test "framework\unitwalk_test.c framework\unitwalk_logic.c" "/Ilink /Icrash" || exit /b 1
call :host relay_test "framework\relay_test.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host compwalk_test "framework\compwalk_test.c framework\compwalk_logic.c" "/Ilink /Icrash" || exit /b 1
call :host areaslots_test "framework\areaslots_test.c framework\areaslots_logic.c" "/Ilink /Icrash" || exit /b 1
call :host account_test "framework\account_test.c framework\account_logic.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host gamesetup_test "framework\gamesetup_test.c framework\gamesetup_logic.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host logging_test "framework\logging_test.c framework\logging.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host window_test "framework\window_test.c framework\window_logic.c" "/Ilink /Icrash" || exit /b 1
call :host enginestr_test "framework\enginestr_test.c framework\enginestr_logic.c" "/Ilink /Icrash" || exit /b 1
call :host bus_test "framework\bus_test.c" "/Ilink /Icrash" || exit /b 1
call :host luacmd_test "framework\luacmd_test.c" "/Ilink /Icrash" || exit /b 1
call :host guard_test "framework\guard_test.c framework\guard.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host filewrite_test "framework\filewrite_test.c framework\filewrite.c" "/Ilink /Icrash" || exit /b 1
call :host pauseclaim_test "framework\pauseclaim_test.c framework\pauseclaim_logic.c" "/Ilink /Icrash" || exit /b 1
call :host layercount_test "framework\layercount_test.c framework\layercount_logic.c" "/Ilink /Icrash" || exit /b 1
call :host instance_test "framework\instance_test.c framework\instance_logic.c" "/Ilink /Icrash" || exit /b 1
call :host uiframe_test "framework\uiframe_test.c framework\locks.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host locks_test "framework\locks_test.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host poolwatch_test "framework\poolwatch_test.c framework\poolwatch_logic.c" "/Ilink /Icrash" || exit /b 1
call :host lifecycle_test "framework\lifecycle_test.c framework\lifecycle_logic.c" "/Ilink /Icrash" || exit /b 1
call :host engine_units_test "framework\engine_units_test.c framework\engine_units.c" "/Ilink /Icrash" || exit /b 1
call :host engine_calls_test "framework\engine_calls_test.c framework\engine_calls.c" "/Ilink /Icrash" || exit /b 1
call :host hlibbool_test "framework\hlibbool_test.c" "/Ilink /Icrash" || exit /b 1
call :host callturns_test "framework\callturns_test.c framework\callturns.c framework\sessrec.c" "/Ilink /Icrash" || exit /b 1
call :host blockchunk_test "framework\blockchunk_test.c framework\blockchunk.c" "/Ilink /Icrash" || exit /b 1
call :host persist_test "framework\persist_test.c framework\persist_logic.c" "/Ilink /Icrash" || exit /b 1
call :host mods_test "framework\mods_test.c framework\mods.c framework\mods_logic.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host config_test "framework\config_test.c framework\config_logic.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host reload_test "link\reload_test.c link\reload_logic.c link\reload_files.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host livelink_test "link\livelink_test.c link\livelink_logic.c link\livelink_log_logic.c link\livelink_wire_logic.c link\livelink_lua_logic.c %UTIL%" "/Ilink /Icrash" || exit /b 1
call :host stability_test "link\stability_test.c link\stability_logic.c" "/Ilink /Icrash" || exit /b 1
call :host debug_test "link\debug_test.c link\debug_logic.c" "/Ilink /Icrash" || exit /b 1
call :host linkmodules_test "link\linkmodules_test.c link\modules_logic.c framework\features_logic.c" "/Ilink /Icrash" || exit /b 1
call :host livevalues_test "link\livevalues_test.c link\livevalues_logic.c link\widgetread_logic.c" "/Ilink /Icrash" || exit /b 1
call :host widgetread_test "link\widgetread_test.c link\widgetread.c link\widgetread_logic.c" "/Ilink /Icrash" || exit /b 1
rem every target the link's code uses is in a list its start resolves
python link\targets_check.py
if errorlevel 1 exit /b 1
rem the link's engine side with the engine stubbed, against the Toolbox's client over a real pipe
cl /nologo /I. /Iframework /Ilink /W3 /DRELOAD_START_WAIT_MS=1500 /DRELOAD_END_WAIT_MS=4000 /DLL_STALL_MIN_MS=200 /Fe:livelink_pipe_test.exe link\livelink_pipe_test.c link\livelink_logic.c link\livelink_log_logic.c link\livelink_session.c link\livelink_wire_logic.c link\livelink_lua_logic.c link\livevalues_logic.c link\widgetread_logic.c link\stability_logic.c link\debug_logic.c link\modules_logic.c framework\features_logic.c %UTIL% framework\filewrite.c framework\window.c framework\window_logic.c user32.lib advapi32.lib
if errorlevel 1 exit /b 1
if defined LIVELINK_NO_PIPE (set RC=0) else (python link\pipe_run.py "%CD%\livelink_pipe_test.exe" & call set RC=%%errorlevel%%)
del /q *.obj livelink_pipe_test.exe 2>nul
if not %RC%==0 (echo pipe_run failed with %RC% & exit /b 1)
call :game_tests "" anno117 || exit /b 1
call :game_tests /DHLIB_GAME_1800 anno1800 || exit /b 1
call :game_tests /DHLIB_GAME_2205 anno2205 || exit /b 1
echo all host tests passed
exit /b 0

rem :game_tests <cl define> <game key>: the game header test of one edition and, for a game with no engine side,
rem the link run over a real pipe
:game_tests
cl /nologo /I. /Iframework /W3 %~1 /Fe:game_test.exe game_test.c
if errorlevel 1 exit /b 1
.\game_test.exe
set RC=%errorlevel%
del /q *.obj game_test.exe 2>nul
if not %RC%==0 (echo game_test failed with %RC% & exit /b 1)
if "%~1"=="" exit /b 0
cl /nologo /I. /Iframework /Ilink /W3 %~1 /DRELOAD_START_WAIT_MS=1500 /DRELOAD_END_WAIT_MS=4000 /DLL_STALL_MIN_MS=200 /Fe:livelink_pipe_%~2.exe link\livelink_pipe_test.c link\livelink_logic.c link\livelink_log_logic.c link\livelink_session.c link\livelink_wire_logic.c link\livelink_lua_logic.c link\livevalues_logic.c link\widgetread_logic.c link\stability_logic.c link\debug_logic.c link\modules_logic.c framework\features_logic.c %UTIL% framework\filewrite.c framework\window.c framework\window_logic.c user32.lib advapi32.lib
if errorlevel 1 exit /b 1
if defined LIVELINK_NO_PIPE (set RC=0) else (python link\pipe_run.py "%CD%\livelink_pipe_%~2.exe" %~2 & call set RC=%%errorlevel%%)
del /q *.obj livelink_pipe_%~2.exe 2>nul
if not %RC%==0 (echo pipe_run %~2 failed with %RC% & exit /b 1)
exit /b 0

rem :host name "sources" "flags": one host test built, run and removed
:host
cl /nologo /I. /Iframework /W3 %~3 /Fe:%1.exe %~2
if errorlevel 1 exit /b 1
.\%1.exe
set RC=%errorlevel%
del /q *.obj %1.exe 2>nul
if not %RC%==0 (echo %1 failed with %RC% & exit /b 1)
exit /b 0

:no_msvc
echo No MSVC found: install Visual Studio or its Build Tools with "Desktop development with C++", or run this from
echo an "x64 Native Tools Command Prompt".
exit /b 1
