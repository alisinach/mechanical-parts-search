@echo off
chcp 65001 >nul
title Motor Jestjoei-e Qateh-Mekani
echo.
echo ============================================
echo   موتور جستجوی قطعات مکانیکی - Mechanical Parts Search
echo ============================================
echo.
echo ۱. اجرای تطبیق فرم و ساخت خروجی اکسل (Run Matching + Excel Output)
echo ۲. اجرای جستجوی نمونه در کنسول (Sample Search)
echo ۳. اجرای رابط کاربری خط فرمان (CLI UI)
echo ۴. خروج (Exit)
echo.
set /p choice="گزینه را انتخاب کنید (۱-۴): "
if "%choice%"=="1" goto run_match
if "%choice%"=="2" goto run_sample
if "%choice%"=="3" goto run_cli
if "%choice%"=="4" exit
goto end

:run_match
echo.
echo ► در حال تطبیق فرم با فایل مرجع و ساخت خروجی اکسل...
python "%~dp0match_form_to_total.py"
goto done

:run_sample
echo.
echo ► در حال بارگذاری موتور جستجو و اجرای نمونه...
python "%~dp0sample_search.py"
goto done

:run_cli
echo.
echo ► در حال اجرای رابط کاربری خط فرمان...
python "%~dp0search_cli.py"
goto done

:done
echo.
echo Press any key to continue...
pause >nul

:end
