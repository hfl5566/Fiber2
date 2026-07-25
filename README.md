# Fiber Core Allocation Agent

纤芯分配 Agent，用于通信工程 FTTH 网络的光纤资源管理。根据光缆的上下游设备关系、容量和占用情况，自动分配纤芯、检测冲突，生成分配表和接续表。

## 功能

- 自动识别光缆上下游设备
- 按管-纤-芯三级结构分配可用纤芯
- 冲突检查：重复占用 / 上下游纤数不一致 / 超容量
- 生成纤芯分配表（含管号、纤号、芯号）
- 生成接续表（上下游设备对应关系）
- 支持指定分配和批量分配
- 导出 CSV + JSON 格式

## 文件结构

```
Fiber_Agent_Repo/
├── fiber_agent.py                # 纤芯分配Agent 核心代码
├── export_templates.py           # 导出模板工具（CSV）
├── mock_data/
│   └── engineering_objects.json  # 工程对象 Mock 数据
├── .gitignore
├── requirements.txt
└── README.md
```

## 快速开始

### 环境要求

- Python 3.8+
- 无需第三方依赖

### 运行

```bash
python fiber_agent.py
```

### 代码调用

```python
from fiber_agent import FiberAgent

agent = FiberAgent()
# 为指定光缆分配6芯
result = agent.allocate_fiber("CDI-UNF-EJA01-MRJ02-TDI03", required_cores=6)
for a in result:
    print(f"管{a.tube} 纤{a.fiber} 芯{a.core} → {a.downstream_device}")

# 导出
agent.export()
```

### 输出示例

```
纤芯分配Agent - 执行报告
============================================================

光缆: CDI-UNF-EJA01-MRJ02-TDI03 (容量72芯, 已有10芯占用)
  新分配6芯:
    管1 纤1 芯11 → BPE-JAD-MAR-1021
    管1 纤1 芯12 → BPE-JAD-MAR-1021
    管2 纤1 芯1  → BPE-JAD-MAR-1021
    ...

冲突检查: 3 个
  [WARN] 上下游纤数不一致: ...

纤芯分配表: 14 条
接续表:     5 条
```

## 核心逻辑

### 分配算法

```
光缆容量(72芯) → 按管数(6)分组 → 每管12芯
逐管扫描 → 逐纤扫描 → 逐芯扫描
跳过已占用 → 分配可用 → 写入分配表
```

### 冲突检查规则

| 规则 | 检测项 | 严重程度 | 说明 |
|------|--------|----------|------|
| R08 | 重复占用 | ERROR | 分配位置已被其他设备占用 |
| R09 | 上下游纤数不一致 | WARN | 同一光缆两端设备已用纤芯数不同 |
| R10 | 超容量分配 | ERROR | 总分配数超过光缆容量 |

### 导出格式

纤芯分配表 CSV 字段：光缆编码、上游设备、下游设备、管号、纤号、芯号、状态

接续表 CSV 字段：光缆编码、上游设备、下游设备、纤芯分配、纤芯数

### 数据流

```
工程图纸(SHP/GPKG) → 数据解析层(陈友成) → 光缆/设备数据 → Fiber Agent → 分配表 + 接续表 (CSV+JSON)
```

## 自定义数据

编辑 `mock_data/engineering_objects.json`，关键字段：

```json
{
  "objects": {
    "cable": [{
      "code": "光缆编码",
      "origine": "上游设备编码",
      "extremite": "下游设备编码",
      "capacite": 72,
      "modulo": 6,
      "nb_fibre_util": 10
    }]
  },
  "fiber_assignments": [{
    "cable_code": "光缆编码",
    "capacity": 72,
    "assigned": [{"tube": 1, "fiber": 1, "core": 1, "status": "occupied"}]
  }]
}
```

## 对接生产环境

当前为原型阶段，使用 Mock 数据。待陈友成完成数据解析层后，替换数据加载方式对接真实接口。

## License

Internal Use Only