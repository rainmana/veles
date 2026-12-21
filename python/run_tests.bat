@echo off
rem Modified by Alec Akin (rainmana) for the Veles fork.
cd /d "%~dp0"
python -m unittest discover %*
