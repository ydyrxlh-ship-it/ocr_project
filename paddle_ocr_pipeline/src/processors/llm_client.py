# src/processors/llm_client.py
import requests
import json

class OllamaClient:
    def __init__(self, base_url=None):
        if base_url:
            self.base_url = base_url
        else:
            # 自动检测可用的Ollama地址
            self.base_url = "http://172.19.160.1:11434"
        print(f"🔗 使用Ollama地址: {self.base_url}")
    
    # ========== 关键修复：添加correct_with_llm方法 ==========
    def correct_with_llm(self, problematic_content: str, content_type: str, 
                        context: str = None, model: str = "qwen2.5:7b-instruct-q4_K_M") -> str:
        """
        通用的LLM修正方法（支持公式和表格）
        
        参数:
            problematic_content: 有问题的内容
            content_type: "formula" 或 "table"
            context: 上下文信息
            model: 使用的模型
        
        返回: 修正后的内容
        """
        # 构建提示词
        if content_type == "formula":
            system_prompt = "你是一个LaTeX数学公式专家，擅长修正OCR识别错误的数学公式。请仔细分析提供的公式，修正所有语法错误，确保公式格式正确、可编译。只返回修正后的LaTeX公式，不要包含任何解释、注释或额外的文本。"
            
            user_prompt = f"""请修正以下可能识别有误的LaTeX数学公式：

原始公式：
{problematic_content}

text

上下文（周围的文本，有助于理解）：
{context[:200] if context else '无上下文'}


请直接输出修正后的完整LaTeX公式："""
        
        elif content_type == "table":
            system_prompt = "你是一个HTML表格专家，擅长修正OCR识别后残缺或格式错误的HTML表格。请只返回修正后的完整HTML表格代码，不要包含任何解释。"
            
            user_prompt = f"""请修正以下识别不全的HTML表格，确保表格结构完整、行列对齐：

上下文：
{context[:500] if context else '无'}

有问题的表格HTML：
```html
{problematic_content}
请直接输出修正后的完整HTML表格："""

        else:
            raise ValueError(f"不支持的内容类型: {content_type}")
        
        # 调用Ollama API
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False,
            "options": {"temperature": 0.1}
        }
        
        try:
            resp = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=120)
            resp.raise_for_status()
            result = resp.json()
            corrected = result['message']['content'].strip()
            
            # 清理可能的markdown代码块标记
            corrected = corrected.replace('```latex', '').replace('```html', '').replace('```', '').strip()
            return corrected
            
        except Exception as e:
            raise Exception(f"LLM修正请求失败: {e}")