import base64
import requests
import json
from pathlib import Path
import time

class OCRServiceClient:
    def __init__(self, service_url: str):
        self.service_url = service_url
        self.session = requests.Session()
        self.session.timeout = 60
    
    def ocr_image(self, image_path: Path, use_layout=True, use_doc_preprocess=False):
        """
        调用OCR服务识别图片
        
        返回: 完整的OCR响应JSON
        """
        print(f"   读取图片: {image_path}")
        
        # 读取并编码图片
        with open(image_path, 'rb') as f:
            image_data = f.read()
        
        if len(image_data) == 0:
            raise ValueError("图片文件为空")
        
        img_b64 = base64.b64encode(image_data).decode('utf-8')
        print(f"   图片大小: {len(image_data) / 1024:.1f} KB")
        print(f"   Base64长度: {len(img_b64)} 字符")
        
        # 构建请求
        payload = {
            "file": img_b64,
            "fileType": 1,  # 1表示图片
            "useLayoutDetection": use_layout,
            "useDocOrientationClassify": use_doc_preprocess,
            "useDocUnwarping": use_doc_preprocess
        }
        
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        # 发送请求
        print(f"   发送请求到: {self.service_url}")
        print(f"   请求参数: use_layout={use_layout}, use_doc_preprocess={use_doc_preprocess}")
        
        try:
            response = self.session.post(
                self.service_url,
                headers=headers,
                data=json.dumps(payload),
                timeout=60
            )
            
            print(f"   响应状态码: {response.status_code}")
            
            # 尝试解析JSON响应
            try:
                result = response.json()
                return result
            except json.JSONDecodeError:
                print(f"   ⚠️ 响应不是有效的JSON")
                print(f"   响应内容前500字符: {response.text[:500]}")
                return {"error": "Invalid JSON response", "raw_text": response.text[:1000]}
                
        except requests.exceptions.Timeout:
            raise Exception("OCR服务请求超时（60秒）")
        except requests.exceptions.ConnectionError:
            raise Exception(f"无法连接到OCR服务: {self.service_url}")
        except Exception as e:
            raise Exception(f"OCR请求失败: {e}")