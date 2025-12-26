# src/utils/monitor.py
import requests
import socket
import time

class ServiceMonitor:
    def __init__(self):
        self.services = {
            "PaddleOCR-Pipeline": {"port": 10800, "url": "http://127.0.0.1:10800/layout-parsing"},
            "VLM-vLLM": {"port": 8118, "url": "http://127.0.0.1:8118/v1/models"},
            "Ollama-LLM": {"port": 11434, "url": "http://172.19.160.1:11434/api/tags"}
        }

    def check_port(self, port):
        """检查端口是否开放"""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            return s.connect_ex(('127.0.0.1', port)) == 0

    def check_http(self, name, url):
        """检查HTTP服务是否响应"""
        try:
            # 某些服务不支持GET，我们只看它是否能连接
            response = requests.get(url, timeout=3)
            return True
        except requests.exceptions.RequestException:
            # 即使返回 405 (Method Not Allowed) 也说明服务是活着的
            try:
                response = requests.head(url, timeout=3)
                return True
            except:
                return False

    def self_check(self):
        print("\n" + "="*40)
        print("🔍 系统服务自检中...")
        all_ok = True
        for name, info in self.services.items():
            port_ok = self.check_port(info['port'])
            http_ok = self.check_http(name, info['url'])
            
            status = "✅ 正常" if (port_ok or http_ok) else "❌ 异常"
            print(f"- {name:<20} (端口:{info['port']}): {status}")
            if status == "❌ 异常":
                all_ok = False
        
        if all_ok:
            print("🚀 所有核心服务已就绪！")
        else:
            print("⚠️ 部分服务未启动，请检查后台进程。")
        print("="*40 + "\n")
        return all_ok

if __name__ == "__main__":
    ServiceMonitor().self_check()