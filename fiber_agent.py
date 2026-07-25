# -*- coding: utf-8 -*-
"""
纤芯分配Agent - 完整版
功能: 上下游设备识别、纤芯分配、冲突检查、分配表生成
新增: 导出模板支持
"""
import json
import os
from typing import List, Dict, Tuple, Optional
from export_templates import export_fiber_table_to_csv, export_splice_table_to_csv

DATA_DIR = os.path.join(os.path.dirname(__file__), 'mock_data')


class FiberAssignment:
    def __init__(self, cable_code: str, tube: int, fiber: int, core: int,
                 upstream_device: str, downstream_device: str, status: str = 'occupied'):
        self.cable_code = cable_code
        self.tube = tube
        self.fiber = fiber
        self.core = core
        self.upstream_device = upstream_device
        self.downstream_device = downstream_device
        self.status = status

    def to_dict(self):
        return {
            '光缆编码': self.cable_code,
            '上游设备': self.upstream_device,
            '下游设备': self.downstream_device,
            '管号': self.tube,
            '纤号': self.fiber,
            '芯号': self.core,
            '状态': self.status
        }

    def __repr__(self):
        return f'<Fiber: {self.cable_code} 管{self.tube}纤{self.fiber}芯{self.core}>'


class FiberConflict:
    def __init__(self, conflict_type: str, cable_code: str, detail: str, severity: str):
        self.conflict_type = conflict_type
        self.cable_code = cable_code
        self.detail = detail
        self.severity = severity

    def to_dict(self):
        return {'冲突类型': self.conflict_type, '光缆': self.cable_code,
                '详情': self.detail, '严重程度': self.severity}


class FiberAgent:
    """纤芯分配Agent"""

    def __init__(self, data_path: str = None):
        self.data_path = data_path or os.path.join(DATA_DIR, 'engineering_objects.json')
        self.data = self._load_data()
        self.assignments: List[FiberAssignment] = []
        self.conflicts: List[FiberConflict] = []
        self.next_id = 1

    def _load_data(self) -> dict:
        with open(self.data_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def get_cables(self) -> List[Dict]:
        return self.data.get('objects', {}).get('cable', [])

    def get_boites(self) -> List[Dict]:
        return self.data.get('objects', {}).get('boite', [])

    def get_upstream_device(self, cable_code: str) -> str:
        for c in self.get_cables():
            if c['code'] == cable_code:
                return c.get('origine', '')
        return ''

    def get_downstream_device(self, cable_code: str) -> str:
        for c in self.get_cables():
            if c['code'] == cable_code:
                return c.get('extremite', '')
        return ''

    def get_cable_capacity(self, cable_code: str) -> int:
        for c in self.get_cables():
            if c['code'] == cable_code:
                return c.get('capacite', 0)
        return 0

    def get_modulo(self, cable_code: str) -> int:
        for c in self.get_cables():
            if c['code'] == cable_code:
                return c.get('modulo', 1)
        return 1

    def get_existing_assignments(self, cable_code: str) -> List[Dict]:
        for fa in self.data.get('fiber_assignments', []):
            if fa['cable_code'] == cable_code:
                return fa.get('assigned', [])
        return []

    def allocate_fiber(self, cable_code: str, required_cores: int = 1) -> List[FiberAssignment]:
        """为指定光缆分配纤芯"""
        capacity = self.get_cable_capacity(cable_code)
        modulo = self.get_modulo(cable_code)
        upstream = self.get_upstream_device(cable_code)
        downstream = self.get_downstream_device(cable_code)
        existing = self.get_existing_assignments(cable_code)

        occupied = set()
        for a in existing:
            occupied.add((a['tube'], a['fiber'], a['core']))

        new_assignments = []
        cores_per_fiber = capacity // modulo
        allocated = 0

        for tube in range(1, modulo + 1):
            if allocated >= required_cores:
                break
            for fiber in range(1, 2):
                for core in range(1, cores_per_fiber + 1):
                    if allocated >= required_cores:
                        break
                    if (tube, fiber, core) not in occupied:
                        fa = FiberAssignment(
                            cable_code=cable_code,
                            tube=tube, fiber=fiber, core=core,
                            upstream_device=upstream,
                            downstream_device=downstream,
                            status='occupied'
                        )
                        new_assignments.append(fa)
                        occupied.add((tube, fiber, core))
                        allocated += 1

        self.assignments.extend(new_assignments)
        self._check_conflicts(cable_code, capacity, upstream, downstream, existing, new_assignments)
        return new_assignments

    def _check_conflicts(self, cable_code: str, capacity: int,
                         upstream: str, downstream: str,
                         existing: List[Dict], new_assignments: List[FiberAssignment]):
        """检查分配冲突"""
        all_assigned = [(a['tube'], a['fiber'], a['core']) for a in existing]
        for a in new_assignments:
            if (a.tube, a.fiber, a.core) in all_assigned:
                self.conflicts.append(FiberConflict(
                    '重复占用', cable_code,
                    f'管{a.tube}纤{a.fiber}芯{a.core}已被占用', 'ERROR'))

        upstream_fiber = None
        downstream_fiber = None
        for c in self.get_cables():
            if c.get('extremite') == upstream or c.get('origine') == upstream:
                upstream_fiber = c.get('nb_fibre_util', 0)
            if c.get('extremite') == downstream or c.get('origine') == downstream:
                downstream_fiber = c.get('nb_fibre_util', 0)

        if upstream_fiber is not None and downstream_fiber is not None:
            if upstream_fiber != downstream_fiber:
                self.conflicts.append(FiberConflict(
                    '上下游纤数不一致', cable_code,
                    f'上游{upstream}已用{upstream_fiber}芯, 下游{downstream}已用{downstream_fiber}芯', 'WARN'))

        total_used = len(existing) + len(new_assignments)
        if total_used > capacity:
            self.conflicts.append(FiberConflict(
                '超容量', cable_code,
                f'已分配{total_used}芯, 容量仅{capacity}芯', 'ERROR'))

    def generate_fiber_table(self) -> List[Dict]:
        return [a.to_dict() for a in self.assignments]

    def generate_splice_table(self) -> List[Dict]:
        splice_map = {}
        for a in self.assignments:
            key = (a.cable_code, a.upstream_device, a.downstream_device)
            if key not in splice_map:
                splice_map[key] = []
            splice_map[key].append(f'{a.tube}-{a.fiber}-{a.core}')

        table = []
        for (cable, up, down), cores in splice_map.items():
            table.append({
                '光缆编码': cable, '上游设备': up, '下游设备': down,
                '纤芯分配': ', '.join(cores), '纤芯数': len(cores)
            })
        return table

    def run_all(self):
        """为所有光缆执行纤芯分配"""
        print('=' * 60)
        print('纤芯分配Agent - 执行报告')
        print('=' * 60)

        for cable in self.get_cables():
            code = cable['code']
            capacity = self.get_cable_capacity(code)
            existing = self.get_existing_assignments(code)
            needed = max(1, capacity // 12)

            print(f'\n光缆: {code} (容量{capacity}芯, 已有{len(existing)}芯占用)')
            new_as = self.allocate_fiber(code, required_cores=needed)
            if new_as:
                print(f'  新分配{len(new_as)}芯:')
                for a in new_as:
                    print(f'    管{a.tube} 纤{a.fiber} 芯{a.core} → {a.downstream_device}')
            else:
                print(f'  (无可用纤芯)')

        print(f'\n冲突检查: {len(self.conflicts)} 个')
        for c in self.conflicts:
            print(f'  [{c.severity}] {c.conflict_type}: {c.detail}')

        print(f'\n纤芯分配表: {len(self.generate_fiber_table())} 条')
        print(f'接续表:     {len(self.generate_splice_table())} 条')

    def export(self, output_dir: str = None):
        result = {
            'fiber_table': self.generate_fiber_table(),
            'splice_table': self.generate_splice_table(),
            'conflicts': [c.to_dict() for c in self.conflicts]
        }
        if output_dir:
            export_fiber_table_to_csv(result['fiber_table'], os.path.join(output_dir, 'fiber_table.csv'))
            export_splice_table_to_csv(result['splice_table'], os.path.join(output_dir, 'splice_table.csv'))
        else:
            export_fiber_table_to_csv(result['fiber_table'])
            export_splice_table_to_csv(result['splice_table'])
        return result


if __name__ == '__main__':
    agent = FiberAgent()
    agent.run_all()
    agent.export()
