# -*- coding: utf-8 -*-
"""Draw original small UI sprites. Run on the workstation with Python 2 + Pillow."""
import os
import json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw

RP = os.path.join(ROOT, 'src', 'resource_pack_wawla')
PNG = 'textures/wawla/'
ART = os.path.join(RP, PNG)
if not os.path.isdir(ART):
    os.makedirs(ART)


def save(name, im):
    im.save(os.path.join(ART, name + '.png'))


def heart(half):
    # Two inset lobes, a white highlight and a dark lower bevel.
    pattern = ['.##..##.', '#ss##ss#', '#swssss#', '#ssssss#',
               '.#ssss#.', '..#ss#..', '...##...']
    im = Image.new('RGBA', (8, 8))
    for y, row in enumerate(pattern):
        for x, p in enumerate(row):
            if p == '.':
                continue
            color = (15, 2, 9, 255)
            if p != '#':
                color = (65, 43, 49, 255)
                if x < half * 4:
                    color = (255, 178, 162, 255) if p == 'w' else (238, 33, 49, 255)
                    if y >= 4:
                        color = (204, 16, 39, 255)
            im.putpixel((x, y), color)
    save('heart%d' % half, im)


def symbol(name, lines, palette):
    im = Image.new('RGBA', (len(lines[0]), len(lines)))
    d = ImageDraw.Draw(im)
    for y, row in enumerate(lines):
        for x, pixel in enumerate(row):
            if pixel in palette:
                d.point((x, y), fill=palette[pixel])
    save(name, im)


def equipment():
    for amount in (1, 2):
        rows = ['.##..##.', '#ww##ww#', '#wswwsw#', '#sswsss#', '##ssds##', '.#ssds#.', '.#ddds#.', '.######.']
        if amount == 1:
            rows = [row[:4]+''.join('x' if ch in 'wsd' else ch for ch in row[4:]) for row in rows]
        symbol('armor%d' % amount, rows, {'#': '#10161c', 'w': '#ffffff', 's': '#d5e6ed',
                                           'd': '#9baebf', 'x': '#48535d'})
    symbol('yes', ['......##', '.....#g#', '....#gg#', '#..#gg#.', '#g#gg#..', '#ggg#...',
                   '.#g#....', '..#.....'], {'#':'#14301f', 'g':'#63ff72'})
    symbol('no', ['.#....#.', '#r#..#r#', '.#r##r#.', '..#rr#..', '..#rr#..',
                  '.#r##r#.', '#r#..#r#', '.#....#.'], {'#':'#440f14', 'r':'#ff575a'})


def pack_icon():
    im = Image.new('RGB', (32, 32), '#110f1e')
    draw = ImageDraw.Draw(im)
    draw.rectangle((1, 1, 30, 30), outline='#4e3599')
    draw.rectangle((2, 2, 29, 29), outline='#211841')
    draw.polygon([(5, 11), (15, 6), (26, 11), (16, 16)], fill='#a989ff')
    draw.polygon([(5, 12), (15, 17), (15, 26), (5, 21)], fill='#6044c3')
    draw.polygon([(16, 17), (26, 12), (26, 21), (16, 26)], fill='#382269')
    for x, y, color in [(9, 15, '#8062e0'), (8, 18, '#4b318b'), (11, 20, '#5239ac'),
                        (19, 19, '#5d37a6'), (23, 16, '#482d82'), (15, 9, '#d4c1ff')]:
        draw.rectangle((x,y,x+1,y+1),fill=color)
    for i in (0, 1):
        for j in (0, 1):
            x, y, a, b = (26 if i else 5), (26 if j else 5), (-4 if i else 4), (-4 if j else 4)
            draw.line([(x+a, y), (x, y), (x, y+b)],fill='#e8e2ff')
    for x, y, color in ((16, 16, '#231738'), (15, 15, '#fffdf9')):
        draw.rectangle((x-3, y, x+3, y+1), fill=color)
        draw.rectangle((x, y-3, x+1, y+3), fill=color)
    icon = im.resize((128, 128), Image.NEAREST)
    save('badge', icon)
    for pack in ('behavior', 'resource'):
        icon.save(os.path.join(ROOT, 'src', pack+'_pack_wawla', 'pack_icon.png'))


def arrow(name, ink, border):
    im = Image.new('RGBA', (28, 16))
    d = ImageDraw.Draw(im)
    for i, color in ((0, border), (1, ink)):
        d.polygon([(1+i, 5+i), (17+i, 5+i), (17+i, i), (25-i, 8),
                   (17+i, 15-i), (17+i, 11-i), (1+i, 11-i)], fill=color)
    save(name, im)


def sprites():
    for i in range(3):
        heart(i)
    equipment()
    arrow('arrow', '#69636e', '#241e2b')
    arrow('arrow_fill', '#fffcda', '#c99232')
    for key, colors in (('meter_base', ('#060709', '#25272a', '#323438', '#414346', '#111215')),
                        ('crop_fill', ('#cdff80', '#8adb48', '#508c27')),
                        ('energy_fill', ('#ffaca0', '#ff574a', '#c42c29')),
                        ('magic_fill', ('#eac7ff', '#bc89ff', '#8450ce')),
                        ('honey_fill', ('#fff099', '#ffbf35', '#ee8419')),
                        ('water_fill', ('#a3edff', '#4dabfa', '#246bc8')),
                        ('meter_fill', ('#aeffed', '#47e6d1', '#12a7a3'))):
        strip = Image.new('RGB', (1,len(colors)))
        pen = ImageDraw.Draw(strip)
        for y, color in enumerate(colors):
            pen.point((0,y),fill=color)
        save(key, strip)
    for key, color in (('base', '#100010'), ('upper', '#5000ff'), ('lower', '#28007f'),
                       ('dark_base', '#131313'), ('dark_upper', '#383838'), ('dark_lower', '#242424'),
                       ('break_ok', '#ffffff'), ('break_bad', '#ff3838')):
        save(key, Image.new('RGB', (1, 1), color))
    im = Image.new('RGB', (1, 64))
    for i in range(64):
        im.putpixel((0,i),(80 - 40*i//63,0,255 - 128*i//63))
    save('gradient', im)
    for i in range(64):
        gray = 56 - 20*i//63
        im.putpixel((0, i), (gray, gray, gray))
    save('dark_gradient', im)
    pack_icon()


def node(kind, wh, z, **props):
    props.update(type=kind, size=wh, layer=z, anchor_from='top_left', anchor_to='top_left')
    return props


def label():
    return node('label', [120, 11], 5, color=[0.628, 0.628, 0.628], shadow=True, localize=False,
                font_type='default', text_alignment='left', text='', visible=False)


def image(name, size, layer):
    return node('image', size, layer, texture=PNG + name, keep_ratio=False, visible=False)


def hud():
    elements = []
    def add(name, props):
        elements.append({name: props})
    for name, path in (('fill','base'),('cap','base'),('foot','base'),('top','upper'),
                       ('bottom','lower'),('left','gradient'),('right','gradient')):
        add(name, image(path, [2,2], 1 if path=='base' else 2))
    for k in ('icon','in0','in1','in2','tool','badge'):
        add(k, node('custom', [16,16], 3, renderer='inventory_item_renderer', visible=False))
    add('check', image('yes', [8,8], 5))
    add('breaking', image('break_ok', [30,1], 5))
    # ModPC reserves 250 entries in its control-tree traversal stack.
    # Keep the two large pools in separate, panel-local coordinate spaces.
    grid = []
    for k in range(54):
        grid.append({'stack%d'%k:node('custom', [16,16],3, renderer='inventory_item_renderer',visible=False)})
        c = label()
        c.update(text_alignment='right', size=[20,11], color=[1,1,1])
        grid.append({'amount%d'%k:c})
    add('grid', node('panel',['100%','100%'],2,controls=grid))
    for k in range(9):
        add('small%d'%k, node('custom', [10,10],3, renderer='inventory_item_renderer',visible=False))
        add('caption%d'%k, label())
    for k in range(3):
        c = label()
        c.update(text_alignment='right', size=[20,11], color=[1,1,1])
        add('n%d'%k, c)
    for k in ('arrow', 'arrow_fill'):
        add(k, image(k, [28,16], 4 if k=='arrow_fill' else 3))
    add('meter_base', image('meter_base',[92,5],3))
    add('meter_fill', image('meter_fill',[90,3],4))
    for k in range(3):
        add('gauge%d'%k, label())
        add('gauge%d_base'%k, image('meter_base',[108,5],3))
        add('gauge%d_fill'%k, image('meter_fill',[106,3],4))
    status = []
    for k in range(50):
        status.append({'h%d'%k:image('heart0',[8,8],3)})
        status.append({'a%d'%k:image('armor2',[8,8],3)})
    add('status',node('panel',['100%','100%'],2,controls=status))
    for i in range(24):
        add('r%d'%i,label())
    panel = node('panel',[90,30],20,controls=elements,visible=False)
    debug = label()
    debug.update(offset=[3, 4], size=[230, 12], text='[Wawla] 信息引擎：§6网易 ModSDK')
    content = node('panel',['100%','100%'],1,controls=[{'wawla_box':panel}, {'wawla_engine':debug}])
    ui = {'namespace':'wawla_display', 'content':content, 'hud@common.base_screen':{
          'absorbs_input':False,'should_steal_mouse':False,'is_showing_menu':False,
          'always_accepts_input':False,'render_game_behind':True,'render_only_when_topmost':False,
          '$screen_content':'wawla_display.content','load_screen_immediately':True,'$screen_animations':[]}}
    with open(os.path.join(RP,'ui','wawla.json'),'wb') as out:
        json.dump(ui,out,indent=2,sort_keys=True,separators=(',', ': '))
        out.write('\n')


if __name__=='__main__':
    sprites()
    hud()
