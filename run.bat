@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -m src.assembler examples\compare.asm compare.bin
if not errorlevel 1 python -m src.interpreter compare.bin memory.csv 1100 1102
set "result=%ERRORLEVEL%"
popd
exit /b %result%
