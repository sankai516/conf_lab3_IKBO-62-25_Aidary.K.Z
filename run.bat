@echo off
setlocal
pushd "%~dp0" || exit /b 1
for %%E in (mixed all_ge all_lt) do (
    call :run_example %%E
    if errorlevel 1 goto failed
)
popd
exit /b 0

:failed
popd
exit /b 1

:run_example
echo Example: vector_%1
python -m src.assembler examples\vector_%1.asm vector_%1.bin
if errorlevel 1 exit /b 1
python -m src.interpreter vector_%1.bin vector_%1.csv 1200 1206
if errorlevel 1 exit /b 1
type vector_%1.csv
exit /b %ERRORLEVEL%
