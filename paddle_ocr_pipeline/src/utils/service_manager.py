# src/utils/service_manager.py
import subprocess
import time
import socket
import requests
from pathlib import Path

class ServiceManager:
    def __init__(self):
        # 这里的 IP 需要根据你的实际情况区分
        # PaddleOCR 和 vLLM 在 WSL2 内部，用 127.0.0.1
        # Ollama 在 Windows 宿主机，用 172.19.160.1
        self.services = {
            "PaddleOCR-VL (10800)": {
                "ip": "127.0.0.1",
                "port": 10800,
                "cmd": "paddlex --serve --pipeline /home/lh/ocr_project/PaddleOCR-VL-fixed.yaml --port 10800",
                "is_local": True  # 标记是否在 WSL2 内部
            },
            "vLLM-Server (8118)": {
                "ip": "127.0.0.1",
                "port": 8118,
                "cmd": "paddlex_genai_server --model_name PaddleOCR-VL-0.9B --backend vllm --port 8118",
                "is_local": True
            },
            "Ollama (11434)": {
                "ip": "172.19.160.1", 
                "port": 11434,
                "cmd": None, # 宿主机服务，脚本无法自动启动
                "is_local": False
            }
        }

    def check_port(self, ip, port):
        """检查指定 IP 的端口是否开放"""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            return s.connect_ex((ip, port)) == 0

    def ensure_services(self):
        print("\n" + "="*40)
        print("🔍 系统环境自检程序启动...")
        all_ready = True
        
        for name, info in self.services.items():
            ip = info['ip']
            port = info['port']
            
            if not self.check_port(ip, port):
                if info['is_local'] and info['cmd']:
                    print(f"⚠️  {name} (WSL2) 未运行，尝试启动...")
                    subprocess.Popen(
                        info['cmd'].split(),
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL
                    )
                    # 等待启动
                    for _ in range(15):
                        time.sleep(2)
                        if self.check_port(ip, port):
                            print(f"   ✅ {name} 启动成功！")
                            break
                    else:
                        print(f"   ❌ {name} 启动超时。")
                        all_ready = False
                else:
                    # 对于非本地服务（Windows 上的 Ollama）
                    print(f"❌ {name} (Windows宿主机 {ip}:{port}) 未连接！")
                    print(f"   👉 请确保 Windows 上的 Ollama 已启动且允许远程连接。")
                    all_ready = False
            else:
                print(f"✅ {name} ({ip}:{port}) 状态正常")
        
        print("="*40 + "\n")
        return all_ready