@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -m src.assembler examples\copy.asm copy.bin
if not errorlevel 1 python -m src.interpreter copy.bin memory.csv 1100 1102
set "result=%ERRORLEVEL%"
popd
exit /b %result%
