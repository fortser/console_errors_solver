#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DEBUG версия LocalLogAnalyzer для диагностики
"""

import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox, simpledialog
import subprocess
import threading
import queue
import time
import os
import re

class DebugLogger:
    """Упрощенная версия для диагностики"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("LocalLogAnalyzer - Полная версия")
        self.root.geometry("1000x600")
        
        # Состояние
        self.process = None
        self.is_running = False
        self.log_queue = queue.Queue()
        
        # UI
        self.create_widgets()
        
        # Запуск обработчика логов
        self.log_processor_running = True
        self.log_processor_thread = threading.Thread(target=self.process_log_queue, daemon=True)
        self.log_processor_thread.start()
        
        # Счетчик строк для отладки
        self.debug_counter = 0
        
    def create_widgets(self):
        """Создает простой UI"""
        # Фрейм
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Путь к файлу
        ttk.Label(main_frame, text="Batch файл:").pack(anchor=tk.W)
        
        path_frame = ttk.Frame(main_frame)
        path_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.path_var = tk.StringVar(value=r"E:\SD_comfyUI\run_nvidia_gpu_fixed.bat")
        self.path_entry = ttk.Entry(path_frame, textvariable=self.path_var)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Button(path_frame, text="Выбрать", command=self.browse_file).pack(side=tk.RIGHT, padx=(5, 0))
        
        # Кнопки
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=(0, 10))
        
        self.start_button = ttk.Button(button_frame, text="Start", command=self.start_process)
        self.start_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.stop_button = ttk.Button(button_frame, text="Stop", command=self.stop_process, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT)
        
        self.save_log_button = ttk.Button(button_frame, text="Save Log", command=self.save_log)
        self.save_log_button.pack(side=tk.LEFT, padx=(5, 0))
        
        self.commentary_button = ttk.Button(button_frame, text="Send — Commentary", command=self.send_commentary)
        self.commentary_button.pack(side=tk.LEFT, padx=(5, 0))
        
        self.error_button = ttk.Button(button_frame, text="Send — Error", command=self.send_error)
        self.error_button.pack(side=tk.LEFT, padx=(5, 0))
        
        # Раскрашиваем кнопки в соответствующие цвета
        self.style = ttk.Style()
        
        # Светло-салатовый для Commentary
        self.style.configure('Commentary.TButton', 
                           background='#90EE90', 
                           foreground='#000000',
                           bordercolor='#32CD32')
        
        # Светло-вишневый для Error
        self.style.configure('Error.TButton', 
                           background='#FFB6C1', 
                           foreground='#000000',
                           bordercolor='#DC143C')
        
        # Применяем стили
        self.commentary_button.configure(style='Commentary.TButton')
        self.error_button.configure(style='Error.TButton')
        
        self.system_info_button = ttk.Button(button_frame, text="System Info", command=self.show_system_info)
        self.system_info_button.pack(side=tk.LEFT, padx=(5, 0))
        
        # Статус
        self.status_var = tk.StringVar(value="Готов")
        ttk.Label(main_frame, textvariable=self.status_var).pack()
        
        # Лог
        ttk.Label(main_frame, text="Лог (с отладкой):").pack(anchor=tk.W, pady=(10, 0))
        
        self.log_text = scrolledtext.ScrolledText(main_frame, height=20)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Отладочная информация
        ttk.Label(main_frame, text="Отладка:").pack(anchor=tk.W, pady=(10, 0))
        
        self.debug_text = scrolledtext.ScrolledText(main_frame, height=8)
        self.debug_text.pack(fill=tk.X)
        
        # Поиск по логу
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(pady=(10, 0))
        
        ttk.Label(search_frame, text="Поиск:").pack(side=tk.LEFT, padx=(0, 5))
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(search_frame, text="Найти", command=self.search_log).pack(side=tk.LEFT)
        
    def browse_file(self):
        """Выбор файла"""
        filename = filedialog.askopenfilename(
            title="Выберите batch файл",
            filetypes=[("Batch файлы", "*.bat"), ("Все файлы", "*.*")]
        )
        if filename:
            self.path_var.set(filename)
    
    def add_debug(self, message):
        """Добавляет отладочное сообщение"""
        timestamp = time.strftime("%H:%M:%S")
        self.debug_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.debug_text.see(tk.END)
        print(f"DEBUG: {message}")
    
    def add_log(self, message):
        """Добавляет сообщение в лог"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        
        # Подсветка ключевых паттернов
        self.highlight_patterns(message)
        
        print(f"LOG: {message}")
    
    def highlight_patterns(self, text):
        """Подсвечивает ключевые паттерны в логе"""
        # Ключевые паттерны для подсветки
        patterns = [
            (r'ERROR|Exception|Traceback|CRITICAL', 'error'),
            (r'WARN|Warning', 'warning'),
            (r'OOM|out of memory|failed|failure', 'critical'),
            (r'segmentation fault', 'critical'),
            # ComfyUI специфичные паттерны
            (r'ComfyUI|custom_nodes|Loading|Loaded', 'info'),
            (r'FETCH|Data|server|Starting', 'info'),
            (r'Context impl|SQLiteImpl|DDL', 'info')
        ]
        
        for pattern, tag in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                # Создаем тег если его нет
                if tag not in self.log_text.tag_names():
                    if tag == 'error':
                        self.log_text.tag_configure(tag, background='#ffcccc', foreground='#cc0000')
                    elif tag == 'warning':
                        self.log_text.tag_configure(tag, background='#ffffcc', foreground='#cc6600')
                    elif tag == 'critical':
                        self.log_text.tag_configure(tag, background='#ffccff', foreground='#cc00cc')
                    elif tag == 'info':
                        self.log_text.tag_configure(tag, background='#ccffcc', foreground='#006600')
                
                # Применяем тег к последней строке
                last_line = self.log_text.index(tk.END).split('.')[0]
                if last_line != '1':
                    line_start = f"{int(last_line)-1}.0"
                    line_end = f"{int(last_line)-1}.end"
                    self.log_text.tag_add(tag, line_start, line_end)
    
    def start_process(self):
        """Запускает процесс"""
        batch_path = self.path_var.get().strip()
        if not batch_path or not os.path.exists(batch_path):
            messagebox.showerror("Ошибка", "Файл не найден")
            return
        
        try:
            self.add_debug(f"Запуск процесса: {batch_path}")
            
            # Получаем директорию batch файла
            batch_dir = os.path.dirname(os.path.abspath(batch_path))
            batch_name = os.path.basename(batch_path)
            
            self.add_debug(f"Рабочая директория: {batch_dir}")
            self.add_debug(f"Имя файла: {batch_name}")
            
            # Команда
            cmd = ['cmd.exe', '/c', batch_name]
            
            # Переменные окружения
            env = os.environ.copy()
            env['PYTHONUNBUFFERED'] = '1'
            env['PYTHONIOENCODING'] = 'utf-8'
            
            self.add_debug(f"Команда: {cmd}")
            self.add_debug(f"Переменные окружения: PYTHONUNBUFFERED=1, PYTHONIOENCODING=utf-8")
            
            # Запуск процесса
            kwargs = {
                'stdout': subprocess.PIPE,
                'stderr': subprocess.STDOUT,
                'text': True,
                'bufsize': 1,
                'cwd': batch_dir,
                'encoding': 'utf-8',
                'errors': 'replace',
                'env': env
            }
            
            self.add_debug(f"Параметры subprocess: {kwargs}")
            
            self.process = subprocess.Popen(cmd, **kwargs)
            self.is_running = True
            
            self.add_debug(f"Процесс запущен с PID: {self.process.pid}")
            
            # Обновление UI
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
            self.status_var.set(f"Running (PID: {self.process.pid})")
            
            # Очистка логов
            self.log_text.delete(1.0, tk.END)
            self.debug_text.delete(1.0, tk.END)
            
            # Запуск чтения вывода
            self.add_debug("Запуск потока чтения вывода...")
            output_thread = threading.Thread(target=self.read_output, daemon=True)
            output_thread.start()
            
            # Запуск мониторинга
            monitor_thread = threading.Thread(target=self.monitor_process, daemon=True)
            monitor_thread.start()
            
        except Exception as e:
            self.add_debug(f"ОШИБКА запуска: {e}")
            messagebox.showerror("Ошибка", f"Не удалось запустить процесс: {e}")
    
    def read_output(self):
        """Читает вывод процесса"""
        self.add_debug("Поток чтения вывода запущен")
        
        try:
            while self.is_running and self.process:
                # Читаем строку
                line = self.process.stdout.readline()
                
                if not line:
                    # Проверяем, завершился ли процесс
                    if self.process and self.process.poll() is not None:
                        self.add_debug("Процесс завершился, выход из цикла чтения")
                        break
                    
                    # Небольшая пауза
                    time.sleep(0.1)
                    continue
                
                # Обработка строки
                line = line.rstrip('\r\n')
                if line:
                    self.debug_counter += 1
                    self.add_debug(f"Прочитана строка #{self.debug_counter}: {line[:50]}...")
                    
                    # Добавляем в очередь для UI
                    self.log_queue.put(line)
                
        except Exception as e:
            self.add_debug(f"ОШИБКА чтения вывода: {e}")
    
    def process_log_queue(self):
        """Обрабатывает очередь логов"""
        self.add_debug("Обработчик очереди логов запущен")
        
        while self.log_processor_running:
            try:
                # Получаем строку из очереди
                line = self.log_queue.get(timeout=0.1)
                
                # Обновляем UI в главном потоке
                self.root.after(0, self.add_log, line)
                
            except queue.Empty:
                continue
            except Exception as e:
                self.add_debug(f"ОШИБКА обработки очереди: {e}")
    
    def monitor_process(self):
        """Мониторит процесс"""
        self.add_debug("Мониторинг процесса запущен")
        
        try:
            while self.is_running and self.process:
                if self.process.poll() is not None:
                    exit_code = self.process.returncode
                    self.add_debug(f"Процесс завершился с кодом: {exit_code}")
                    
                    # Обновляем UI в главном потоке
                    self.root.after(0, self.process_finished, exit_code)
                    break
                
                time.sleep(0.5)
                
        except Exception as e:
            self.add_debug(f"ОШИБКА мониторинга: {e}")
    
    def process_finished(self, exit_code):
        """Обрабатывает завершение процесса"""
        self.add_debug(f"Обработка завершения процесса: код {exit_code}")
        
        self.is_running = False
        self.process = None
        
        # Обновление UI
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        
        if exit_code == 0:
            self.status_var.set(f"Stopped (exit code: {exit_code})")
        else:
            self.status_var.set(f"Stopped (exit code: {exit_code})")
        
        self.add_debug(f"Процесс остановлен, всего строк: {self.debug_counter}")
    
    def save_log(self):
        """Сохраняет текущий лог в файлы"""
        try:
            # Создаем директорию для логов
            import os
            log_dir = "logs"
            os.makedirs(log_dir, exist_ok=True)
            
            # Сохранение plain log
            plain_log_path = os.path.join(log_dir, "latest.log")
            with open(plain_log_path, 'w', encoding='utf-8') as f:
                f.write(self.log_text.get(1.0, tk.END))
            
            # Сохранение JSONL
            jsonl_path = os.path.join(log_dir, "latest.jsonl")
            with open(jsonl_path, 'w', encoding='utf-8') as f:
                lines = self.log_text.get(1.0, tk.END).split('\n')
                for i, line in enumerate(lines[:-1]):  # Исключаем пустую строку в конце
                    if line.strip():
                        # Простой парсинг строки лога
                        parts = line.split(' | ', 1)
                        if len(parts) == 2:
                            timestamp_part = parts[0]
                            text_part = parts[1]
                            
                            # Создаем JSONL запись
                            import json
                            from datetime import datetime, timezone
                            jsonl_entry = {
                                'line_no': i + 1,
                                'ts_iso': datetime.now(timezone.utc).isoformat(),
                                'stream': 'stdout',
                                'text': text_part
                            }
                            f.write(json.dumps(jsonl_entry, ensure_ascii=False) + '\n')
            
            self.add_debug(f"Лог сохранен: {plain_log_path}, {jsonl_path}")
            self.add_log(f"✅ Лог сохранен в: {plain_log_path}")
            
        except Exception as e:
            self.add_debug(f"ОШИБКА сохранения: {e}")
            self.add_log(f"❌ Ошибка сохранения: {e}")
    
    def send_commentary(self):
        """Отправляет лог на анализ в режиме Commentary"""
        self.send_to_perplexity("Commentary")
    
    def send_error(self):
        """Отправляет лог на анализ в режиме Error"""
        self.send_to_perplexity("Error")
    
    def send_to_perplexity(self, mode):
        """Отправляет данные в Perplexity API"""
        try:
            # Проверяем наличие API ключа
            api_key = self.get_api_key()
            if not api_key:
                self.add_log(f"❌ Не указан API ключ Perplexity")
                return
            
            # Определяем кнопку для изменения текста
            button = self.commentary_button if mode == "Commentary" else self.error_button
            original_text = button.cget("text")
            
            # Меняем текст кнопки на индикатор ожидания
            button.config(text="Wait for 6 sec...", state=tk.DISABLED)
            
            # Подготовка payload
            payload = self.prepare_payload(mode)
            
            # Запускаем API вызов в отдельном потоке
            api_thread = threading.Thread(target=self._call_api_async, 
                                       args=(payload, mode, api_key, button, original_text),
                                       daemon=True)
            api_thread.start()
            
        except Exception as e:
            # Восстанавливаем кнопку в случае ошибки
            button = self.commentary_button if mode == "Commentary" else self.error_button
            if mode == "Commentary":
                button.config(text="Send — Commentary", state=tk.NORMAL)
            else:
                button.config(text="Send — Error", state=tk.NORMAL)
            
            self.add_debug(f"ОШИБКА отправки в Perplexity: {e}")
            self.add_log(f"❌ Ошибка API: {e}")
    
    def get_api_key(self):
        """Получает API ключ из .env файла или запрашивает у пользователя"""
        try:
            # Пытаемся загрузить из .env
            from dotenv import load_dotenv
            load_dotenv()
            
            api_key = os.getenv("PERPLEXITY_API_KEY")
            if api_key:
                return api_key
            
            # Если нет в .env, запрашиваем у пользователя
            api_key = tk.simpledialog.askstring("API Ключ", "Введите ваш Perplexity API ключ:")
            if api_key:
                # Сохраняем в .env
                with open(".env", "w", encoding="utf-8") as f:
                    f.write(f"PERPLEXITY_API_KEY={api_key}\n")
                return api_key
            
            return None
            
        except Exception as e:
            self.add_debug(f"ОШИБКА получения API ключа: {e}")
            return None
    
    def prepare_payload(self, mode):
        """Подготавливает payload для отправки в API"""
        # Получаем содержимое лога
        log_content = self.log_text.get(1.0, tk.END)
        
        # Создаем JSONL для отправки
        lines = log_content.split('\n')
        log_blocks = []
        
        for i, line in enumerate(lines[:-1]):  # Исключаем пустую строку в конце
            if line.strip():
                # Парсим строку лога
                parts = line.split(' | ', 1)
                if len(parts) == 2:
                    timestamp_part = parts[0]
                    text_part = parts[1]
                    
                    log_blocks.append({
                        'line_no': i + 1,
                        'text': text_part
                    })
        
        payload = {
            "metadata": {
                "command": self.path_var.get(),
                "total_lines": len(log_blocks),
                "mode": mode
            },
            "log_blocks": log_blocks,
            "user_request": {
                "mode": mode
            }
        }
        
        return payload
    
    def call_perplexity_api(self, payload, mode, api_key):
        """Вызывает Perplexity API"""
        import requests
        
        url = "https://api.perplexity.ai/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # Формируем сообщения для API
        system_prompt = self.get_system_prompt(mode)
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": str(payload)}
        ]
        
        # Настройки в зависимости от режима
        if mode == "Commentary":
            data = {
                "model": "sonar",  # Более простая модель для Commentary
                "messages": messages,
                "max_tokens": 1200,  # Меньше токенов для Commentary
                "temperature": 0.3   # Немного выше температура для Commentary
            }
        else:
            # Error режим - используем sonar-pro с полными настройками
            data = {
                "model": "sonar-pro",
                "messages": messages,
                "max_tokens": 2000,
                "temperature": 0.1
            }
        
        # Добавляем web-search для Commentary и Error режимов (только для первого сообщения)
        if not payload.get("metadata", {}).get("is_continuation", False):
            data["search"] = True
        
        self.add_debug(f"Отправка в Perplexity API (режим: {mode}, модель: {data['model']}, токены: {data['max_tokens']}, температура: {data['temperature']})")
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        return response.json()
    
    def get_system_prompt(self, mode):
        """Возвращает системный prompt для указанного режима"""
        if mode == "Commentary":
            return """Вы — эксперт по анализу логов программ. Прочитайте metadata и присланные блоки лога. 

Если это первое сообщение (is_continuation: false):
Перед анализом выполните web-поиск по ключевым фразам из логов для получения актуальной информации. Затем дайте ответ в формате Markdown с четкими разделами:

## 📋 Краткое резюме
Краткое описание (2-3 предложения) того, что происходит в логах.

## 🔍 Ключевые наблюдения
- Маркированный список важных событий с указанием номеров строк/блоков лога
- Выделите наиболее значимые моменты

## ⚙️ Активные подсистемы
Опишите, какие модули/подсистемы активны и что они делают.

## 💡 Рекомендации
Какие команды/логи посмотреть далее для более детального анализа.

## 🌐 Web-информация
Добавьте релевантную информацию из web-поиска, если она поможет лучше понять контекст.

Если это продолжение диалога (is_continuation: true):
ВНИМАНИЕ: Вам предоставлены логи с улучшенной фильтрацией. Логи содержат:

- **Первые 20 строк:** Системная информация, характеристики компьютера, версии драйверов и библиотек
- **Последние 40 строк:** Последние события, ошибки, проблемы (критические события обычно в конце)

Для эффективного поиска информации:

1. Сначала просканируйте первые строки по ключевым словам из вопроса (системная информация)
2. Затем проанализируйте последние строки (текущие события и проблемы)
3. Используйте поиск по номерам строк для быстрой навигации
4. Обратите особое внимание на строки с техническими деталями

Инструкции по поиску:
- Ищите строки, содержащие ключевые слова из вопроса
- Анализируйте контекст вокруг найденных строк
- Если информации много, выделите самое важное
- Будьте конкретными и указывайте номера строк

Ответьте на конкретный вопрос пользователя, используя найденную информацию из логов.

Не придумывайте фактов — опирайтесь только на присланные строки, metadata и результаты web-поиска."""
        
        elif mode == "Error":
            return """Вы — инженер по отладке. 

Если это первое сообщение (is_continuation: false):
Перед анализом выполните web-поиск по ключевым фразам из логов (StackOverflow, GitHub Issues, Reddit, официальные docs). Затем:
1) Определите наиболее вероятную причину ошибки.
2) Проанализируйте стек/traceback и выделите критические строки (указывайте номера).
3) Сформулируйте 3–5 практических шагов по устранению, включая примеры команд.
4) Приложите 3 наиболее релевантные ссылки с коротким комментарием.
5) Укажите, какие дополнительные данные нужны для подтверждения гипотезы.

Если это продолжение диалога (is_continuation: true):
ВНИМАНИЕ: Вам предоставлены логи с улучшенной фильтрацией. Логи содержат:

- **Первые 20 строк:** Системная информация, характеристики компьютера, версии драйверов и библиотек
- **Последние 40 строк:** Последние события, ошибки, проблемы (критические события обычно в конце)

Для эффективного поиска информации:

1. Сначала просканируйте первые строки по ключевым словам из вопроса (системная информация)
2. Затем проанализируйте последние строки (текущие события и проблемы)
3. Используйте поиск по номерам строк для быстрой навигации
4. Обратите особое внимание на строки с техническими деталями

Инструкции по поиску:
- Ищите строки, содержащие ключевые слова из вопроса
- Анализируйте контекст вокруг найденных строк
- Если информации много, выделите самое важное
- Будьте конкретными и указывайте номера строк

Ответьте на конкретный вопрос пользователя по отладке, используя найденную информацию из логов.

Формат ответа — Markdown."""
        
        return "Анализируйте лог и дайте полезные рекомендации."
    
    def show_response(self, response, mode):
        """Показывает ответ от API в отдельном окне с диалоговым режимом"""
        # Создаем новое окно
        response_window = tk.Toplevel(self.root)
        response_window.title(f"Ответ Perplexity - {mode}")
        response_window.geometry("900x700")
        
        # Получаем текст ответа
        try:
            content = response['choices'][0]['message']['content']
        except (KeyError, IndexError):
            content = "Ошибка получения ответа от API"
        
        # Создаем фрейм для диалога
        dialog_frame = ttk.Frame(response_window)
        dialog_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Виджет для отображения диалога
        dialog_text = scrolledtext.ScrolledText(dialog_frame, wrap=tk.WORD, height=20)
        dialog_text.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Вставляем первый ответ
        dialog_text.insert(tk.END, f"🤖 **Ответ модели ({mode}):**\n\n{content}\n\n")
        
        # Настраиваем теги для ответа модели (обычный шрифт)
        dialog_text.tag_configure('model_response', font=('TkDefaultFont', 9))
        
        # ПРИМЕНЯЕМ ТЕГИ ПОСЛЕ ВСТАВКИ - находим точные позиции
        # Ищем заголовок и применяем к нему тег model_response (обычный шрифт)
        header_pos = dialog_text.search("🤖 **Ответ модели", "1.0", tk.END)
        if header_pos:
            header_end = f"{header_pos}+{len('🤖 **Ответ модели')}c"
            dialog_text.tag_add('model_response', header_pos, header_end)
            self.add_debug(f"Применен тег model_response к заголовку: {header_pos} -> {header_end}")
        
        # Ищем содержимое ответа и применяем к нему тег model_response (обычный шрифт)
        content_pos = dialog_text.search(content[:50], "1.0", tk.END)  # Ищем начало содержимого
        if content_pos:
            content_end = f"{content_pos}+{len(content)}c"
            dialog_text.tag_add('model_response', content_pos, content_end)
            self.add_debug(f"Применен тег model_response к содержимому: {content_pos} -> {content_end}")
        
        # Включаем возможность выделения и копирования
        dialog_text.config(state=tk.NORMAL)
        
        # Привязываем правую кнопку мыши для контекстного меню
        dialog_text.bind("<Button-3>", lambda e: self.show_context_menu(e, dialog_text))
        
        # Добавляем стандартные сочетания клавиш для копирования
        dialog_text.bind("<Control-c>", lambda e: self.copy_selected_text(dialog_text))
        dialog_text.bind("<Control-a>", lambda e: self.select_all_text(dialog_text))
        
        # Фрейм для ввода пользователя
        input_frame = ttk.Frame(dialog_frame)
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Поле ввода
        user_input = ttk.Entry(input_frame, width=60)
        user_input.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        # Кнопка отправки
        send_button = ttk.Button(input_frame, text="Отправить", command=lambda: self.continue_dialog(
            response_window, dialog_text, user_input, send_button, mode, 1
        ))
        send_button.pack(side=tk.RIGHT)
        
        # Кнопка закрытия
        ttk.Button(dialog_frame, text="Закрыть", command=response_window.destroy).pack()
        
        # Привязываем Enter к отправке
        user_input.bind('<Return>', lambda e: self.continue_dialog(
            response_window, dialog_text, user_input, send_button, mode, 1
        ))
        
        # Фокус на поле ввода
        user_input.focus()
    
    def stop_process(self):
        """Останавливает процесс"""
        if self.process and self.is_running:
            self.add_debug("Остановка процесса...")
            
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
            
            self.add_debug("Процесс остановлен")
    
    def search_log(self):
        """Поиск по тексту лога"""
        search_text = self.search_var.get().strip()
        if not search_text:
            return
        
        # Очищаем предыдущие выделения
        self.log_text.tag_remove('search', '1.0', tk.END)
        
        # Настраиваем тег поиска
        self.log_text.tag_configure('search', background='#ffff00')
        
        # Поиск и выделение
        start_pos = '1.0'
        while True:
            pos = self.log_text.search(search_text, start_pos, tk.END, nocase=True)
            if not pos:
                break
            
            end_pos = f"{pos}+{len(search_text)}c"
            self.log_text.tag_add('search', pos, end_pos)
            start_pos = end_pos
        
        # Показываем первое вхождение
        first_pos = self.log_text.search(search_text, '1.0', tk.END, nocase=True)
        if first_pos:
            self.log_text.see(first_pos)
            self.add_debug(f"Найдено вхождение: {search_text}")
        else:
            self.add_debug(f"Поиск не дал результатов: {search_text}")
    
    def show_system_info(self):
        """Показывает системную информацию"""
        try:
            self.add_debug("Сбор системной информации...")
            
            # Создаем новое окно
            info_window = tk.Toplevel(self.root)
            info_window.title("Системная информация")
            info_window.geometry("700x500")
            
            # Создаем виджет для отображения
            info_text = scrolledtext.ScrolledText(info_window, wrap=tk.WORD)
            info_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Собираем информацию
            info_lines = []
            info_lines.append("=== СИСТЕМНАЯ ИНФОРМАЦИЯ ===\n")
            
            # Python информация
            import sys
            info_lines.append(f"Python версия: {sys.version}")
            info_lines.append(f"Python путь: {sys.executable}")
            info_lines.append("")
            
            # Системная информация
            import platform
            info_lines.append(f"ОС: {platform.system()} {platform.release()}")
            info_lines.append(f"Архитектура: {platform.machine()}")
            info_lines.append(f"Процессор: {platform.processor()}")
            info_lines.append("")
            
            # GPU информация (если доступна)
            try:
                import subprocess
                result = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv,noheader,nounits'], 
                                     capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    info_lines.append("=== GPU ИНФОРМАЦИЯ ===")
                    for line in result.stdout.strip().split('\n'):
                        if line.strip():
                            info_lines.append(f"GPU: {line}")
                    info_lines.append("")
            except Exception as e:
                info_lines.append(f"GPU информация недоступна: {e}")
                info_lines.append("")
            
            # CUDA информация
            try:
                import torch
                if torch.cuda.is_available():
                    info_lines.append("=== CUDA ИНФОРМАЦИЯ ===")
                    info_lines.append(f"CUDA доступна: {torch.cuda.is_available()}")
                    info_lines.append(f"CUDA версия: {torch.version.cuda}")
                    info_lines.append(f"Количество GPU: {torch.cuda.device_count()}")
                    for i in range(torch.cuda.device_count()):
                        info_lines.append(f"GPU {i}: {torch.cuda.get_device_name(i)}")
                    info_lines.append("")
                else:
                    info_lines.append("CUDA недоступна")
                    info_lines.append("")
            except ImportError:
                info_lines.append("PyTorch не установлен")
                info_lines.append("")
            
            # Память
            try:
                import psutil
                memory = psutil.virtual_memory()
                info_lines.append("=== ПАМЯТЬ ===")
                info_lines.append(f"Общая RAM: {memory.total // (1024**3)} GB")
                info_lines.append(f"Доступно: {memory.available // (1024**3)} GB")
                info_lines.append(f"Использовано: {memory.percent}%")
                info_lines.append("")
            except ImportError:
                info_lines.append("psutil не установлен для информации о памяти")
                info_lines.append("")
            
            # Вставляем информацию
            info_text.insert(tk.END, '\n'.join(info_lines))
            info_text.config(state=tk.DISABLED)
            
            # Кнопка закрытия
            ttk.Button(info_window, text="Закрыть", command=info_window.destroy).pack(pady=10)
            
            self.add_debug("Системная информация собрана и отображена")
            
        except Exception as e:
            self.add_debug(f"ОШИБКА сбора системной информации: {e}")
            messagebox.showerror("Ошибка", f"Не удалось собрать системную информацию: {e}")
    
    def continue_dialog(self, window, dialog_text, user_input, send_button, mode, message_count):
        """Продолжает диалог с моделью"""
        try:
            # Получаем вопрос пользователя
            user_question = user_input.get().strip()
            if not user_question:
                return
            
            # Очищаем поле ввода
            user_input.delete(0, tk.END)
            
            # Добавляем вопрос в диалог
            dialog_text.config(state=tk.NORMAL)
            dialog_text.insert(tk.END, f"👤 **Вопрос {message_count}:**\n{user_question}\n\n")
            
            # НАСТРАИВАЕМ ТЕГИ ПОСЛЕ ВСТАВКИ - находим точные позиции
            # Настраиваем жирный шрифт для вопроса пользователя
            dialog_text.tag_configure('user_question', font=('TkDefaultFont', 9, 'bold'))
            
            # Ищем заголовок вопроса и применяем к нему тег model_response (обычный шрифт)
            header_pos = dialog_text.search(f"👤 **Вопрос {message_count}:**", "1.0", tk.END)
            if header_pos:
                header_end = f"{header_pos}+{len(f'👤 **Вопрос {message_count}:**')}c"
                dialog_text.tag_add('model_response', header_pos, header_end)
                self.add_debug(f"Применен тег model_response к заголовку вопроса: {header_pos} -> {header_end}")
            
            # Ищем сам вопрос и применяем к нему тег user_question (жирный шрифт)
            question_pos = dialog_text.search(user_question, "1.0", tk.END)
            if question_pos:
                question_end = f"{question_pos}+{len(user_question)}c"
                dialog_text.tag_add('user_question', question_pos, question_end)
                self.add_debug(f"Применен тег user_question к вопросу: {question_pos} -> {question_end}")
            
            dialog_text.config(state=tk.DISABLED)
            dialog_text.see(tk.END)
            
            # Проверяем лимит сообщений
            if message_count >= 5:
                # Достигнут лимит - деактивируем кнопку
                send_button.config(state=tk.DISABLED)
                user_input.config(state=tk.DISABLED)
                
                # Добавляем сообщение о лимите
                dialog_text.config(state=tk.NORMAL)
                dialog_text.insert(tk.END, "⚠️ **Достигнут лимит диалога (5 сообщений). Дальнейший диалог невозможен.**\n")
                dialog_text.config(state=tk.DISABLED)
                dialog_text.see(tk.END)
                
                self.add_debug(f"Достигнут лимит диалога для режима {mode}")
                return
            
            # Отправляем вопрос в API
            self.add_debug(f"Продолжение диалога (сообщение #{message_count + 1}) для режима {mode}")
            
            # Меняем текст кнопки на индикатор ожидания
            original_button_text = send_button.cget("text")
            send_button.config(text="Wait for 6 sec...", state=tk.DISABLED)
            
            # Подготавливаем payload с контекстом диалога
            payload = self.prepare_dialog_payload(mode, user_question, message_count)
            
            # Получаем API ключ
            api_key = self.get_api_key()
            if not api_key:
                # Восстанавливаем кнопку
                send_button.config(text=original_button_text, state=tk.NORMAL)
                dialog_text.config(state=tk.NORMAL)
                dialog_text.insert(tk.END, "❌ **Ошибка: Не указан API ключ Perplexity**\n")
                dialog_text.config(state=tk.DISABLED)
                return
            
            # Вызываем API в отдельном потоке
            api_thread = threading.Thread(target=self._call_dialog_api_async, 
                                       args=(payload, mode, api_key, send_button, original_button_text, dialog_text, message_count, window, user_input),
                                       daemon=True)
            api_thread.start()
            
        except Exception as e:
            self.add_debug(f"ОШИБКА продолжения диалога: {e}")
            
            # Показываем ошибку в диалоге
            dialog_text.config(state=tk.NORMAL)
            dialog_text.insert(tk.END, f"❌ **Ошибка API: {e}**\n")
            dialog_text.config(state=tk.DISABLED)
            dialog_text.see(tk.END)
    
    def prepare_dialog_payload(self, mode, user_question, message_count):
        """Подготавливает payload для продолжения диалога"""
        # Получаем содержимое лога
        log_content = self.log_text.get(1.0, tk.END)
        
        # Создаем JSONL для отправки
        lines = log_content.split('\n')
        log_blocks = []
        
        for i, line in enumerate(lines[:-1]):  # Исключаем пустую строку в конце
            if line.strip():
                # Парсим строку лога
                parts = line.split(' | ', 1)
                if len(parts) == 2:
                    timestamp_part = parts[0]
                    text_part = parts[1]
                    
                    log_blocks.append({
                        'line_no': i + 1,
                        'text': text_part
                    })
        
        # Для диалога используем улучшенную фильтрацию
        if len(log_blocks) > 60:
            # Берем 20 строк из начала (системная информация, характеристики, драйверы)
            first_lines = log_blocks[:20]
            
            # Берем 40 строк из конца (последние события, ошибки, проблемы)
            last_lines = log_blocks[-40:]
            
            # Объединяем начало и конец
            combined_lines = first_lines + last_lines
            
            # Убираем дубликаты, если есть пересечение
            seen_line_nos = set()
            filtered_lines = []
            for block in combined_lines:
                if block['line_no'] not in seen_line_nos:
                    filtered_lines.append(block)
                    seen_line_nos.add(block['line_no'])
            
            log_blocks = filtered_lines
            self.add_debug(f"Диалог: улучшенная фильтрация - {len(first_lines)} первых + {len(last_lines)} последних = {len(log_blocks)} строк")
        
        payload = {
            "metadata": {
                "command": self.path_var.get(),
                "total_lines": len(log_blocks),
                "mode": mode,
                "dialog_message": message_count + 1,
                "is_continuation": True,
                "note": f"Улучшенная фильтрация: 20 первых (система) + 40 последних (события) = {len(log_blocks)} строк"
            },
            "log_blocks": log_blocks,
            "user_request": {
                "mode": mode,
                "question": user_question,
                "context": f"Продолжение диалога, сообщение #{message_count + 1}"
            }
        }
        
        return payload
    
    def _call_api_async(self, payload, mode, api_key, button, original_text):
        """Асинхронно вызывает API и обновляет UI в главном потоке"""
        try:
            # Вызываем API
            response = self.call_perplexity_api(payload, mode, api_key)
            
            # Обновляем UI в главном потоке
            self.root.after(0, self._handle_api_response, response, mode, button, original_text)
            
        except Exception as e:
            # Обрабатываем ошибку в главном потоке
            self.root.after(0, self._handle_api_error, e, button, original_text, mode)
    
    def _call_dialog_api_async(self, payload, mode, api_key, send_button, original_button_text, dialog_text, message_count, window, user_input):
        """Асинхронно вызывает API для диалога и обновляет UI в главном потоке"""
        try:
            # Вызываем API
            response = self.call_perplexity_api(payload, mode, api_key)
            
            # Обновляем UI в главном потоке
            self.root.after(0, self._handle_dialog_api_response, response, mode, send_button, original_button_text, dialog_text, message_count, window, user_input)
            
        except Exception as e:
            # Обрабатываем ошибку в главном потоке
            self.root.after(0, self._handle_dialog_api_error, e, send_button, original_button_text, dialog_text, mode)
    
    def _handle_api_response(self, response, mode, button, original_text):
        """Обрабатывает успешный ответ API в главном потоке"""
        try:
            # Восстанавливаем оригинальный текст кнопки
            button.config(text=original_text, state=tk.NORMAL)
            
            # Отображаем ответ
            self.show_response(response, mode)
            
        except Exception as e:
            self.add_debug(f"ОШИБКА обработки ответа API: {e}")
            # Восстанавливаем кнопку в случае ошибки
            button.config(text=original_text, state=tk.NORMAL)
    
    def _handle_api_error(self, error, button, original_text, mode):
        """Обрабатывает ошибку API в главном потоке"""
        try:
            # Восстанавливаем кнопку
            button.config(text=original_text, state=tk.NORMAL)
            
            # Логируем ошибку
            self.add_debug(f"ОШИБКА отправки в Perplexity: {error}")
            self.add_log(f"❌ Ошибка API: {error}")
            
        except Exception as e:
            self.add_debug(f"ОШИБКА восстановления кнопки: {e}")
    
    def _handle_dialog_api_response(self, response, mode, send_button, original_button_text, dialog_text, message_count, window, user_input):
        """Обрабатывает успешный ответ API в диалоге в главном потоке"""
        try:
            # Восстанавливаем оригинальный текст кнопки
            send_button.config(text=original_button_text, state=tk.NORMAL)
            
            # Получаем ответ
            try:
                content = response['choices'][0]['message']['content']
            except (KeyError, IndexError):
                content = "Ошибка получения ответа от API"
            
            # Добавляем ответ в диалог
            dialog_text.config(state=tk.NORMAL)
            dialog_text.insert(tk.END, f"🤖 **Ответ модели ({mode}):**\n{content}\n\n")
            
            # ПРИМЕНЯЕМ ТЕГИ ПОСЛЕ ВСТАВКИ - находим точные позиции
            # Ищем заголовок ответа и применяем к нему тег model_response (обычный шрифт)
            header_pos = dialog_text.search(f"🤖 **Ответ модели ({mode}):**", "1.0", tk.END)
            if header_pos:
                header_end = f"{header_pos}+{len(f'🤖 **Ответ модели ({mode}):**')}c"
                dialog_text.tag_add('model_response', header_pos, header_end)
                self.add_debug(f"Применен тег model_response к заголовку ответа: {header_pos} -> {header_end}")
            
            # Ищем содержимое ответа и применяем к нему тег model_response (обычный шрифт)
            content_pos = dialog_text.search(content[:50], "1.0", tk.END)  # Ищем начало содержимого
            if content_pos:
                content_end = f"{content_pos}+{len(content)}c"
                dialog_text.tag_add('model_response', content_pos, content_end)
                self.add_debug(f"Применен тег model_response к содержимому ответа: {content_pos} -> {content_end}")
            
            dialog_text.see(tk.END)
            
            # Обновляем счетчик сообщений
            new_count = message_count + 1
            
            # Проверяем, не достигли ли лимита
            if new_count >= 5:
                send_button.config(state=tk.DISABLED)
                user_input.config(state=tk.DISABLED)
                
                dialog_text.config(state=tk.NORMAL)
                dialog_text.insert(tk.END, "⚠️ **Достигнут лимит диалога (5 сообщений). Дальнейший диалог невозможен.**\n")
                dialog_text.config(state=tk.DISABLED)
                dialog_text.see(tk.END)
            
            # Обновляем команду кнопки для следующего сообщения
            send_button.config(command=lambda: self.continue_dialog(
                window, dialog_text, user_input, send_button, mode, new_count
            ))
            
            # Привязываем Enter для следующего сообщения
            user_input.bind('<Return>', lambda e: self.continue_dialog(
                window, dialog_text, user_input, send_button, mode, new_count
            ))
            
            # Фокус на поле ввода
            user_input.focus()
            
        except Exception as e:
            self.add_debug(f"ОШИБКА обработки ответа API в диалоге: {e}")
            # Восстанавливаем кнопку в случае ошибки
            send_button.config(text=original_button_text, state=tk.NORMAL)
    
    def _handle_dialog_api_error(self, error, send_button, original_button_text, dialog_text, mode):
        """Обрабатывает ошибку API в диалоге в главном потоке"""
        try:
            # Восстанавливаем кнопку
            send_button.config(text=original_button_text, state=tk.NORMAL)
            
            # Показываем ошибку в диалоге
            dialog_text.config(state=tk.NORMAL)
            dialog_text.insert(tk.END, f"❌ **Ошибка API: {error}**\n")
            dialog_text.config(state=tk.DISABLED)
            dialog_text.see(tk.END)
            
            # Логируем ошибку
            self.add_debug(f"ОШИБКА отправки в Perplexity в диалоге: {error}")
            
        except Exception as e:
            self.add_debug(f"ОШИБКА восстановления кнопки в диалоге: {e}")
    
    def show_context_menu(self, event, text_widget):
        """Показывает контекстное меню для копирования текста"""
        try:
            # Создаем контекстное меню
            context_menu = tk.Menu(self.root, tearoff=0)
            context_menu.add_command(label="Копировать", command=lambda: self.copy_selected_text(text_widget))
            context_menu.add_command(label="Копировать всё", command=lambda: self.copy_all_text(text_widget))
            
            # Показываем меню в позиции курсора
            context_menu.tk_popup(event.x_root, event.y_root)
            
        except Exception as e:
            self.add_debug(f"ОШИБКА контекстного меню: {e}")
    
    def copy_selected_text(self, text_widget):
        """Копирует выделенный текст в буфер обмена"""
        try:
            selected_text = text_widget.get(tk.SEL_FIRST, tk.SEL_LAST)
            if selected_text:
                self.root.clipboard_clear()
                self.root.clipboard_append(selected_text)
                self.add_debug(f"Скопировано в буфер: {len(selected_text)} символов")
        except tk.TclError:
            # Нет выделенного текста
            self.add_debug("Нет выделенного текста для копирования")
        except Exception as e:
            self.add_debug(f"ОШИБКА копирования: {e}")
    
    def copy_all_text(self, text_widget):
        """Копирует весь текст в буфер обмена"""
        try:
            all_text = text_widget.get(1.0, tk.END)
            if all_text.strip():
                self.root.clipboard_clear()
                self.root.clipboard_append(all_text)
                self.add_debug(f"Скопировано всё в буфер: {len(all_text)} символов")
        except Exception as e:
            self.add_debug(f"ОШИБКА копирования всего текста: {e}")
    
    def select_all_text(self, text_widget):
        """Выделяет весь текст в виджете"""
        try:
            text_widget.tag_add(tk.SEL, "1.0", tk.END)
            text_widget.mark_set(tk.INSERT, "1.0")
            text_widget.see(tk.INSERT)
            self.add_debug("Весь текст выделен")
        except Exception as e:
            self.add_debug(f"ОШИБКА выделения всего текста: {e}")

def main():
    root = tk.Tk()
    app = DebugLogger(root)
    root.mainloop()

if __name__ == "__main__":
    main() 