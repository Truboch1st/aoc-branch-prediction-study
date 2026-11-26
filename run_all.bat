@echo off
rem Usage:  run_all.bat 1     (first full run)
rem         run_all.bat 2     (second full run, at a different time)
rem Run this from "x64 Native Tools Command Prompt", in the folder with bench.cpp.
rem Plug in the charger, set the power mode to maximum performance and close other programs first.
set RUN=%1
if "%RUN%"=="" set RUN=1
for %%L in (O0 O1 O2 O3) do (
  echo Building and running GCC -%%L ...
  g++ -std=c++17 -%%L bench.cpp -o bench_gcc_%%L.exe
  bench_gcc_%%L.exe gcc_%%L 30 2 > results_gcc_%%L_run%RUN%.csv
)
echo Done. Files: results_gcc_O0..O3_run%RUN%.csv
