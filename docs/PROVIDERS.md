# 让其他模组显示机器信息

[使用说明](GUIDE.md) · [服务端接口实现](../src/behavior_pack_wawla/WawlaScripts/server/providers.py)

## 注册

服务端系统初始化完成后，使用完整的非原版标识符注册只读函数。函数收到发起者 ID、维度、目标地址和服务端确认的潜行状态。方块地址是整数坐标元组，实体地址是实体 ID。

```python
# -*- coding: utf-8 -*-
import mod.server.extraServerApi as serverApi


def inspect_press(player_id, dimension, pos, sneaking):
    # 示例数据。实际接入时先检查机器归属和访问权限，再读取现有任务。
    return {
        'slots': 9,
        'items': [{'newItemName': 'minecraft:iron_ingot', 'count': 3, 'newAuxValue': 0}],
        'progress': {'label': '压制', 'value': 1, 'max': 4},
        'energy': {'value': 800, 'max': 1600, 'unit': 'FE'},
        'fluid': {'label': '冷却水', 'value': 750, 'max': 1000, 'unit': 'mB'}
    }


inspector = serverApi.GetSystem('WawlaNetease', 'WawlaServer')
if inspector:
    inspector.RegisterWawlaProvider('example:press', inspect_press)
```

传入 `entity=True` 注册实体。以相同标识符和目标类型传入 `None` 注销。注册返回布尔值，重复注册会替换该标识符当前的回调。没有安装 Wawla 时可以跳过注册。

## 返回内容

| 字段 | 规则 |
| --- | --- |
| `items` 和 `slots` | 物品列表与槽位总数，容量为 1–256。支持引擎物品字典，也可用 `id`、`aux`、`count` 和 `name`。相同描述合并，最多发送 54 种 |
| `progress` | 当前进度和目标值，在提示框中换算为百分比 |
| `energy` 和 `fluid` | 当前量、容量和可选单位。单位默认分别为 FE 和 mB |
| `label` 和 `unit` | 纯文本，分别限制在 24 和 8 个字符以内 |
| `Locked` 或 `LootTable` | 非空时只返回锁定或未生成状态 |

数值使用整数，`value` 不小于 0，`max` 为 1 到 2⁶³−1。超出容量的值按容量显示。无数据或无权限时返回 `None`。不需要的字段可以省略。界面依照玩家开关显示，也可仅在潜行时显示储能和储液。

Wawla 会校验距离、视线、维度、目标标识符和原版容器权限。**请在自己的回调中另行检查领地、所有者、队伍或密码规则**。只读取已经加载的数据，避免生成战利品、操作机器、写入存档或返回完整 NBT。

## 静态规则

在 [wawla.json](../src/behavior_pack_wawla/modconfigs/wawla.json) 中按完整 ID 合并条目。下例覆盖显示名称、工具等级、附魔点数、繁殖食物和流体温度。修改后重新进入世界。

```json
{
  "mods": {"example": "示例模组"},
  "blocks": {"example:ruby_ore": {"hardness": 3, "blast": 15, "ore": true, "tool": "pickaxe", "tier": 2}},
  "tools": {"example:drill": {"tool": "pickaxe", "tier": 3}},
  "enchantPower": {"example:bookshelf": 2},
  "breeding": {"example:bird": ["minecraft:wheat_seeds"]},
  "fluids": {"example:oil_bucket": [320, "example"]},
  "enchantments": {"example:light_step": {"name": "轻盈", "description": "减少落地时受到的伤害。"}}
}
```
