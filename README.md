# Bank Sales Processor

银行月度销量数据图片识别与Excel转换工具。用于将银行排期表图片中的基金产品累计销量数据自动识别并填充到标准银行模板中，生成统一格式的Excel文件。

## Supported Banks

| Bank | Code | Branches |
|------|------|----------|
| ICBC (工商银行) | 002 | 36 |
| ABC (农业银行) | 003 | 37 |
| BOC (中国银行) | 004 | 37 |
| CCB (建设银行) | 005 | 37 |
| CMB (招商银行) | 007 | 44 |

## Features

- **Image Preprocessing**: Auto-detects wide images and splits them into narrower segments for better OCR accuracy
- **Multi-Bank Support**: Supports all 5 major banks with standardized templates
- **Fund Code Lookup**: Integrates with Tonghuashun iFind for automatic fund code queries
- **Smart Branch Matching**: Fuzzy matching algorithm handles branch name variations
- **Standard Naming**: Auto-generates files like `销量-{code}-{product}-{start}-{end}-{bank}{yymm}排期中.xlsx`

## File Structure

```
bank-sales-processor/
├── SKILL.md                          # Core workflow guide
├── README.md                         # This file
├── LICENSE                           # MIT License
├── scripts/
│   ├── image_processor.py            # Wide image splitting & enhancement
│   ├── data_extractor.py             # OCR data extraction & branch matching
│   ├── excel_generator.py            # Excel template filling & generation
│   └── fund_lookup.py                # Tonghuashun fund code query
├── references/
│   ├── bank_codes.md                 # Bank codes & complete branch lists
│   └── naming_convention.md          # File naming conventions
└── assets/templates/
    ├── 工商银行-002-...xlsx
    ├── 农业银行-003-...xlsx
    ├── 中国银行-004-...xlsx
    ├── 建设银行-005-...xlsx
    └── 招商银行-007-...xlsx
```

## Workflow

1. **Confirm Bank**: User provides bank name and sales schedule image
2. **Image Preprocessing**: Wide images (>1500px) are auto-split
3. **Content Recognition**: Agent identifies product names, cumulative sales, and date ranges
4. **Date Extraction**: Extracts start date from product-side annotations (e.g. `4.7-4.20` -> `20260407`)
5. **Fund Code Query**: Queries 6-digit fund code via Tonghuashun iFind
6. **Data Filling**: Fills cumulative sales into bank template by branch
7. **File Generation**: One Excel file per product with standardized naming

## Date Handling Rules

The product sales start date is extracted from the date range shown next to each product name:

| Source Example | Extracted Start | Formatted |
|---------------|----------------|-----------|
| `发行时间：4.7-4.20` | `4.7` | `20260407` |
| `(4.1-4.30)` | `4.1` | `20260401` |

- Always use the **start date** from the range
- Year is always the **current system year**
- Format: `yyyyMMdd` (e.g. `20260407`)

## Installation

This is a skill package designed for use with agent frameworks. Install by importing the `.skill` file into your agent environment.

## License

MIT License - see [LICENSE](LICENSE) for details.
