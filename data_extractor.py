"""
OCR数据提取模块：从销量图片中识别产品和分行销量数据。

功能：
1. 从图片中提取产品名称列表
2. 识别每个产品对应的各分行累计销量
3. 识别产品销售起始日期
4. 将分行名称与模板中的标准分行名称进行模糊匹配

用法：
    作为模块导入使用，主要函数：
    - extract_sales_data(image_path_or_list, bank_name) -> dict

返回数据结构：
    {
        "products": [
            {
                "product_name": "产品名称",
                "product_code": null,  # 需后续查询
                "start_date": "20260301",  # 或 None
                "sales": {
                    "分行名称": 累计销量数值,
                    ...
                }
            },
            ...
        ]
    }
"""

import re
import json
import os


def normalize_branch_name(name):
    """标准化分行名称，用于模糊匹配。"""
    if not name:
        return ""
    name = name.strip()
    # 统一后缀
    replacements = {
        '分行': '',
        '省': '',
        '市': '',
        '自治区': '',
        '维吾尔': '',
        '回族': '',
        '壮族': '',
        '生产建设兵团': '',
    }
    for old, new in replacements.items():
        name = name.replace(old, new)
    return name.strip()


def fuzzy_match_branch(extracted_name, template_branches):
    """
    将OCR提取的分行名称与模板中的标准分行名称进行模糊匹配。

    Args:
        extracted_name: OCR提取的分行名称
        template_branches: 模板中的分行名称列表

    Returns:
        匹配到的标准分行名称，或 None
    """
    extracted_norm = normalize_branch_name(extracted_name)
    if not extracted_norm:
        return None

    best_match = None
    best_score = 0

    for std_name in template_branches:
        std_norm = normalize_branch_name(std_name)
        # 精确匹配
        if extracted_name == std_name:
            return std_name
        # 标准化后完全匹配
        if extracted_norm == std_norm:
            return std_name
        # 包含关系
        if extracted_norm in std_norm or std_norm in extracted_norm:
            score = len(extracted_norm) / max(len(std_norm), 1)
            if score > best_score:
                best_score = score
                best_match = std_name

    # 如果包含关系匹配分数过低，尝试关键字匹配
    if best_score < 0.3:
        for std_name in template_branches:
            std_norm = normalize_branch_name(std_name)
            # 提取关键部分（如"北京"、"上海"、"深圳"等）
            if len(extracted_norm) >= 2 and len(std_norm) >= 2:
                # 两字以上关键字匹配
                if extracted_norm[:2] == std_norm[:2]:
                    return std_name
                # 部分包含
                if extracted_norm[:2] in std_norm:
                    best_match = std_name

    return best_match


def parse_number(value_str):
    """从字符串中解析数字，处理千分位和特殊字符。"""
    if value_str is None:
        return None
    if isinstance(value_str, (int, float)):
        return float(value_str)

    # 清理字符串
    cleaned = str(value_str).strip()
    if cleaned in ('', '-', '—', '--', '---'):
        return None

    # 移除千分位逗号
    cleaned = cleaned.replace(',', '')
    # 移除空格
    cleaned = cleaned.replace(' ', '')

    try:
        return float(cleaned)
    except ValueError:
        return None


def build_extraction_prompt(image_description, bank_name):
    """
    构建用于从图片中提取销量数据的结构化提示词。

    Args:
        image_description: 图片内容的文字描述（或OCR原始文本）
        bank_name: 银行名称

    Returns:
        结构化提取结果
    """
    # 这个函数将在SKILL.md中说明如何由Agent调用
    # 实际使用时，Agent应通过read_file工具读取图片并描述内容
    pass


# 各银行模板中的标准分行名称列表（用于匹配验证）
BANK_BRANCHES = {
    "工商银行": [
        "安徽省分行", "江西省分行", "天津市分行", "河北省分行", "山西省分行",
        "内蒙古自治区分行", "大连市分行", "吉林省分行", "黑龙江省分行",
        "山东省分行", "辽宁省分行", "青岛市分行", "重庆市分行", "陕西省分行",
        "新疆维吾尔自治区分行", "福建省分行", "上海市分行", "浙江省分行",
        "宁波市分行", "湖南省分行", "河南省分行", "湖北省分行",
        "广西壮族自治区分行", "海南省分行", "广东省分行", "深圳市分行",
        "厦门市分行", "江苏省分行", "北京市分行", "云南省分行",
        "西藏自治区分行", "甘肃省分行", "青海省分行", "宁夏回族自治区分行",
        "四川省分行", "贵州省分行"
    ],
    "农业银行": [
        "江西省分行", "北京市分行", "河北省分行", "山西省分行", "大连市分行",
        "吉林省分行", "黑龙江省分行", "山东省分行", "青岛市分行", "河南省分行",
        "湖北省分行", "广西壮族自治区分行", "新疆维吾尔自治区分行",
        "湖南省分行", "青海省分行", "宁夏回族自治区分行",
        "新疆生产建设兵团分行", "重庆市分行", "内蒙古自治区分行",
        "辽宁省分行", "甘肃省分行", "四川省分行", "贵州省分行",
        "云南省分行", "西藏自治区分行", "陕西省分行", "深圳市分行",
        "海南省分行", "广东省分行", "福建省分行", "厦门市分行",
        "上海市分行", "江苏省分行", "天津市分行", "浙江省分行",
        "宁波市分行", "安徽省分行"
    ],
    "中国银行": [
        "甘肃省分行", "宁夏回族自治区分行", "河北省分行", "山西省分行",
        "西藏自治区分行", "陕西省分行", "新疆维吾尔自治区分行",
        "湖南省分行", "广东省分行", "深圳市分行", "福建省分行",
        "广西壮族自治区分行", "贵州省分行", "辽宁省分行", "大连市分行",
        "吉林省分行", "厦门分行", "上海市分行", "江苏省分行",
        "天津市分行", "苏州分行", "浙江省分行", "宁波市分行",
        "安徽省分行", "江西省分行", "北京市分行", "黑龙江省分行",
        "山东省分行", "青岛市分行", "云南省分行", "青海省分行",
        "海南省分行", "内蒙古自治区分行", "河南省分行", "湖北省分行",
        "重庆市分行", "四川省分行"
    ],
    "建设银行": [
        "江西分行", "江苏省分行", "宁波分行", "浙江省分行", "河南分行",
        "新疆分行", "重庆分行", "安徽分行", "北京市分行", "河北省分行",
        "吉林省分行", "辽宁分行", "黑龙江分行", "山东省分行", "青岛分行",
        "天津分行", "内蒙古分行", "云南省分行", "广西分行", "贵州分行",
        "四川分行", "甘肃分行", "陕西分行", "湖北分行", "青海分行",
        "宁夏分行", "西藏区分行", "湖南分行", "海南分行",
        "广东省分行", "深圳市分行", "厦门分行", "上海市分行",
        "苏州分行", "山西省分行", "大连分行", "福建省分行"
    ],
    "招商银行": [
        "福州分行", "上海分行", "南京分行", "苏州分行", "厦门分行",
        "东莞分行", "杭州分行", "宁波分行", "南昌分行", "南通分行",
        "温州分行", "成都分行", "贵阳分行", "昆明分行", "西安分行",
        "北京市分行", "天津分行", "烟台分行", "郑州分行", "武汉分行",
        "南宁分行", "重庆分行", "兰州分行", "西宁分行", "银川分行",
        "乌鲁木齐分行", "太原分行", "呼和浩特分行", "沈阳分行",
        "大连分行", "长春分行", "哈尔滨分行", "济南分行", "青岛分行",
        "长沙分行", "石家庄分行", "唐山分行", "无锡分行", "合肥分行",
        "海口分行", "泉州分行", "深圳分行", "佛山分行", "广州分行"
    ]
}


def get_template_branches(bank_name):
    """获取指定银行模板中的标准分行名称列表。"""
    return BANK_BRANCHES.get(bank_name, [])


if __name__ == '__main__':
    import sys
    print("数据提取模块。请通过 import 导入使用。")
    print("支持的银行及分行数量:")
    for bank, branches in BANK_BRANCHES.items():
        print(f"  {bank}: {len(branches)}个分行")
