# test_llm_brain.py
from paddle_ocr_pipeline.src.processors.llm_client import OllamaClient

def test_llm():
    # 使用你验证成功的地址
    client = OllamaClient("http://172.19.160.1:11434")
    model = "qwen2.5:7b-instruct-q4_K_M"
    
    test_cases = [
        {"type": "formula", "content": "E = mc^2", "context": "物理学公式"},
        {"type": "formula", "content": "a^2 + b^2 = c^2", "context": "勾股定理"},
        {"type": "table", "content": "<table><tr><td>姓名</td><td>年龄</td></tr></table>", "context": "人员名单"}
    ]
    
    print(f"开始测试模型: {model}")
    for case in test_cases:
        print(f"\n测试类型: {case['type']} | 输入: {case['content']}")
        try:
            res = client.correct_with_llm(case['content'], case['type'], case['context'], model)
            print(f"✅ LLM 返回: {res}")
        except Exception as e:
            print(f"❌ 失败: {e}")

if __name__ == "__main__":
    test_llm()