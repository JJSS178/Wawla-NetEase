# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""Jade-style overlay preferences, keeping the existing Wawla settings keys."""
MOD = 'WawlaNetease'
VERSION = '1.2.0'
CLIENT = 'WawlaClient'
SERVER = 'WawlaServer'
QUERY = 'WawlaLook'
REPLY = 'WawlaInfo'
HUD = 'WawlaTooltip'
INSPECT_RANGE = 8.0
STORE = 'wawla_preferences_v1'
LANGUAGES = ('简体中文', 'English', 'Deutsch', 'Español', 'Français', 'Polski', 'Русский', 'Svenska')

# Existing Wawla keys stay distinct from the new display options.
GROUPS = (
    ('扩展信息', (
        ('storage', '容器物品预览（潜行展开）'),
        ('vehicles', '运输矿车、漏斗矿车和运输船的物品'),
        ('workstations', '酿造台、营火、讲台、雕纹书架和附魔台等'),
        ('fluidstorage', '炼药锅和储罐液量'),
        ('energystorage', '机器储能'),
        ('customprogress', '其他模组提供的加工进度'),
        ('energy_detail', '仅潜行时显示额外储能'),
        ('fluid_detail', '仅潜行时显示额外储液'),
        ('waxed', '告示牌上蜡状态'),
        ('commands', '命令方块摘要（仅创造模式操作员）'),
        ('bees', '蜂巢的储蜜量与蜜蜂数量'),
        ('note', '音符盒的音高和乐器'),
        ('effects', '生物状态效果与剩余时间'),
        ('owner', '已驯服动物的主人'),
        ('timers', '产卵、转化与复制倒计时'),
        ('drops', '地面掉落物名称与数量'),
        ('focus_enchants', '掉落物、展示框和雕纹书架的附魔信息'),
        ('painting', '画作信息'),
        ('falling', '下落方块名称和图标'),
        ('position', '目标坐标'),
        ('relative', '按住 Ctrl 时改为相对坐标（需开启目标坐标）'),
        ('face', '方块命中面'),
        ('distance', '与目标的距离'),
    )),
    ('方块', (
        ('breakprogress', '挖掘进度条'),
        ('breakprogress.percent', '同时显示挖掘百分比'),
        ('toolicons', '标题旁显示推荐工具和采集判断'),
        ('effective', '无需特定工具时也推荐高效工具'),
        ('toolline', '推荐工具另起一行'),
        ('toolcreative', '创造模式下也显示工具提示'),
        ('unbreakable', '显示无法破坏的提示'),
        ('hardness', '方块硬度'),
        ('blastres', '抗爆能力'),
        ('harvestable', '采集判断'),
        ('harvestable.oresOnly', '仅矿石显示采集文字'),
        ('harvestable.showHarvestable', '显示能否采集'),
        ('harvestable.showCorrectTier', '工具等级不足时提示等级'),
        ('harvestable.showCorrectTool', '工具不对时提示工具'),
        ('enchpower', '书架等方块的附魔点数'),
        ('skulls', '玩家头颅的主人'),
        ('itemframes', '展示框中的物品'),
    )),
    ('熔炉', (
        ('furnace', '熔炉详情'),
        ('furnace.input', '输入物品'),
        ('furnace.fuel', '燃料'),
        ('furnace.output', '输出物品'),
        ('furnace.burntime', '剩余燃烧时间'),
    )),
    ('生物与实体', (
        ('animals', '动物繁殖与成长'),
        # 2.6.275 reads the two flags in this order for negative / positive age.
        ('animals.showBreedingCooldown', '幼崽成长时间'),
        ('animals.showGrowingCooldown', '繁殖冷却时间'),
        ('animals.showBreedingItem', '手中物品可用于繁殖时提示'),
        ('tameable', '可驯服生物'),
        ('tameable.showTamed', '已驯服'),
        ('tameable.showSitting', '坐下待命'),
        ('armor', '护甲值'),
        ('equipment', '装备'),
        ('equipment.requireSneak', '仅潜行时查看装备'),
        ('equipment.enchantmentStar', '用紫色星标标记附魔装备'),
        ('horses', '马匹属性'),
        ('horses.jump', '跳跃能力'),
        ('horses.speed', '速度'),
        ('professions', '村民、僵尸村民和女巫的职业'),
        ('exp', '经验球的经验值'),
        ('tnt', '点燃的 TNT 倒计时'),
    )),
    ('物品提示', (
        ('enchdesc', '附魔书说明'),
        ('enchdesc.showOwner', '附魔来源'),
        ('fluidcontainer', '流体容器'),
        ('fluidcontainer.showTemp', '温度（开尔文）'),
        ('fluidcontainer.showOwner', '流体来源'),
    )),
    ('创造模式调试', (
        ('debugTiles', '方块及方块实体调试信息'),
        ('debugEntities', '实体调试信息，潜行展开 NBT'),
    )),
)
OVERLAY = (
    ('show', '显示提示框'),
    ('hold', '仅按住数字小键盘 1 时显示（键鼠）'),
    ('dark', '深灰主题（关闭使用原紫色边框）'),
    ('square', '直角边框'),
    ('hidetab', '查看玩家列表时隐藏提示框'),
    ('hidedebug', '打开 F3 信息时隐藏提示框'),
    ('showblocks', '显示方块'),
    ('lite', '精简模式（潜行查看详情）'),
    ('verbose', '始终展开采集、熔炉和马匹的补充文字'),
    ('showitem', '显示目标图标'),
    ('centericon', '目标图标垂直居中'),
    ('showents', '实体信息'),
    ('showbosses', '显示首领信息'),
    ('showhp', '生命值'),
    ('fractions', '生命值保留小数'),
    ('statusicons', '用护甲图标显示防御值'),
    ('meters', '作物、蜂巢和酿造等进度条'),
    ('modname', '模组名称'),
    ('itemmodname', '背包物品提示中的模组名称'),
    ('liquid', '显示水和熔岩'),
    ('sourceonly', '仅显示流体源块'),
    ('metadata', '方块标识符与附加值'),
    ('showstates', '方块状态'),
    ('showcrop', '作物成熟度'),
    ('redstone', '红石、拉杆、中继器与比较器'),
    ('special', '刷怪笼和唱片机'),
    ('silverfish', '将虫蚀方块伪装为普通方块'),
    ('furnacedisplay', '熔炉和机器的物品图标、进度图示'),
    ('avaritia', '无尽贪婪机器进度'),
    ('projecte', '等价交换机器进度'),
    ('advanced', '高级提示（创造模式）'),
    ('booksAlways', '始终展开附魔书说明'),
)
# Store actual percentages. Only the native slider uses a zero-based position.
SLIDERS = (
    ('x', '水平位置（从左到右）', 50, 0, 100),
    ('y', '垂直位置（从上到下）', 1, 0, 100),
    ('alpha', '底色不透明度（从透明到不透明）', 80, 0, 100),
    ('scale', '提示框大小（从小到大）', 100, 50, 200),
)
# Native text fields below the display toggles. The four position/appearance
# sliders keep their own editable percentages at the very top.
NUMBERS = (
    ('preview', '容器平时显示的物品种类（0–54）', 9, 0, 54),
    ('expanded', '潜行时显示的物品种类（0–54）', 54, 0, 54),
    ('named_limit', '显示物品名称的种类上限（0–9）', 5, 0, 9),
    ('item_columns', '每行物品数（3–27）', 9, 3, 27),
    ('heart_columns', '每行红心数（5–30）', 10, 5, 30),
    ('heart_limit', '生命上限超过此值时用数字（0–100）', 40, 0, 100),
    ('armor_limit', '护甲超过此值时用数字（0–100）', 40, 0, 100),
)
SWITCHES = OVERLAY + tuple(row for title, rows in GROUPS for row in rows)
OFF = frozenset(('hardness', 'blastres', 'metadata', 'liquid', 'showstates', 'advanced', 'booksAlways',
                 'relative', 'hold', 'square', 'hidedebug',
                 'position', 'face', 'distance', 'lite', 'verbose', 'sourceonly', 'centericon',
                 'fractions', 'toolline', 'unbreakable', 'toolcreative', 'energy_detail', 'fluid_detail'))


def preferences(stored=None, touch=False):
    """Ignore keys from other versions and clamp imported slider values."""
    data = stored if isinstance(stored, dict) else {}
    out = {}
    for key, _ in SWITCHES:
        default = touch if key == 'booksAlways' else key not in OFF
        value = data.get(key, default)
        out[key] = bool(value) if isinstance(value, (bool, int, long)) else default
    for key, _, default, minimum, maximum in SLIDERS + NUMBERS:
        value = data.get(key, default)
        if type(value) in (int, long, float) and -1.e20 < value < 1.e20:
            out[key] = max(minimum, min(maximum, int(value + .5)))
        else:
            out[key] = default
    language = data.get('language')
    out['language'] = language if isinstance(language, (int, long)) and 0 <= language < len(LANGUAGES) else 0
    return out
