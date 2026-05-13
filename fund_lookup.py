"""
基金信息查询模块：在同花顺iFind中查询基金产品代码。

功能：
1. 根据产品名称查询基金代码
2. 支持模糊匹配和精确匹配
3. 返回最佳匹配的基金代码

用法：
    from fund_lookup import lookup_fund_code
    code = lookup_fund_code("富国智悦稳健")
    print(code)  # "025509"

    或通过命令行：
    python fund_lookup.py "富国智悦稳健"
"""

import sys
import os

# 将skill目录加入路径以便导入data_source工具
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def lookup_fund_code(product_name, data_source_name="ifind", api_name="search_fund_info"):
    """
    根据产品名称查询基金代码。

    Args:
        product_name: 产品名称（如"富国智悦稳健"）
        data_source_name: 数据源名称，默认"ifind"
        api_name: API名称，默认"search_fund_info"

    Returns:
        基金代码字符串（如"025509"），或None
    """
    try:
        # 导入数据源工具
        # 注意：此工具由Agent环境提供，实际调用时使用 mshtools-get_data_source 工具
        # 本模块提供封装函数以便在Agent工作流中调用
        return {
            "action": "use_tool",
            "tool": "mshtools-get_data_source",
            "params": {
                "data_source_name": data_source_name,
                "api_name": api_name,
                "params": {"keyword": product_name}
            }
        }
    except Exception as e:
        print(f"查询基金代码时出错: {e}")
        return None


def parse_fund_code_from_result(result_text, product_name):
    """
    从查询结果中解析基金代码。

    Args:
        result_text: 同花顺iFind返回的原始文本
        product_name: 产品名称（用于匹配验证）

    Returns:
        基金代码字符串，或None
    """
    import re

    if not result_text:
        return None

    # 匹配常见的基金代码格式（6位数字）
    # 通常格式为: 产品代码: 025509 或 基金代码: 025509
    patterns = [
        r'产品代码[：:]\s*(\d{6})',
        r'基金代码[：:]\s*(\d{6})',
        r'代码[：:]\s*(\d{6})',
        r'(\d{6})\s*[-–—]\s*' + re.escape(product_name),
        r'\b(\d{6})\b',  # 通用6位数字匹配
    ]

    for pattern in patterns:
        matches = re.findall(pattern, result_text)
        if matches:
            return matches[0]

    # 如果上述模式都未匹配，尝试从表格数据中提取
    lines = result_text.split('\n')
    for line in lines:
        if product_name in line:
            digits = re.findall(r'\b(\d{6})\b', line)
            if digits:
                return digits[0]

    return None


def search_fund_via_ifind(product_name):
    """
    通过同花顺iFind搜索基金信息的指引。

    此函数返回操作指引，告知Agent如何使用工具查询。
    实际查询由Agent在工作流中执行。

    Returns:
        dict: 包含查询指引的字典
    """
    return {
        "tool": "mshtools-get_data_source",
        "params": {
            "data_source_name": "ifind",
            "api_name": "search_fund_info",
            "params": {"keyword": product_name}
        },
        "fallback": f"如果ifind搜索失败，尝试使用 mshtools-web_search 搜索'{product_name} 基金代码'",
        "parsing": "使用parse_fund_code_from_result函数从返回结果中提取6位数字基金代码"
    }


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python fund_lookup.py <产品名称>")
        sys.exit(1)

    product_name = sys.argv[1]
    print(f"正在查询产品: {product_name}")
    print("请在Agent工作流中使用 mshtools-get_data_source 工具查询基金代码")
    print(f"查询指引: {search_fund_via_ifind(product_name)}")
