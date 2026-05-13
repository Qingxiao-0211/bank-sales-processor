---
name: bank-sales-processor
description: >
  银行月度销量数据图片识别与Excel转换。用于将银行排期表图片中的基金产品累计销量数据自动识别并填充到标准银行模板中，生成统一格式的Excel文件。
  
  触发条件：当用户提供银行销量排期表图片并要求：(1) 整理销量数据、(2) 转换为Excel格式、(3) 提取基金产品累计销量、(4) 按银行模板生成销量上传文件时触发。
  
  支持银行：工商银行、农业银行、中国银行、建设银行、招商银行。
  图片格式：支持窄图直接识别和大宽图切割后识别。
---

# 银行销量数据处理器

将银行月度销量排期表图片转换为标准化的银行模板Excel文件。

## 工作流程

### Step 1: 接收输入并确认银行

用户会提供：
- **销量排期表图片**（可能包含一个或多个产品）
- **银行名称**（工商银行、农业银行、中国银行、建设银行、招商银行之一）

如果用户未明确说明银行名称，必须询问确认。

### Step 2: 图片预处理

判断图片尺寸，决定是否需要切割：

- **窄图**（宽度 <= 1500像素）：直接使用`read_file`工具识别图片内容
- **宽图**（宽度 > 1500像素）：先调用`scripts/image_processor.py`切割成多个窄图，再逐一识别

```python
# 检测图片尺寸
from PIL import Image
img = Image.open(image_path)
width, height = img.size

# 如需切割
# python scripts/image_processor.py <图片路径> --output-dir <输出目录>
```

宽图切割规则：
- 目标每份宽度约1000-1200像素
- 按等份垂直切割
- 对切割后的图片进行对比度和锐度增强，提高OCR识别率

### Step 3: 图片内容识别（Agent执行）

使用`read_file`工具读取图片，结合图片内容描述：

**需要识别的关键信息：**
1. **图片标题/表头**：提取统计期间（如"固收+（4.1-4.30 单位：万元）"）
2. **产品列表**：识别表头中所有的产品名称
3. **产品销售起始日**：从产品名称旁边的日期提取（详见下方日期识别规则）
4. **分行名称列**：识别左侧的分行名称
5. **累计销量列**：对每个产品，识别各分行对应的"累计销量"数值

**产品销售起始日识别规则（重要）：**
- 每个产品旁边通常标注有销售期间，格式如 `发行时间：4.7-4.20` 或 `(4.1-4.30)`
- **提取开始日期**作为产品销售起始日，如 `4.7-4.20` 取 `4.7`
- 将提取的月日转换为 `yyyyMMdd` 格式：
  - 月份和日期补足两位，如 `4.7` → `0407`
  - 年份使用系统当前年份（如当前为2026年）
  - 最终格式：`20260407`
- 如果产品旁边确实没有日期信息，则留空

**识别注意事项：**
- 销量图片通常包含多个产品的"当日销量"和"累计销量"两种数据，**务必提取"累计销量"（不是当日销量）**
- 部分产品名称后可能带"(含家托)"后缀，需完整记录
- 分行名称可能与模板中的标准名称有差异，需记录原始识别结果
- 数字可能包含千分位逗号、小数点，需正确解析
- 0值、空值、横线("-")均表示无销量

### Step 4: 产品代码查询

对每个识别出的产品：

1. 使用 `mshtools-get_data_source` 工具查询同花顺iFind基金信息
2. 参数设置：
   - `data_source_name`: "ifind"
   - `api_name`: "search_fund_info"
   - `params`: `{"keyword": "<产品名称>"}`
3. 从返回结果中提取6位数字基金代码
4. 如果iFind查询失败，使用 `mshtools-web_search` 搜索 `"<产品名称> 基金代码"` 补充查询

**产品代码提取规则：**
- 基金代码通常为6位数字（如 025509）
- 从搜索结果中匹配 `"025509"` 格式的数字串

### Step 5: 数据匹配与填充

对每个产品，生成一个独立的Excel文件：

1. **选择模板**：根据银行名称选择对应模板文件
   - 模板路径：`assets/templates/` 目录下
   - 模板映射关系见 `references/bank_codes.md`

2. **填写基本信息**：
   - B3单元格：产品代码（6位数字）
   - B4单元格：产品销售起始日（yyyyMMdd格式）
     - 从产品旁边标注的销售期间提取开始日期，如 `4.7-4.20` 取 `4.7` → `20260407`
     - 年份使用系统当前年份，月日各补两位
     - 无日期时留空

3. **填写分行销量数据**：
   - 从第7行起，按分行名称匹配
   - 将识别到的"累计销量"数值填入C列
   - 使用模糊匹配处理分行名称差异（如"江西省分行"和"江西分行"）
   - 模糊匹配函数见 `scripts/data_extractor.py` 的 `fuzzy_match_branch`

4. **生成文件名**：
   ```
   销量-{产品代码}-{产品名称}-{起始日}-{截止日}-{银行简称}{年月}排期中.xlsx
   ```
   详细命名规则见 `references/naming_convention.md`

### Step 6: 验证与交付

生成Excel后，进行以下验证：

1. **数据完整性检查**：确认所有识别到的分行都有对应的销量数据
2. **数值合理性检查**：检查是否有明显错误的数值（如过大、负数等）
3. **文件名规范性检查**：确认文件名符合命名规范
4. **多产品检查**：如果图片包含多个产品，确保每个产品都生成了独立的Excel文件

最终向用户交付生成的Excel文件列表和简要说明。

## 关键技术要点

### 日期提取与格式化

```python
import re
from datetime import datetime

def parse_start_date(date_text):
    """
    从产品旁边的日期文本中提取销售起始日。
    
    输入示例: "发行时间：4.7-4.20" 或 "(4.1-4.30)"
    输出示例: "20260407"
    """
    if not date_text:
        return None
    
    # 匹配日期范围格式，如 "4.7-4.20" 或 "4.1-4.30"
    pattern = r'(\d{1,2})\.(\d{1,2})\s*[-–—]\s*\d{1,2}\.\d{1,2}'
    match = re.search(pattern, date_text)
    
    if match:
        month = int(match.group(1))
        day = int(match.group(2))
        current_year = datetime.now().year  # 系统当前年份
        return f"{current_year}{month:02d}{day:02d}"
    
    return None
```

### 宽图切割

```python
# 使用 image_processor.py 切割宽图
from scripts.image_processor import split_wide_image

parts = split_wide_image(
    image_path="/path/to/wide_image.png",
    output_dir="/path/to/output",
    threshold_width=1500
)
# 返回切割后的图片路径列表
```

### 数据提取辅助

```python
# 使用 data_extractor.py 进行分行匹配
from scripts.data_extractor import fuzzy_match_branch, parse_number, get_template_branches

# 获取某银行的标准分行名称列表
branches = get_template_branches("建设银行")

# 模糊匹配分行名称
matched = fuzzy_match_branch("江西分行", branches)  # 返回 "江西分行"

# 解析数字
value = parse_number("1,234.56")  # 返回 1234.56
value = parse_number("-")          # 返回 None
```

### Excel生成

```python
# 使用 excel_generator.py 生成最终文件
from scripts.excel_generator import generate_sales_excel

product_info = {
    "product_name": "富国智悦稳健",
    "product_code": "025509",
    "start_date": "20260301",
    "end_date": "20260331",
    "sales_data": {
        "江西分行": 10.2,
        "江苏省分行": 3324.3,
        # ... 更多分行数据
    }
}

result = generate_sales_excel("建设银行", product_info, "/mnt/agents/output")
print(result["file_path"])  # 生成的文件路径
print(result["matched_branches"])  # 匹配成功的分行数
print(result["unmatched_branches"])  # 未匹配的分行列表
```

## 参考资源

- `references/bank_codes.md` — 银行代码映射和完整分行列表
- `references/naming_convention.md` — 文件命名规范

## 模板资源

- `assets/templates/工商银行-002-同业产品数据分行销量上传模板-*.xlsx`
- `assets/templates/农业银行-003-同业产品数据分行销量上传模板-*.xlsx`
- `assets/templates/中国银行-004-同业产品数据分行销量上传模板-*.xlsx`
- `assets/templates/建设银行-005-同业产品数据分行销量上传模板-*.xlsx`
- `assets/templates/招商银行-007-同业产品数据分行销量上传模板-*.xlsx`

## 常见问题

### 宽图识别不完整怎么办？

1. 检查切割份数是否合理（目标每份宽度1000-1200像素）
2. 手动调整切割位置，确保表头完整
3. 对切割后的图片分别识别，再合并结果

### 分行名称匹配不上怎么办？

1. 检查原始识别结果是否有错别字
2. 使用模糊匹配函数 `fuzzy_match_branch`
3. 如果仍无法匹配，记录到 `unmatched_branches` 列表，在交付时告知用户

### 产品代码查不到怎么办？

1. 确认产品名称是否完整（包括可能的后缀如"(含家托)"）
2. 尝试去掉后缀重新查询
3. 使用web搜索辅助查询
4. 如果确实无法查到，留空并在交付时说明

### 产品销售起始日怎么确定？

产品销售起始日必须按以下规则处理：
1. 优先从产品名称旁边的标注提取，如 `发行时间：4.7-4.20` 或 `(4.1-4.30)`
2. 取日期范围的开始日期（如 `4.7-4.20` 取 `4.7`）
3. 格式化为 `yyyyMMdd`：年份用系统当前年份，月日各补两位（如 `20260407`）
4. 如果产品旁边确实没有日期信息，则留空

### 年份怎么确定？

一律使用系统当前年份。如当前是2026年，`4.7` 应解析为 `20260407`。
