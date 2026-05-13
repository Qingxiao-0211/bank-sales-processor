"""
Excel生成模块：将提取的销量数据填充到银行模板中。

功能：
1. 根据银行名称选择对应模板
2. 填充产品代码和销售起始日期
3. 按分行匹配并填充累计销量数据
4. 生成标准命名格式的Excel文件

用法：
    python excel_generator.py --bank <银行名> --product-code <代码> \\
        --start-date <日期> --data <json文件> --output-dir <目录>

    或作为模块导入：
    from excel_generator import generate_sales_excel
    generate_sales_excel(bank_name, product_info, output_dir)
"""

import argparse
import json
import os
import shutil
from copy import copy

import openpyxl
from openpyxl.utils import get_column_letter


# 模板文件查找映射
TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'templates')

BANK_TEMPLATE_MAP = {
    "工商银行": "工商银行-002-同业产品数据分行销量上传模板",
    "农业银行": "农业银行-003-同业产品数据分行销量上传模板",
    "中国银行": "中国银行-004-同业产品数据分行销量上传模板",
    "建设银行": "建设银行-005-同业产品数据分行销量上传模板",
    "招商银行": "招商银行-007-同业产品数据分行销量上传模板",
}

BANK_CODE_MAP = {
    "工商银行": "002",
    "农业银行": "003",
    "中国银行": "004",
    "建设银行": "005",
    "招商银行": "007",
}

# 银行简称映射（用于文件名）
BANK_SHORT_NAME_MAP = {
    "工商银行": "工行",
    "农业银行": "农行",
    "中国银行": "中行",
    "建设银行": "建行",
    "招商银行": "招行",
}


def find_template_file(bank_name):
    """根据银行名称查找对应的模板Excel文件。"""
    prefix = BANK_TEMPLATE_MAP.get(bank_name)
    if not prefix:
        raise ValueError(f"不支持的银行: {bank_name}。支持的银行: {list(BANK_TEMPLATE_MAP.keys())}")

    template_dir = TEMPLATE_DIR if os.path.exists(TEMPLATE_DIR) else os.path.join(os.getcwd(), 'templates')

    for filename in os.listdir(template_dir):
        if filename.startswith(prefix) and filename.endswith('.xlsx'):
            return os.path.join(template_dir, filename)

    raise FileNotFoundError(f"未找到{bank_name}的模板文件 (前缀: {prefix})")


def generate_filename(product_name, product_code, start_date, end_date, bank_name):
    """
    生成标准格式的文件名。

    格式: 销量-{产品代码}-{产品名称}-{起始日}-{截止日}-{银行}{年月}排期中.xlsx

    示例: 销量-025509-富国智悦稳健-20260301-20260331-在建行202603排期中.xlsx
    """
    # 清理产品名称中的特殊字符
    clean_name = product_name.replace('/', '-').replace('\\', '-').strip()

    # 日期格式化
    if start_date and len(start_date) == 8:
        start = start_date
    else:
        start = ""

    if end_date and len(end_date) == 8:
        end = end_date
    else:
        end = ""

    # 提取年月用于排期标注
    if end_date and len(end_date) >= 6:
        year_month = end_date[:6]
    elif start_date and len(start_date) >= 6:
        year_month = start_date[:6]
    else:
        year_month = ""

    bank_short = BANK_SHORT_NAME_MAP.get(bank_name, bank_name.replace("银行", ""))

    if product_code:
        code_part = product_code
    else:
        code_part = "未知代码"

    parts = ["销量", code_part, clean_name]
    if start:
        parts.append(start)
    if end:
        parts.append(end)

    schedule_part = ""
    if year_month and bank_short:
        schedule_part = f"在{bank_short}{year_month}排期中"
    elif bank_short:
        schedule_part = f"在{bank_short}排期中"

    filename = "-".join(parts)
    if schedule_part:
        filename = f"{filename}-{schedule_part}"

    # 清理文件名中的非法字符
    filename = filename.replace('*', '').replace('?', '').replace(':', '').replace('"', '').replace('<', '').replace('>', '').replace('|', '')

    return f"{filename}.xlsx"


def load_template(bank_name):
    """加载指定银行的模板Excel文件。"""
    template_path = find_template_file(bank_name)
    return openpyxl.load_workbook(template_path)


def get_branch_name_to_row_map(ws, bank_name):
    """
    从工作表中构建分行名称到行号的映射。

    模板结构:
    Row 1: 销售机构名称 / 银行名
    Row 2: 销售机构代码 / 代码
    Row 3: 产品代码 / (空)
    Row 4: 产品销售起始日(yyyyMMdd) / (空)
    Row 5: (空行)
    Row 6: 分行代码 / 分行名称 / 累计销量(万元)
    Row 7+: 数据行
    """
    branch_map = {}
    # 从第7行开始读取分行数据（根据银行不同行数不同）
    for row_idx in range(7, ws.max_row + 1):
        branch_name = ws.cell(row=row_idx, column=2).value
        if branch_name:
            branch_map[str(branch_name).strip()] = row_idx

    return branch_map


def fill_template(wb, bank_name, product_code, product_name, start_date, sales_data):
    """
    填充模板工作簿。

    Args:
        wb: 已加载的openpyxl Workbook
        bank_name: 银行名称
        product_code: 产品代码
        product_name: 产品名称（仅用于记录，不写入模板）
        start_date: 产品销售起始日 (yyyyMMdd格式)
        sales_data: dict {分行名称: 累计销量数值}

    Returns:
        填充后的Workbook
    """
    ws = wb.active

    # 填写产品代码 (B3)
    if product_code:
        ws['B3'] = str(product_code)

    # 填写产品销售起始日 (B4)
    if start_date:
        ws['B4'] = str(start_date)

    # 获取分行名称映射
    branch_map = get_branch_name_to_row_map(ws, bank_name)

    # 填写销量数据
    matched = 0
    unmatched = []

    for branch_name, sales_value in sales_data.items():
        # 首先尝试直接匹配
        row_idx = branch_map.get(branch_name)

        # 如果未匹配，尝试模糊匹配
        if row_idx is None:
            from data_extractor import fuzzy_match_branch
            matched_name = fuzzy_match_branch(branch_name, list(branch_map.keys()))
            if matched_name:
                row_idx = branch_map.get(matched_name)
                if row_idx:
                    matched += 1

        if row_idx:
            if row_idx == branch_map.get(branch_name):
                matched += 1
            # 填写累计销量 (C列)
            ws.cell(row=row_idx, column=3).value = sales_value
        else:
            unmatched.append(branch_name)

    return wb, matched, unmatched


def generate_sales_excel(bank_name, product_info, output_dir='/mnt/agents/output'):
    """
    生成完整的销量Excel文件。

    Args:
        bank_name: 银行名称（工商银行/农业银行/中国银行/建设银行/招商银行）
        product_info: dict 包含:
            - product_name: 产品名称
            - product_code: 产品代码
            - start_date: 销售起始日 (yyyyMMdd)
            - end_date: 截止日期 (yyyyMMdd)，用于文件名
            - sales_data: dict {分行名称: 累计销量数值}

    Returns:
        生成的文件路径
    """
    os.makedirs(output_dir, exist_ok=True)

    # 加载模板
    wb = load_template(bank_name)

    # 填充数据
    wb, matched_count, unmatched_branches = fill_template(
        wb,
        bank_name,
        product_info.get('product_code'),
        product_info.get('product_name'),
        product_info.get('start_date'),
        product_info.get('sales_data', {})
    )

    # 生成文件名
    filename = generate_filename(
        product_info.get('product_name', '未知产品'),
        product_info.get('product_code'),
        product_info.get('start_date'),
        product_info.get('end_date'),
        bank_name
    )

    output_path = os.path.join(output_dir, filename)

    # 保存
    wb.save(output_path)
    wb.close()

    # 输出匹配情况
    result = {
        'file_path': output_path,
        'filename': filename,
        'matched_branches': matched_count,
        'unmatched_branches': unmatched_branches,
    }

    return result


def main():
    parser = argparse.ArgumentParser(description='销量Excel生成器')
    parser.add_argument('--bank', required=True,
                        choices=list(BANK_TEMPLATE_MAP.keys()),
                        help='银行名称')
    parser.add_argument('--product-code', required=True, help='产品代码')
    parser.add_argument('--product-name', default='', help='产品名称')
    parser.add_argument('--start-date', default='', help='销售起始日 (yyyyMMdd)')
    parser.add_argument('--end-date', default='', help='截止日期 (yyyyMMdd)')
    parser.add_argument('--data', required=True, help='销量数据JSON文件路径')
    parser.add_argument('--output-dir', default='/mnt/agents/output', help='输出目录')
    args = parser.parse_args()

    with open(args.data, 'r', encoding='utf-8') as f:
        sales_data = json.load(f)

    product_info = {
        'product_name': args.product_name,
        'product_code': args.product_code,
        'start_date': args.start_date,
        'end_date': args.end_date,
        'sales_data': sales_data,
    }

    result = generate_sales_excel(args.bank, product_info, args.output_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
