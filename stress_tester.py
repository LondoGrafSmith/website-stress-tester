#!/usr/bin/env python3
"""
СТРЕСС-ТЕСТЕР САЙТОВ v1.0
ТОЛЬКО ДЛЯ СОБСТВЕННЫХ СЕРВЕРОВ
Измеряет: время ответа, ошибки, RPS, задержки
"""

import threading
import time
import requests
import statistics
import json
import sys
from datetime import datetime
from urllib.parse import urlparse
import argparse

# ========== КЛАСС СТРЕСС-ТЕСТЕРА ==========
class StressTester:
    def __init__(self, url, threads=10, duration=30, method='GET', verbose=False):
        self.url = url
        self.threads = threads
        self.duration = duration
        self.method = method.upper()
        self.verbose = verbose
        
        self.results = {
            'total_requests': 0,
            'successful': 0,
            'failed': 0,
            'response_times': [],
            'status_codes': {},
            'errors': [],
            'start_time': None,
            'end_time': None
        }
        
        self.lock = threading.Lock()
        self.running = True
        
        # Заголовки для имитации реального браузера
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'ru-RU,ru;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        }
    
    def validate_url(self):
        """Проверка URL"""
        try:
            parsed = urlparse(self.url)
            if not parsed.scheme:
                self.url = 'http://' + self.url
            return True
        except:
            return False
    
    def send_request(self, request_id):
        """Отправка одного запроса с замером времени"""
        try:
            start = time.time()
            
            if self.method == 'GET':
                response = requests.get(
                    self.url, 
                    headers=self.headers, 
                    timeout=10,
                    allow_redirects=True
                )
            elif self.method == 'POST':
                response = requests.post(
                    self.url,
                    headers=self.headers,
                    timeout=10,
                    data={'test': 'data'}
                )
            elif self.method == 'HEAD':
                response = requests.head(self.url, headers=self.headers, timeout=10)
            else:
                response = requests.request(self.method, self.url, headers=self.headers, timeout=10)
            
            end = time.time()
            response_time = (end - start) * 1000  # в миллисекундах
            
            with self.lock:
                self.results['total_requests'] += 1
                self.results['response_times'].append(response_time)
                
                if response.status_code < 400:
                    self.results['successful'] += 1
                else:
                    self.results['failed'] += 1
                
                status_key = str(response.status_code)
                self.results['status_codes'][status_key] = self.results['status_codes'].get(status_key, 0) + 1
                
                if self.verbose and response_time > 1000:
                    print(f"  [#{request_id}] {response_time:.0f}ms - {response.status_code}")
            
            return response_time, response.status_code
            
        except requests.exceptions.Timeout:
            with self.lock:
                self.results['total_requests'] += 1
                self.results['failed'] += 1
                self.results['errors'].append(f"Timeout")
            return None, 408
            
        except requests.exceptions.ConnectionError:
            with self.lock:
                self.results['total_requests'] += 1
                self.results['failed'] += 1
                self.results['errors'].append("ConnectionError")
            return None, 0
            
        except Exception as e:
            with self.lock:
                self.results['total_requests'] += 1
                self.results['failed'] += 1
                self.results['errors'].append(str(e)[:50])
            return None, 0
    
    def worker(self, thread_id):
        """Рабочий поток"""
        request_counter = 0
        while self.running:
            request_counter += 1
            self.send_request(f"T{thread_id}-R{request_counter}")
    
    def progress_monitor(self):
        """Монитор прогресса в реальном времени"""
        start = time.time()
        last_requests = 0
        
        while self.running:
            time.sleep(2)
            elapsed = time.time() - start
            if elapsed >= self.duration:
                break
            
            with self.lock:
                current_req = self.results['total_requests']
                rps = current_req / elapsed if elapsed > 0 else 0
                success_rate = (self.results['successful'] / current_req * 100) if current_req > 0 else 0
            
            progress = min(100, int(elapsed / self.duration * 100))
            bar = '█' * (progress // 2) + '░' * (50 - progress // 2)
            print(f"\r[{bar}] {progress}% | Запросов: {current_req} | RPS: {rps:.1f} | Успех: {success_rate:.0f}%", end='')
    
    def run(self):
        """Запуск стресс-теста"""
        print("\n" + "="*60)
        print("СТРЕСС-ТЕСТЕР САЙТОВ (LEGIT TOOL)")
        print("="*60)
        
        if not self.validate_url():
            print("[ОШИБКА] Неверный URL")
            return False
        
        print(f"\n[ЦЕЛЬ] {self.url}")
        print(f"[МЕТОД] {self.method}")
        print(f"[ПОТОКОВ] {self.threads}")
        print(f"[ДЛИТЕЛЬНОСТЬ] {self.duration} сек")
        print("\nПредупреждение: Используйте ТОЛЬКО для своих серверов!")
        
        confirm = input("\nПродолжить? (да/нет): ").lower()
        if confirm != 'да' and confirm != 'yes' and confirm != 'y':
            print("Отменено.")
            return False
        
        print("\n[ЗАПУСК] Тест начался...")
        print("-" * 50)
        
        self.results['start_time'] = datetime.now()
        
        # Запускаем потоки
        threads = []
        for i in range(self.threads):
            t = threading.Thread(target=self.worker, args=(i+1,))
            t.daemon = True
            t.start()
            threads.append(t)
        
        # Запускаем монитор прогресса
        monitor_thread = threading.Thread(target=self.progress_monitor)
        monitor_thread.daemon = True
        monitor_thread.start()
        
        # Ждём указанное время
        time.sleep(self.duration)
        self.running = False
        
        # Ждём завершения всех потоков
        for t in threads:
            t.join(timeout=1)
        
        self.results['end_time'] = datetime.now()
        
        print("\n\n[ГОТОВО] Тест завершён!")
        self.print_results()
        self.save_results()
        
        return True
    
    def print_results(self):
        """Вывод результатов"""
        total = self.results['total_requests']
        successful = self.results['successful']
        failed = self.results['failed']
        
        duration_seconds = (self.results['end_time'] - self.results['start_time']).total_seconds()
        rps = total / duration_seconds if duration_seconds > 0 else 0
        success_rate = (successful / total * 100) if total > 0 else 0
        
        print("\n" + "="*60)
        print("РЕЗУЛЬТАТЫ СТРЕСС-ТЕСТА")
        print("="*60)
        
        print(f"\n📊 ОБЩАЯ СТАТИСТИКА:")
        print(f"   • Всего запросов: {total}")
        print(f"   • Успешных: {successful} ({success_rate:.1f}%)")
        print(f"   • Ошибок: {failed} ({100-success_rate:.1f}%)")
        print(f"   • Длительность: {duration_seconds:.1f} сек")
        print(f"   • RPS: {rps:.2f} запросов/сек")
        
        if self.results['response_times']:
            print(f"\n⏱️ ЗАДЕРЖКИ (мс):")
            print(f"   • Минимум: {min(self.results['response_times']):.0f} мс")
            print(f"   • Максимум: {max(self.results['response_times']):.0f} мс")
            print(f"   • Среднее: {statistics.mean(self.results['response_times']):.0f} мс")
            print(f"   • Медиана: {statistics.median(self.results['response_times']):.0f} мс")
            if len(self.results['response_times']) > 1:
                print(f"   • 95-й перцентиль: {statistics.quantiles(self.results['response_times'], n=20)[18]:.0f} мс")
        
        if self.results['status_codes']:
            print(f"\n🌐 КОДЫ ОТВЕТА:")
            for code, count in sorted(self.results['status_codes'].items()):
                print(f"   • {code}: {count} раз ({count/total*100:.1f}%)")
        
        if self.results['errors']:
            error_counts = {}
            for err in self.results['errors'][:20]:
                error_counts[err] = error_counts.get(err, 0) + 1
            print(f"\n⚠️ ЧАСТЫЕ ОШИБКИ:")
            for err, count in error_counts.items():
                print(f"   • {err}: {count} раз")
        
        # Оценка устойчивости
        print(f"\n📈 ОЦЕНКА УСТОЙЧИВОСТИ:")
        if success_rate > 99:
            print("   ✅ Отлично! Сервер выдерживает нагрузку.")
        elif success_rate > 95:
            print("   ⚠️ Хорошо, но есть потери. Проверьте логи.")
        elif success_rate > 80:
            print("   🔴 Сервер перегружен. Снизьте нагрузку или масштабируйтесь.")
        else:
            print("   💀 Сервер не справляется! Нужно срочное улучшение.")
        
        print("="*60)
    
    def save_results(self):
        """Сохранение результатов в файл"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"stress_test_{timestamp}.json"
        
        # Подготовка данных для сохранения
        save_data = {
            'url': self.url,
            'method': self.method,
            'threads': self.threads,
            'duration': self.duration,
            'timestamp': self.results['start_time'].isoformat(),
            'total_requests': self.results['total_requests'],
            'successful': self.results['successful'],
            'failed': self.results['failed'],
            'rps': self.results['total_requests'] / (self.results['end_time'] - self.results['start_time']).total_seconds(),
            'response_times': {
                'min': min(self.results['response_times']) if self.results['response_times'] else 0,
                'max': max(self.results['response_times']) if self.results['response_times'] else 0,
                'avg': statistics.mean(self.results['response_times']) if self.results['response_times'] else 0,
                'median': statistics.median(self.results['response_times']) if self.results['response_times'] else 0
            },
            'status_codes': self.results['status_codes']
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n📁 Результаты сохранены в файл: {filename}")


# ========== РАСШИРЕННЫЙ ТЕСТ ==========
class AdvancedTester(StressTester):
    """Расширенный тестер с разными типами нагрузки"""
    
    def test_with_ramp_up(self):
        """Тест с постепенным увеличением нагрузки"""
        print("\n🔄 ТЕСТ ПОСТЕПЕННОЙ НАГРУЗКИ (Ramp-Up)")
        print("-" * 40)
        
        threads_list = [1, 5, 10, 20, 50, 100]
        results_by_threads = {}
        
        for thread_count in threads_list:
            print(f"\n→ Тест с {thread_count} потоками...")
            self.threads = thread_count
            self.results = {
                'total_requests': 0,
                'successful': 0,
                'failed': 0,
                'response_times': [],
                'status_codes': {},
                'errors': []
            }
            
            self.running = True
            threads = []
            for i in range(thread_count):
                t = threading.Thread(target=self.worker, args=(i+1,))
                t.daemon = True
                t.start()
                threads.append(t)
            
            time.sleep(self.duration)
            self.running = False
            
            for t in threads:
                t.join(timeout=1)
            
            success_rate = (self.results['successful'] / self.results['total_requests'] * 100) if self.results['total_requests'] > 0 else 0
            avg_time = statistics.mean(self.results['response_times']) if self.results['response_times'] else 0
            
            results_by_threads[thread_count] = {
                'total': self.results['total_requests'],
                'success_rate': success_rate,
                'avg_response_ms': avg_time,
                'rps': self.results['total_requests'] / self.duration
            }
            
            print(f"   RPS: {results_by_threads[thread_count]['rps']:.1f} | Успех: {success_rate:.1f}% | Среднее: {avg_time:.0f}мс")
        
        print("\n📊 ИТОГОВАЯ ТАБЛИЦА:")
        print("-" * 60)
        print("Потоков | RPS    | Успех% | Средн.мс")
        print("-" * 60)
        for tc, data in results_by_threads.items():
            print(f"{tc:6} | {data['rps']:6.1f} | {data['success_rate']:6.1f} | {data['avg_response_ms']:7.0f}")
        
        return results_by_threads


# ========== ЗАПУСК ==========
def main():
    parser = argparse.ArgumentParser(description='Стресс-тестер сайтов (только для своих серверов)')
    parser.add_argument('url', nargs='?', help='URL сайта для тестирования')
    parser.add_argument('-t', '--threads', type=int, default=20, help='Количество потоков (по умолчанию 20)')
    parser.add_argument('-d', '--duration', type=int, default=30, help='Длительность в секундах (по умолчанию 30)')
    parser.add_argument('-m', '--method', default='GET', choices=['GET', 'POST', 'HEAD'], help='HTTP метод')
    parser.add_argument('-v', '--verbose', action='store_true', help='Подробный вывод')
    parser.add_argument('-a', '--advanced', action='store_true', help='Расширенный тест с ramp-up')
    
    args = parser.parse_args()
    
    if not args.url:
        print("\n=== СТРЕСС-ТЕСТЕР САЙТОВ ===")
        print("\nИспользование:")
        print("  python stress_tester.py https://ваш-сайт.com -t 50 -d 60")
        print("\nПримеры:")
        print("  python stress_tester.py http://localhost:8080 -t 10 -d 30")
        print("  python stress_tester.py https://ваш-сайт.ru -t 100 -d 60 -v")
        print("  python stress_tester.py https://ваш-сайт.com -a  # расширенный тест")
        print("\n⚠️  ВНИМАНИЕ: Используйте ТОЛЬКО для своих серверов!")
        print("    Атака на чужие сайты = уголовное преступление.\n")
        sys.exit(0)
    
    if args.advanced:
        tester = AdvancedTester(args.url, args.threads, args.duration, args.method, args.verbose)
        tester.test_with_ramp_up()
    else:
        tester = StressTester(args.url, args.threads, args.duration, args.method, args.verbose)
        tester.run()

if __name__ == "__main__":
    main()