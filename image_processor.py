"""
图片预处理模块：支持宽图切割和图像增强。

功能：
1. 检测图片尺寸，判断是否需要切割（宽图检测）
2. 将宽图按等份垂直切割成多个窄图
3. 图像增强（对比度、亮度调整，提高OCR识别率）

用法：
    python image_processor.py <input_image> [--output-dir <dir>] [--threshold <width>]
"""

import argparse
import os
from PIL import Image, ImageEnhance
import math


def needs_splitting(image_path, threshold_width=1500):
    """判断图片是否需要切割（宽度超过阈值）。"""
    with Image.open(image_path) as img:
        width, height = img.size
        return width > threshold_width, width, height


def enhance_image(image):
    """增强图像对比度和锐度以提高OCR识别率。"""
    # 增强对比度
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(1.5)
    # 增强锐度
    enhancer = ImageEnhance.Sharpness(image)
    image = enhancer.enhance(2.0)
    return image


def split_wide_image(image_path, output_dir=None, threshold_width=1500, num_parts=None):
    """
    如果图片宽度超过阈值，将其垂直切割成多个窄图。

    Args:
        image_path: 输入图片路径
        output_dir: 输出目录，默认为图片所在目录
        threshold_width: 判断宽图的宽度阈值
        num_parts: 指定切割份数，None则自动计算

    Returns:
        list: 切割后图片的路径列表（如果不需要切割则返回原图路径）
    """
    img = Image.open(image_path)
    width, height = img.size
    basename = os.path.splitext(os.path.basename(image_path))[0]
    if output_dir is None:
        output_dir = os.path.dirname(image_path) or '.'
    os.makedirs(output_dir, exist_ok=True)

    # 如果不需要切割，直接返回原图（可能做增强）
    if width <= threshold_width:
        enhanced = enhance_image(img)
        output_path = os.path.join(output_dir, f"{basename}_enhanced.png")
        enhanced.save(output_path, 'PNG')
        img.close()
        return [output_path]

    # 自动计算切割份数：目标每份宽度约1000-1200像素
    if num_parts is None:
        num_parts = max(2, math.ceil(width / 1200))

    part_width = width // num_parts
    result_paths = []

    for i in range(num_parts):
        left = i * part_width
        # 最后一份延伸到最右边
        right = width if i == num_parts - 1 else (i + 1) * part_width
        cropped = img.crop((left, 0, right, height))
        enhanced = enhance_image(cropped)
        output_path = os.path.join(output_dir, f"{basename}_part{i+1}.png")
        enhanced.save(output_path, 'PNG')
        result_paths.append(output_path)
        cropped.close()

    img.close()
    return result_paths


def main():
    parser = argparse.ArgumentParser(description='图片预处理：宽图切割与增强')
    parser.add_argument('input_image', help='输入图片路径')
    parser.add_argument('--output-dir', '-o', default=None, help='输出目录')
    parser.add_argument('--threshold', '-t', type=int, default=1500,
                        help='宽图判断阈值（像素），默认1500')
    parser.add_argument('--parts', '-p', type=int, default=None,
                        help='指定切割份数，不指定则自动计算')
    args = parser.parse_args()

    needs_split, width, height = needs_splitting(args.input_image, args.threshold)
    print(f"图片尺寸: {width}x{height}")
    print(f"需要切割: {'是' if needs_split else '否'}")

    paths = split_wide_image(args.input_image, args.output_dir,
                             args.threshold, args.parts)
    print(f"输出文件: {paths}")
    return paths


if __name__ == '__main__':
    main()
