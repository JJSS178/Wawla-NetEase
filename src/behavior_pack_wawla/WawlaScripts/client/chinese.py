# -*- coding: utf-8 -*-
# SPDX-License-Identifier: LGPL-2.1-only
# Wawla for NetEase, adapted 2026-12-31. See NOTICE.txt.
"""NetEase-specific labels used in addition to Wawla's zh_CN catalog."""
from WawlaScripts.common.values import utf8, leaf

STATES = {
    'age': '生长阶段', 'growth': '生长阶段', 'age_bit': '已生长', 'bite_counter': '已食用份数',
    'cardinal_direction': '朝向', 'facing_direction': '朝向', 'direction': '方向',
    'block_face': '附着面', 'vertical_half': '所在半部', 'placement_position': '放置位置',
    'axis': '轴向', 'pillar_axis': '柱体轴向', 'ground_sign_direction': '旋转方向',
    'liquid_depth': '液体深度', 'waterlogged_bit': '含水', 'falling': '下落中',
    'moisturized_amount': '湿度', 'composter_fill_level': '堆肥层数', 'height': '高度',
    'fill_level': '填充等级', 'cauldron_liquid': '容器液体', 'honey_level': '蜂蜜等级',
    'infiniburn_bit': '持续燃烧', 'extinguished': '已熄灭', 'lit': '已点燃',
    'minecraft:vertical_half': '所在半部', 'top_slot_bit': '上半部', 'upper_block_bit': '上半部',
    'upside_down_bit': '倒置', 'open_bit': '已开启', 'door_hinge_bit': '铰链在右侧',
    'in_wall_bit': '嵌入墙中', 'head_piece_bit': '床头', 'occupied_bit': '被占用',
    'lever_direction': '拉杆朝向', 'redstone_signal': '红石信号', 'repeater_delay': '中继器延迟',
    'output_subtract_bit': '减法模式', 'output_lit_bit': '正在输出', 'powered_bit': '已充能',
    'button_pressed_bit': '已按下', 'rail_direction': '铁轨方向', 'rail_data_bit': '铁轨已激活',
    'torch_facing_direction': '火把朝向', 'custom_appearance': '自定义外观',
    'item_frame_map_bit': '展示地图', 'item_frame_photo_bit': '展示照片',
    'persistent_bit': '持续存在', 'update_bit': '等待更新', 'attached_bit': '已连接',
    'stripped_bit': '已去皮', 'wood_type': '木材种类', 'stone_type': '石头种类',
    'dirt_type': '泥土种类', 'color': '颜色', 'old_log_type': '原木种类', 'new_log_type': '原木种类',
    'wall_post_bit': '墙柱', 'wall_connection_type_north': '北侧连接',
    'wall_connection_type_south': '南侧连接', 'wall_connection_type_east': '东侧连接',
    'wall_connection_type_west': '西侧连接', 'triggered_bit': '已触发', 'toggle_bit': '开关状态',
    'conditional_bit': '有条件', 'disarmed_bit': '已解除', 'drag_down': '向下牵引',
    'respawn_anchor_charge': '重生锚能量', 'cluster_count': '簇大小', 'portal_axis': '传送门轴向',
    'weirdo_direction': '楼梯朝向', 'bamboo_leaf_size': '竹叶大小', 'bamboo_stalk_thickness': '竹秆粗细',
    'sapling_type': '树苗种类', 'attachment': '附着方式', 'candles': '蜡烛数量', 'deprecated': '已弃用',
    'brewing_stand_slot_a_bit': '左侧有瓶子', 'brewing_stand_slot_b_bit': '中间有瓶子',
    'brewing_stand_slot_c_bit': '右侧有瓶子', 'huge_mushroom_bits': '巨型蘑菇纹理',
    'coral_fan_direction': '珊瑚扇朝向', 'coral_direction': '珊瑚朝向', 'end_portal_eye_bit': '已嵌入末影之眼',
    'multi_face_direction_bits': '附着面组合', 'rotation': '旋转角度', 'kelp_age': '海带生长阶段',
    'hanging': '悬挂', 'stability': '稳定度', 'stability_check': '检查稳定性', 'dead_bit': '已死亡',
    'sea_grass_type': '海草类型', 'covered_bit': '被覆盖', 'structure_block_type': '结构方块模式',
    'explode_bit': '引爆状态', 'suspended_bit': '悬空', 'cracked_state': '开裂程度',
    'turtle_egg_count': '海龟蛋数量', 'twisting_vines_age': '缠怨藤生长阶段',
    'vine_direction_bits': '藤蔓附着面', 'weeping_vines_age': '垂泪藤生长阶段',
}
OPTIONS = {
    'south': '南', 'north': '北', 'west': '西', 'east': '东', 'up': '上', 'down': '下',
    'top': '上半部', 'bottom': '下半部', 'none': '无', 'short': '矮', 'tall': '高',
    'up_north_south': '上方（南北）', 'up_east_west': '上方（东西）',
    'down_north_south': '下方（南北）', 'down_east_west': '下方（东西）',
    'true': '是', 'false': '否', 'lava': '熔岩', 'water': '水', 'powder_snow': '细雪',
    'oak': '橡木', 'spruce': '云杉木', 'birch': '白桦木', 'acacia': '金合欢木',
    'dark_oak': '深色橡木', 'jungle': '丛林木', 'stone': '石头', 'granite': '花岗岩',
    'diorite': '闪长岩', 'andesite': '安山岩', 'dirt': '泥土', 'coarse': '砂土',
    'white': '白色', 'orange': '橙色', 'magenta': '品红色', 'light_blue': '淡蓝色', 'yellow': '黄色',
    'lime': '黄绿色', 'pink': '粉红色', 'gray': '灰色', 'silver': '淡灰色', 'light_gray': '淡灰色',
    'cyan': '青色', 'purple': '紫色', 'blue': '蓝色', 'brown': '棕色', 'green': '绿色',
    'red': '红色', 'black': '黑色',
    'no_leaves': '无叶', 'small_leaves': '小叶', 'large_leaves': '大叶', 'thin': '细', 'thick': '粗',
    'x': '东西轴（X）', 'y': '垂直轴（Y）', 'z': '南北轴（Z）', 'standing': '直立', 'hanging': '悬挂',
    'side': '侧面', 'multiple': '多面', 'unknown': '未知', 'default': '默认', 'double_top': '高海草上半部',
    'double_bot': '高海草下半部', 'data': '数据', 'save': '保存', 'load': '加载', 'corner': '角落',
    'invalid': '无效', 'export': '导出', 'no_cracks': '未开裂', 'cracked': '有裂纹', 'max_cracked': '即将孵化',
    'one_egg': '1 枚', 'two_egg': '2 枚', 'three_egg': '3 枚', 'four_egg': '4 枚',
}
TILE_NAMES = {
    'Furnace': '熔炉', 'Smoker': '烟熏炉', 'BlastFurnace': '高炉', 'Skull': '头颅',
    'ItemFrame': '物品展示框', 'GlowItemFrame': '荧光物品展示框', 'MobSpawner': '刷怪笼',
    'Chest': '箱子', 'EnderChest': '末影箱', 'Jukebox': '唱片机', 'Beacon': '信标',
    'Barrel': '木桶', 'Hopper': '漏斗', 'BrewingStand': '酿造台', 'Sign': '告示牌',
    'Bed': '床', 'EnchantTable': '附魔台', 'ShulkerBox': '潜影盒',
}


def state_line(key, data, zh):
    label = utf8(key)
    if zh:
        label = STATES.get(label, STATES.get(leaf(label), label))
    if isinstance(data, bool):
        result = ('§a是' if data else '§c否') if zh else ('§atrue' if data else '§cfalse')
    elif zh and leaf(utf8(key)) == 'candles' and isinstance(data, (int, long)) and 0 <= data <= 3:
        result = '%d 支' % (data + 1)
    elif isinstance(data, basestring):
        text = utf8(data)
        if zh and leaf(utf8(key)) == 'torch_facing_direction' and text == 'top':
            result = '顶部'
        else:
            result = OPTIONS.get(text, text) if zh else text
    else:
        result = str(data)
    return '%s: %s' % (label, result)


def tile_description(key):
    translated = TILE_NAMES.get(leaf(key))
    return ('%s (%s)' % (translated, key)) if translated else key
