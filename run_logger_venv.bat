@echo off
chcp 65001 >nul
title LocalLogAnalyzer - Виртуальное окружение

echo ========================================
echo LocalLogAnalyzer - Изолированное окружение
echo ========================================
echo.

echo Проверка Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python не найден в PATH
    echo Установите Python 3.8+ и добавьте в PATH
    pause
    exit /b 1
)

echo ✅ Python найден
echo.

echo Создание виртуального окружения...
if not exist "venv" (
    echo Создаю виртуальное окружение...
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Не удалось создать виртуальное окружение
        pause
        exit /b 1
    )
    echo ✅ Виртуальное окружение создано
) else (
    echo ✅ Виртуальное окружение уже существует
)

echo.
echo Активация виртуального окружения...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ❌ Не удалось активировать виртуальное окружение
    pause
    exit /b 1
)

echo ✅ Виртуальное окружение активировано
echo.

echo Проверка зависимостей в изолированном окружении...
python -c "import tkinter" >nul 2>&1
if errorlevel 1 (
    echo ❌ Tkinter не найден в виртуальном окружении
    echo Это критическая ошибка - Tkinter должен быть доступен
    pause
    exit /b 1
)

python -c "import requests" >nul 2>&1
if errorlevel 1 (
    echo ❌ requests не установлен
    echo Устанавливаю requests в виртуальное окружение...
    pip install requests
    if errorlevel 1 (
        echo ❌ Не удалось установить requests
        pause
        exit /b 1
    )
)

python -c "import dotenv" >nul 2>&1
if errorlevel 1 (
    echo ❌ python-dotenv не установлен
    echo Устанавливаю python-dotenv в виртуальное окружение...
    pip install python-dotenv
    if errorlevel 1 (
        echo ❌ Не удалось установить python-dotenv
        pause
        exit /b 1
    )
)

echo ✅ Все зависимости установлены в изолированном окружении
echo.

echo Создание директорий...
if not exist "logs" mkdir logs
if not exist "backup" mkdir backup
echo ✅ Директории созданы
echo.

echo Информация об окружении:
echo - Python: %VIRTUAL_ENV%\Scripts\python.exe
echo - Pip: %VIRTUAL_ENV%\Scripts\pip.exe
echo - Рабочая директория: %CD%
echo.

echo Запуск LocalLogAnalyzer в изолированном окружении...
echo.
python logger_gui_final.py

if errorlevel 1 (
    echo.
    echo ❌ Ошибка запуска скрипта
    echo Проверьте логи выше
    pause
) else (
    echo.
    echo ✅ Скрипт завершен успешно
)

echo.
echo Деактивация виртуального окружения...
call venv\Scripts\deactivate.bat
echo ✅ Виртуальное окружение деактивировано

pause 