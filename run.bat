@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -m src.assembler examples\specification.asm program.bin --test-mode
set "result=%ERRORLEVEL%"
popd
exit /b %result%
