# -*- coding: utf-8 -*-
"""
导出模板工具 - 独立模块
功能: 将BOM/纤芯/施工指令导出为Excel/CSV格式
"""
import json
import os
import csv
from typing import List, Dict

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), 'output')


def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def export_bom_to_csv(bom_data: List[Dict], filename: str = 'bom_output.csv'):
    """导出BOM表为CSV"""
    ensure_output_dir()
    filepath = os.path.join(OUTPUT_DIR, filename)
    headers = ['物料编码', '物料名称', '规格型号', '单位', '数量', 
               '对应设计对象', '计算方式', '数据来源', '置信状态']
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for item in bom_data:
            writer.writerow({k: item.get(k, '') for k in headers})
    print(f'[导出] BOM表已保存: {filepath}')
    return filepath


def export_bom_to_json(bom_data: List[Dict], filename: str = 'bom_output.json'):
    """导出BOM表为JSON"""
    ensure_output_dir()
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(bom_data, f, ensure_ascii=False, indent=2)
    print(f'[导出] BOM表已保存: {filepath}')
    return filepath


def export_fiber_table_to_csv(fiber_data: List[Dict], filename: str = 'fiber_table.csv'):
    """导出纤芯分配表为CSV"""
    ensure_output_dir()
    filepath = os.path.join(OUTPUT_DIR, filename)
    headers = ['光缆编码', '上游设备', '下游设备', '管号', '纤号', '芯号', '状态']
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for item in fiber_data:
            writer.writerow({k: item.get(k, '') for k in headers})
    print(f'[导出] 纤芯分配表已保存: {filepath}')
    return filepath


def export_splice_table_to_csv(splice_data: List[Dict], filename: str = 'splice_table.csv'):
    """导出接续表为CSV"""
    ensure_output_dir()
    filepath = os.path.join(OUTPUT_DIR, filename)
    headers = ['光缆编码', '上游设备', '下游设备', '纤芯分配', '纤芯数']
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for item in splice_data:
            writer.writerow({k: item.get(k, '') for k in headers})
    print(f'[导出] 接续表已保存: {filepath}')
    return filepath


def export_construction_to_csv(instructions: List[Dict], filename: str = 'construction_output.csv'):
    """导出施工指令为CSV"""
    ensure_output_dir()
    filepath = os.path.join(OUTPUT_DIR, filename)
    rows = []
    for inst in instructions:
        obj = inst.get('施工对象', {})
        steps = inst.get('施工步骤', [])
        tests = inst.get('测试要求', [])
        row = {
            '对象类型': obj.get('对象类型', ''),
            '对象编码': obj.get('对象编码', ''),
            '施工地点': obj.get('施工地点', ''),
            '施工环境': obj.get('施工环境', ''),
            '施工步骤数': len(steps),
            '测试项数': len(tests),
            '前置条件': '; '.join(inst.get('前置条件', [])),
            '工艺要求': '; '.join(inst.get('工艺要求', [])),
            '安全要求': '; '.join(inst.get('安全要求', [])),
            '测试要求': '; '.join(tests),
            '验收标准': '; '.join(inst.get('验收标准', [])),
            '规程引用': inst.get('规程引用', {}).get('规程名称', '')
        }
        rows.append(row)
    headers = ['对象类型', '对象编码', '施工地点', '施工环境', '施工步骤数', '测试项数',
               '前置条件', '工艺要求', '安全要求', '测试要求', '验收标准', '规程引用']
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    print(f'[导出] 施工指令已保存: {filepath}')
    return filepath


def export_construction_to_json(instructions: List[Dict], filename: str = 'construction_output.json'):
    """导出施工指令为JSON"""
    ensure_output_dir()
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(instructions, f, ensure_ascii=False, indent=2)
    print(f'[导出] 施工指令已保存: {filepath}')
    return filepath
