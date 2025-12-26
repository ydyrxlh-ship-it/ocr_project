# src/processors/formula_processor.py
import re
from typing import List, Tuple, Dict

class FormulaProcessor:
    def __init__(self, llm_client=None):
        self.llm_client = llm_client

    def validate_formula(self, formula_text: str) -> Tuple[bool, List[str]]:
        formula = formula_text.strip()
        
        # 1. 噪音彻底过滤
        clean_content = re.sub(r'[\s\$\.\,\:\;\!\?\(\)\[\]\{\}\\\-\+\=\/\*]', '', formula)
        if len(content_chars := clean_content) == 0:
            return False, ["SKIP_EMPTY"]

        errors = []
        # 2. 语法完整性检查
        if formula.count('$') % 2 != 0: errors.append("符号不闭合")
        if formula.count('{') != formula.count('}'): errors.append("花括号不匹配")
        
        # 3. 【新增】OCR 疑似错误嗅探：公式里不该有中文标点或逻辑断层
        if re.search(r'[\u4e00-\u9fa5]。|？|！|…', formula):
            errors.append("包含非法中文标点")
        
        # 如果公式很长但没有任何数学符号（^, _, \, +），也可能是识别错了
        if len(formula) > 10 and not re.search(r'[\^_\\\{\}\+\-\=\/\*]', formula):
            errors.append("疑似纯文本误报为公式")

        return len(errors) == 0, errors

    def extract_formulas_from_markdown(self, markdown_text: str) -> List[Tuple[str, int, int]]:
        formulas = []
        # 增强版正则：兼容换行、空格和多种定界符
        patterns = [
            r'\$\$[\s\S]*?\$\$',       # 块公式
            r'\$(?!\s)[^$\n]+(?<!\s)\$', # 行内公式 (不允许 $ 紧跟空格)
            r'\\\[[\s\S]*?\\\]',       # LaTeX 块
            r'\\\(.*?\\\)'             # LaTeX 行内
        ]
        for pattern in patterns:
            for match in re.finditer(pattern, markdown_text):
                formulas.append((match.group(), match.start(), match.end()))
        return formulas


    def process_markdown_formulas(self, markdown_text: str, page_num: int = 1) -> Tuple[str, List[Dict]]:
        found_formulas = self.extract_formulas_from_markdown(markdown_text)
        corrections = []
        
        if not found_formulas:
            return markdown_text, corrections

        # --- 诊断打印 ---
        print(f"\n📝 [诊断] 第 {page_num} 页公式详情:")
        # ----------------
        
        found_formulas.sort(key=lambda x: x[1], reverse=True)
        result_text = markdown_text
        
        for formula_text, start, end in found_formulas:
            is_valid, errors = self.validate_formula(formula_text)
            
            # 诊断：打印每一个抓到的公式及其校验结果
            status_tag = "VALID" if is_valid else f"INVALID ({errors})"
            print(f"   内容: {formula_text[:100]:<50} | 状态: {status_tag}")
            
            if "SKIP_EMPTY" in errors:
                continue
                
            # 如果校验不通过，或者你希望强制所有公式都过一遍 LLM（测试用）
            # 可以把 if not is_valid 改成 if True 
            if not is_valid:
                context = result_text[max(0, start-100):min(len(result_text), end+100)]
                try:
                    corrected = self.llm_client.correct_with_llm(
                        problematic_content=formula_text,
                        content_type="formula",
                        context=context
                    )
                    if corrected and corrected != formula_text:
                        result_text = result_text[:start] + corrected + result_text[end:]
                        corrections.append({'original': formula_text, 'corrected': corrected, 'page': page_num})
                        print(f"      ✨ 已修正 -> {corrected[:50]}")
                except Exception as e:
                    print(f"      ❌ 修正请求失败: {e}")
        
        return result_text, corrections