# -*- coding: utf-8 -*-
import os
import ast
import json
import uuid
from test_support import Case, Obj, ROOT, SRC, BP, RP, read_json, read, client, enums, item, brief
from WawlaScripts.client.hud import Tooltip
from WawlaScripts.client.layout import split_line, width, frame, bounds, LIMIT, LINE, pixels
from WawlaScripts.client.cards import Card
from WawlaScripts.client.recipes import Recipes
from WawlaScripts.client.settings import Settings, ui_id, SCROLL
from WawlaScripts.client.system import Overlay, key_caption, dingdongji_info
from WawlaScripts.client.targeting import Picking
from WawlaScripts.client.inventory import (ROOT as UI_ROOT, Slot, InventoryTips, slot_paths, player_index,
                                           caption, HOVER, TIP, ICON)
from WawlaScripts.client.items import MARK
from WawlaScripts.config import STORE, SWITCHES, LANGUAGES, SLIDERS, OVERLAY, GROUPS, NUMBERS, preferences
from WawlaScripts.common.values import plain


class DingDongJiTests(Case):
    def setUp(self):
        Case.setUp(self)
        self.previous = getattr(client, 'GetSystem', None)
        self.calls = []
        self.target = Obj(entity=True, address='kitten_id', name='minecraft:cat')
        self.card = Card('雪团', 'Minecraft')
        self.card.lines.append('成长时间')
        self.card.hearts = (2, 2)

    def tearDown(self):
        if self.previous is None:
            del client.GetSystem
        else:
            client.GetSystem = self.previous

    def test_absent_or_older_addon_does_not_change_normal_card(self):
        for source in (None, Obj()):
            client.GetSystem = lambda ns, system: source
            dingdongji_info(self.card, self.target, self.p)
            self.assertEqual(self.card.lines, ['成长时间'])
            self.assertEqual(self.card.hearts, (2, 2))
        client.GetSystem = lambda *args: self.calls.append(args)
        self.target.name = 'minecraft:pig'
        dingdongji_info(self.card, self.target, self.p)
        self.assertFalse(self.calls)

    def test_provider_uses_selected_target_and_respects_settings(self):
        def details(entity, name, chinese):
            self.calls.append((entity, name, chinese))
            return {'lines':['受寒 0:14 / 3:00'], 'frozen':name=='js_ddj:frozen_cat',
                    'item':'js_ddj:dingdongji'}
        client.GetSystem = lambda ns, system: (Obj(GetWawlaInfo=details)
                           if (ns, system)==('js_ddj','Sleep') else None)
        dingdongji_info(self.card, self.target, self.p)
        self.assertEqual(self.calls[0], ('kitten_id', 'minecraft:cat', True))
        self.assertEqual(self.card.lines, ['受寒 0:14 / 3:00', '成长时间'])
        self.assertEqual(self.card.hearts, (2,2))
        self.assertEqual(self.card.icon, {'id':'js_ddj:dingdongji', 'aux':0})
        self.p.update(showitem=False, modname=False, language=1)
        self.target.name = 'js_ddj:frozen_cat'
        card = Card('冻猫', 'Minecraft')
        card.hearts = (2,)
        dingdongji_info(card, self.target, self.p)
        self.assertEqual(self.calls[-1], ('kitten_id', 'js_ddj:frozen_cat', False))
        self.assertFalse(card.icon)
        self.assertFalse(card.hearts)
        self.assertFalse(card.source)

    def test_beam_tracks_real_victim_only_while_in_inspection_range(self):
        picker = Picking.__new__(Picking)
        picker.player = 'me'
        picker.chosen = None
        picker.special = {}
        picker.game = Obj(HasEntity=lambda key:key=='victim')
        picker.location = Obj(GetPos=lambda:(0.,1.,0.))
        picker.camera = Obj(PickFacing=lambda:{})
        picker.cf = Obj(CreatePos=lambda key:Obj(GetPos=lambda:(0.,1.,distance)),
                        CreateEngineType=lambda key:Obj(GetEngineTypeStr=lambda:'minecraft:warden'))
        self.p.update(showents=True,liquid=False)
        client.GetSystem = lambda *args:Obj(GetWawlaHit=lambda:'victim')
        distance = 3.
        self.assertEqual(picker.pick(4,self.p).address,'victim')
        distance = 8.01
        self.assertIsNone(picker.pick(6,self.p))
        distance = 3.
        self.p['showents']=False
        self.assertIsNone(picker.pick(8,self.p))
        self.p['showents']=True
        for addon in (None,Obj(),Obj(GetWawlaHit=lambda:None),Obj(GetWawlaHit=lambda:'me')):
            client.GetSystem = lambda *args:addon
            self.assertIsNone(picker.pick(10,self.p))


class SettingControl(object):
    def __init__(self):
        self.values = {}
        self.callbacks = {}
        self.sliders = {}

    def Clear(self):
        self.values.clear()
        self.callbacks.clear()
        self.sliders.clear()

    def AddButton(self,key,caption,text,call):
        self.callbacks[key]=call

    def AddText(self, key, caption):
        self.values[key]=caption

    def AddToggle(self,key,caption,call,priority,default):
        self.values[key]=default
        self.callbacks[key]=call

    def AddSlider(self,key,caption,maximum,call,priority,default):
        self.sliders[key]={'step':maximum,'name':caption}
        self.AddToggle(key,caption,call,priority,default)

    def GetSettingsControl(self,key):
        return self.sliders.get(key)

    def GetSliderValue(self,key):
        return self.values.get(key)

    def AddDropDown(self,key,caption,options,call,priority,default):
        self.AddToggle(key,caption,call,priority,default)

    AddInput=AddToggle
    GetInputValue=GetSliderValue
    GetToggleValue=GetSliderValue

    def SetToggleValue(self,key,value):
        self.values[key]=value

    SetSliderValue=SetToggleValue
    SetDropDownValue=SetToggleValue
    SetInputValue=SetToggleValue


class SettingsTests(Case):
    def setUp(self):
        Case.setUp(self)
        client.GetTopUI=lambda:'hud_screen'
        self.db={}
        self.ui=SettingControl()
        self.opened=[]
        window=Obj(RegisterSettingInst=lambda *args:self.ui, OpenSettingUI=lambda:self.opened.append(1) or True)
        save=Obj(GetConfigData=lambda key,glob:self.db.get(key),
                 SetConfigData=lambda key,data,glob:self.db.update({key:dict(data)}))
        self.factory=Obj(CreateNeteaseWindow=lambda level:window,CreateConfigClient=lambda level:save)
        self.options=Settings(self.factory,'level',False)
        self.assertTrue(self.options.register())

    def test_unique_settings(self):
        controls = [ui_id(k) for k in self.options.prefs]
        self.assertEqual(len(controls),len(set(controls)))
        registered = set()
        for page in range(len(GROUPS)+1):
            self.options.build_page(page)
            self.assertLessEqual(len(set(self.ui.callbacks) | set(self.ui.values)),60)
            registered.update(self.ui.values)
        self.assertTrue(set(controls).issubset(registered))
        self.options.build_page(0)
        self.assertTrue(self.options.open())
        self.assertEqual([1],self.opened)

    def test_every_toggle_persists_and_resets(self):
        for page, rows in enumerate([OVERLAY]+[rows for _,rows in GROUPS]):
            self.options.build_page(page)
            for name, _ in rows:
                entry=ui_id(name)
                new=not self.p[name]
                self.ui.callbacks[entry](entry,new)
                self.assertEqual(new,self.db[STORE][name])
        self.options.build_page(0)
        fresh=Settings(self.factory,'level',False)
        self.assertEqual(self.options.prefs,fresh.prefs)
        self.ui.callbacks['wa_reset']('wa_reset',None)
        self.assertEqual(self.p,self.db[STORE])
        self.assertEqual(self.p,self.options.prefs)
        self.assertEqual(LANGUAGES[0],self.ui.values['wa_language'])
        for page, (_,rows) in enumerate(GROUPS,1):
            self.options.build_page(page)
            for name,_ in rows:
                self.assertEqual(self.p[name], self.ui.values[ui_id(name)])

    def test_real_float_callback_and_language(self):
        self.ui.callbacks['wa_x']('wa_x',33.0)
        self.assertEqual(33,self.db[STORE]['x'])
        self.ui.callbacks['wa_language']('wa_language',1)
        self.assertEqual(1,self.options.prefs['language'])
        self.ui.callbacks['wa_language']('wa_language',u'简体中文')
        self.assertEqual(0,self.options.prefs['language'])
        self.options.changed('wa_unknown',17)
        self.assertNotIn('unknown',self.options.prefs)

    def check_slider(self,key,percent):
        control=ui_id(key)
        minimum=50 if key=='scale' else 0
        self.assertEqual(percent,self.options.prefs[key])
        self.assertEqual(percent-minimum,self.ui.GetSliderValue(control))
        title=dict((row[0],row[1]) for row in SLIDERS)[key]
        rendered=self.ui.sliders[control]['name'].replace('%%','%')
        self.assertEqual('%s  %d%%' % (title,percent),plain(rendered))

    def test_slider_labels_values_and_defaults(self):
        self.assertEqual({'wa_x':101,'wa_y':101,'wa_alpha':101,'wa_scale':151},
                         dict((k,v['step']) for k,v in self.ui.sliders.items()))
        for key,value in (('x',50),('y',1),('alpha',80),('scale',100)):
            self.check_slider(key,value)
        self.assertIn('提示框大小',self.ui.sliders['wa_scale']['name'])
        self.assertFalse(any(key.endswith('_caption') for key in self.ui.values))

    def test_slider_drag_restore_and_reset(self):
        for key,offset in (('x',73),('y',19),('alpha',42),('scale',75)):
            k=ui_id(key)
            self.ui.SetSliderValue(k,offset)
            self.ui.callbacks[k](k,float(offset))
            expected=offset+(50 if key=='scale' else 0)
            self.check_slider(key,expected)
            self.assertEqual(expected,self.db[STORE][key])
        self.options=Settings(self.factory,'level',False)
        self.options.open()
        for key,value in (('x',73),('y',19),('alpha',42),('scale',125)):
            self.check_slider(key,value)
        self.ui.callbacks['wa_reset']('wa_reset')
        for key,value in (('x',50),('y',1),('alpha',80),('scale',100)):
            self.check_slider(key,value)
        self.assertEqual(self.p,self.db[STORE])

    def test_every_scale_step_and_invalid_values(self):
        for step in range(151):
            self.ui.SetSliderValue('wa_scale',step)
            self.options.changed('wa_scale',float(step))
            self.check_slider('scale',50+step)
        before=self.options.revision
        for bad in (float('nan'),float('inf'),None,True,'50%'):
            self.options.changed('wa_scale',bad)
            self.check_slider('scale',200)
        self.assertEqual(before,self.options.revision)
        for step,value in ((-12,50),(2.51,53),(42.49,92),(151,200)):
            self.options.changed('wa_scale',step)
            self.assertEqual(value,self.options.prefs['scale'])

    def test_upgrade_preserves_old_preferences(self):
        self.db[STORE]={'x':0,'y':100,'alpha':0,'showhp':False,'language':2}
        self.options=Settings(self.factory,'level',False)
        self.options.open()
        for key,value in (('x',0),('y',100),('alpha',0),('scale',100)):
            self.check_slider(key,value)
        self.assertFalse(self.options.prefs['showhp'])
        self.assertEqual(2,self.options.prefs['language'])
        for value,expected in ((23,50),(126.7,127),(312,200),(float('nan'),100),('204',100),(False,100)):
            self.assertEqual(expected,preferences({'scale':value})['scale'])

    def test_placement_and_numeric_input(self):
        from WawlaScripts.client.settings import SLIDER_INFO
        self.assertEqual([2,3,4,5],[SLIDER_INFO[k][3] for k in ('x','y','alpha','scale')])
        edits=[]
        box=Obj(SetEditText=edits.append)
        opts=self.options
        opts.set_input('scale',box)
        self.assertEqual(['100'],edits)
        for text in ('','1','12'):
            opts.read_input('scale',box,False,text)
        self.assertEqual(['100'],edits)
        self.assertEqual(0,opts.revision)
        opts.read_input('scale',box,False,'125')
        self.check_slider('scale',125)
        self.assertEqual(125,self.db[STORE]['scale'])
        opts.read_input('scale',box,True,'125')
        self.assertEqual(1,opts.revision)
        for text in ('','bad','2.5','-12','2000'):
            opts.read_input('scale',box,True,text)
            self.assertEqual('125',edits[-1])
        for text,expected in (('2',50),('250',200),('099',99)):
            opts.read_input('scale',box,True,text)
            self.check_slider('scale',expected)
            self.assertEqual(str(expected),edits[-1])
        for k in ('x','y','alpha'):
            for text,expected in (('0',0),('100',100),('300',100),('2',2)):
                opts.read_input(k,box,True,text)
                self.check_slider(k,expected)

    def test_visible_native_labels_and_reset_in_both_input_modes(self):
        paths={}
        root=['/scroll_mouse/content']
        paths[SCROLL]=Obj(asScrollView=lambda:Obj(GetScrollViewContentPath=lambda:root[0]))
        client.GetTopUI=lambda:'setting_screen'
        client.GetTopUINode=lambda:Obj(GetBaseUIControl=paths.get)
        for mode in ('scroll_mouse','scroll_touch'):
            root[0]='/'+mode+'/content'
            for i, (key,title,default,minimum,_) in enumerate(SLIDERS):
                row=root[0]+'/config_item%d'%(2+i)
                label=Control()
                label.value=self.ui.sliders[ui_id(key)]['name'].replace('%%','%')
                label.GetText=lambda c=label:c.value
                paths[row+'/title_panel/label']=label
                thumb=Control()
                thumb.SetSliderValue=thumb.SetText
                paths[row+'/value_panel/slider_panel/slider']=Obj(asSlider=lambda c=thumb:c)
                self.options.changed(ui_id(key),75)
                self.assertEqual('%s  §b%d%%§r'%(title,minimum+75),label.value.replace('%%','%'))
                self.assertEqual(0,thumb.calls)
                self.options.reset('wa_reset')
                self.assertEqual('%s  §b%d%%§r'%(title,default),label.value.replace('%%','%'))
                self.assertEqual(default-minimum,thumb.value)
                label.value='其他模组的设置'
                self.options.changed(ui_id(key),50)
                self.assertEqual('其他模组的设置',label.value)
        client.GetTopUINode=lambda:None
        self.options.changed('wa_scale',88)
        self.assertEqual(138,self.db[STORE]['scale'])

    def test_keybinds_and_ui_context(self):
        obj=Overlay.__new__(Overlay)
        obj.ready=True
        obj.enums=enums
        obj.debug_key=obj.chord=obj.down=obj.debug_info=False
        obj.sneak=67
        obj.settings=self.options
        def key(code,held=1,screen='hud_screen'):
            obj.key({'key':str(code),'isDown':str(held),'screenName':screen})
        key(96)
        self.assertEqual([1],self.opened)
        key(97)
        self.assertFalse(self.options.prefs['show'])
        key(98)
        self.assertTrue(self.options.prefs['liquid'])
        key(97,1,'inventory_screen')
        self.assertFalse(self.options.prefs['show'])
        key(67,1,'inventory_screen')
        self.assertTrue(obj.down)
        key(67,0,'inventory_screen')
        self.assertFalse(obj.down)
        self.assertEqual('C',key_caption(67))
        key(114)
        key(72)
        key(114,0)
        self.assertTrue(self.options.prefs['advanced'])
        self.assertFalse(obj.debug_info)
        key(114)
        key(114,0)
        self.assertTrue(obj.debug_info)


class Bridge(Case):
    def setUp(self):
        Case.setUp(self)
        self.query=[]
        self.opens=[]
        self.recipes=Recipes()
        self.entry=Obj(key='minecraft:furnace')
        self.panel=Obj(ui=None)
        self.ctrl=Obj(destroyed=False,suspended=False,recipeOpen=False,recipeSwitching=lambda:False,
                      inventoryClosing=False,settings=Obj(opened=False),
                      showSidebarRecipes=lambda e, mode:self.query.append((e.key,mode)))
        self.jei=Obj(panel=self.panel,catalog=Obj(find=lambda key:self.entry if key==self.entry.key else None))
        client.GetSystem=lambda ns,sys:self.jei
        client.OpenInventoryGui=lambda category:self.opens.append(category)

    def test_absent_or_unknown_does_nothing(self):
        self.recipes.open(brief('unregistered'),'result',0)
        self.jei=None
        self.recipes.open(brief('furnace'),'input',10)
        self.assertEqual([],self.opens)
        self.assertIsNone(self.recipes.pending)

    def test_waits_for_cold_inventory(self):
        self.recipes.open(brief('furnace'),'result',0)
        self.assertEqual(['items'],self.opens)
        for tick in xrange(17):
            self.recipes.tick('hud_screen',tick)
        self.recipes.tick('inventory_screen',17)
        self.panel.ui=self.ctrl
        for tick in xrange(18,30):
            self.recipes.tick('inventory_screen',tick)
        self.assertEqual([('minecraft:furnace','result')],self.query)
        self.assertIsNone(self.recipes.pending)
        self.assertIsNone(self.recipes.controller)

    def test_no_late_query_on_close_or_other_screen(self):
        self.recipes.open(brief('furnace'),'input',1)
        self.recipes.tick('inventory_screen',2)
        self.recipes.tick('hud_screen',3)
        self.assertIsNone(self.recipes.pending)
        self.recipes.open(brief('furnace'),'input',10)
        self.recipes.tick('chat_screen',11)
        self.assertIsNone(self.recipes.pending)
        self.recipes.open(brief('furnace'),'input',30)
        self.recipes.tick('inventory_screen',120)
        self.assertIsNone(self.recipes.pending)
        self.assertFalse(self.query)

    def test_replacement_controller_and_uses(self):
        self.recipes.open(brief('furnace'),'input',0)
        self.panel.ui=self.ctrl
        self.recipes.tick('inventory_screen',3)
        self.panel.ui=Obj(**dict(self.ctrl.__dict__))
        self.recipes.tick('inventory_screen',7)
        self.assertFalse(self.query)
        self.recipes.tick('inventory_screen',11)
        self.assertEqual([('minecraft:furnace','input')],self.query)


class NativeSlots(Case):
    def test_missing_screen_during_transition(self):
        inv=InventoryTips(self.tips,self.items)
        inv.switch('inventory_screen')
        self.assertTrue(inv.watch)
        inv.tick(None,False,False,'Shift')
        self.assertFalse(inv.watch)
        self.assertFalse(inv.cells)
        inv.switch('inventory_screen_pocket')
        self.assertTrue(inv.watch)

    def test_player_slot_numbering(self):
        for path,expected in (('hotbar_grid_item1',0),('inventory_grid_item1',9),
                              ('/grid/inventory_item27',35),('hotbar_item9',8),
                              ('othergrid_item12',None),('creative_item13',None),
                              ('/inventory/inventory_panel/pocket_ui_container_item30',29)):
            self.assertEqual(expected,player_index(path))

    def test_caption_serde_and_transitions(self):
        for raw in ({'#hover_text':u'水桶'}, json.dumps({'#hover_text':u'水桶'})):
            self.assertEqual('水桶',caption(Obj(GetPropertyBag=lambda:raw)))
        for raw in ('{',None,'[]',{},[]):
            self.assertEqual('',caption(Obj(GetPropertyBag=lambda:raw)))

    def test_slot_discovery_avoids_child_renderers(self):
        grid = UI_ROOT+'/inventory_grid'
        children = {UI_ROOT:['inventory_grid','selected_item_details_factory','sidebar'],
                    grid:['inventory_item1','inventory_item2'],
                    grid+'/inventory_item1':['item_cell','item_button_ref'],
                    grid+'/inventory_item2':['item_cell','item_button_ref']}
        node = Obj(GetChildrenName=lambda path:children[path])
        found, roots, grids = slot_paths(node)
        self.assertEqual(2,len(found))
        self.assertEqual([UI_ROOT],roots)
        self.assertEqual(2,grids[grid])

    def test_native_hover_idempotent_and_restores(self):
        base=UI_ROOT+'/hotbar_item1'
        info={'#hover_text':'附魔书\n锋利 III'}
        icon=Obj(GetUiItem=lambda:item('enchanted_book'),GetGlobalPosition=lambda:(1,1),GetSize=lambda:(16,16))
        tip=Obj(GetPropertyBag=lambda:info,SetPropertyBag=lambda update:info.update(update),GetVisible=lambda:True)
        all_nodes={base+HOVER:tip,base+TIP:tip,base+ICON:Obj(asItemRenderer=lambda:icon)}
        slot=Slot(Obj(GetBaseUIControl=lambda path:all_nodes.get(path)),base)
        entries=Obj(GetPlayerItem=lambda *args:item('enchanted_book',enchantData=[(9,3)]))
        inv=InventoryTips(self.tips,entries,Obj(GetMousePosition=lambda:(6,6)))
        inv.switch('inventory_screen')
        inv.cells=[slot]
        inv.hovered()
        self.has(info['#hover_text'],'按住','Shift')
        inv.expanded=True
        inv.hovered()
        inv.hovered()
        self.has(info['#hover_text'],'附魔: 锋利')
        self.assertEqual(1,info['#hover_text'].count(MARK))
        icon.GetUiItem=lambda:item('stone')
        slot.update(inv)
        self.has(info['#hover_text'],'§9§oMinecraft')
        self.lacks(info['#hover_text'],'附魔: 锋利')
        self.p['itemmodname']=False
        slot.update(inv)
        self.assertEqual('附魔书\n锋利 III',info['#hover_text'])
        self.assertFalse(slot.modified)

    def test_pocket_caption(self):
        picked=item('water_bucket')
        inv=InventoryTips(self.tips,Obj(GetPlayerItem=lambda *args:picked))
        inv.switch('inventory_screen_pocket')
        self.assertTrue(inv.watch)
        inv.click({'slotIndex':0})
        self.assertEqual(picked,inv.match('§f水桶\n§9物品'))
        self.assertIsNone(inv.match('普通苹果'))
        inv.switch('pause_screen')
        self.assertFalse(inv.watch)


class Control(object):
    def __init__(self):
        self.visible=False
        self.calls=0
        self.value=None

    def SetSize(self,size):
        self.calls+=1
        self.size=size

    def SetPosition(self,point):
        self.calls+=1
        self.pos=point

    def SetVisible(self,visible,*args):
        self.calls+=1
        self.visible=visible

    def SetText(self,text,*args):
        self.value=text
        self.calls+=1

    def SetTextFontSize(self,scale):
        self.font=scale
        self.calls+=1

    def SetUiItem(self,*data):
        self.value=data

    def SetAlpha(self,alpha):
        self.alpha=alpha

    def SetSpriteUV(self,uv):
        self.uv=uv

    def SetSpriteUVSize(self,size):
        self.uvsize=size

    SetSprite=SetText

    def asLabel(self):
        return self

    asImage=asLabel
    asItemRenderer=asLabel


class Display(Case):
    def test_unicode_wrap_and_colors(self):
        self.assertEqual(width('红石火把'),width('§4红石§r火把'))
        title='§f镐子、方块、钻石 '+('12345'*20)
        lines=split_line(title,80)
        self.assertEqual(plain(title),plain(''.join(lines)))
        self.assertTrue(all(width(v)<=80 for v in lines))

    def test_bounds_at_edges_and_profiles(self):
        c=Card('原版熔炉','Minecraft')
        c.lines=['§7中文'*20]*20
        c.furnace=([brief('stone',2),brief('coal',4),brief('iron_ingot')],13)
        c.icon=brief('furnace')
        for size in ((320,180),(568,340),(1136,680),(256,145)):
            for k in (0,1,50,100):
                self.p.update(x=k,y=k)
                (x,y),(w,h),left,content,lines=bounds(c,size,True,self.p)
                self.assertTrue(0<=x and 0<=y and x+w<=size[0] and y+h<=size[1])
                self.assertTrue(all(w>left and pos+11<=h for text,pos in lines))
                self.assertLessEqual(len(lines),LIMIT)
                self.assertEqual(c.source,lines[-1][0])
                if k==0:
                    self.assertGreaterEqual(y,21)
                for key,((a,b),(u,v)) in frame(w,h).items():
                    self.assertTrue(0<=a<a+u<=w and 0<=b<b+v<=h)

    def make_hud(self):
        hud=Tooltip.__new__(Tooltip)
        hud.panel=Control()
        hud.last=None
        hud.debug=False
        hud.previous={}
        hud.path='/a/wawla_box'
        hud.controls={}
        hud.GetBaseUIControl=lambda p:Control()
        updates=[]
        hud.UpdateScreen=lambda *a:updates.append(1)
        return hud,updates

    def test_hud_reuses_nodes_hide_and_switch(self):
        hud,updates=self.make_hud()
        card=self.block('furnace',{'slots':{'0':brief('iron_ore',3),'1':brief('coal',2)},'cook':100})
        hud.show(card,(568,340),False,self.p)
        self.assertTrue(hud.panel.visible)
        self.assertEqual((14,16),hud.controls['arrow_fill'].uvsize)
        self.assertEqual('3',hud.controls['n0'].value)
        self.assertEqual(.8,hud.controls['fill'].alpha)
        hud.show(card,(568,340),False,self.p)
        self.assertEqual(1,len(updates))
        hud.show(self.entity('cow',{'hp':[3,6]}),(568,340),False,self.p)
        self.assertFalse(hud.controls['icon'].visible)
        self.assertFalse(hud.controls['in0'].visible)
        self.assertFalse(hud.controls['arrow_fill'].visible)
        self.assertEqual('textures/wawla/heart1',hud.controls['h1'].value)
        hud.hide()
        self.assertFalse(hud.panel.visible)
        hud.show(card,(568,340),False,self.p)
        self.assertTrue(hud.panel.visible)
        self.assertTrue(hud.controls['in0'].visible)
        self.assertFalse(hud.controls['h1'].visible)

    def test_scale_switch_reuses_identical_card_and_correct_arrow_texture(self):
        hud,updates=self.make_hud()
        c=Card('暗物质熔炉','等价交换')
        c.icon=brief('furnace')
        c.lines=['烧炼进度: §b50%']
        c.furnace=([brief('iron_ore',3),brief('coal',2),brief('iron_ingot',64)],14)
        for i,value in enumerate((100,50,125,126,150,200,100)):
            self.p.update(scale=value)
            hud.show(c,(568,340),False,self.p)
            hud.show(c,(568,340),False,self.p)
            self.assertEqual(i+1,len(updates))
            px=lambda v:pixels(v,value/100.)
            self.assertEqual((px(122),px(60)),hud.panel.size)
            self.assertEqual((568-px(122))//2,hud.panel.pos[0])
            self.assertEqual(max(1,px(1)),hud.controls['left'].size[0])
            for key in ('icon','in0','in1','in2'):
                self.assertEqual((px(16),px(16)),hud.controls[key].size)
            for key in ('r0','r1','r2','n0','n1','n2'):
                self.assertEqual(value/100.,hud.controls[key].font)
                self.assertEqual(px(LINE),hud.controls[key].size[1])
            self.assertEqual((px(28),px(16)),hud.controls['arrow'].size)
            self.assertEqual((px(14),px(16)),hud.controls['arrow_fill'].size)
            self.assertEqual((14,16),hud.controls['arrow_fill'].uvsize)
            self.assertEqual(hud.controls['arrow'].pos,hud.controls['arrow_fill'].pos)
            self.assertEqual(px(24)+px(40)+px(33),hud.controls['in2'].pos[0])
            self.assertEqual('64',hud.controls['n2'].value)

    def test_hearts_and_meter_scale_without_creeping_gaps(self):
        hud,_=self.make_hud()
        cow=Card('牛','Minecraft')
        cow.health(11,40)
        battery=Card('反物质继电器','等价交换')
        battery.meter=500
        for value in (50,74,113,125,150,199,200):
            self.p.update(scale=value)
            hud.show(cow,(568,340),False,self.p)
            origin=previous=hud.controls['r0'].pos[0]
            for index in range(20):
                cell=hud.controls['h%d'%index]
                if index == 10:
                    self.assertEqual(pixels(80,value/100.),previous-origin)
                    self.assertGreater(cell.pos[1],hud.controls['h0'].pos[1])
                    previous=origin
                self.assertEqual(previous,cell.pos[0])
                previous+=cell.size[0]
            self.assertEqual(pixels(80,value/100.),previous-origin)
            self.assertEqual('textures/wawla/heart1',hud.controls['h5'].value)
            hud.show(battery,(568,340),False,self.p)
            self.assertFalse(hud.controls['h5'].visible)
            base,fill=hud.controls['meter_base'],hud.controls['meter_fill']
            edge=max(1,pixels(1,value/100.))
            self.assertEqual((base.pos[0]+edge,base.pos[1]+edge),fill.pos)
            self.assertEqual(((base.size[0]-2*edge)//2,base.size[1]-2*edge),fill.size)
            self.assertGreater(fill.size[1],0)
        battery.meter=0
        hud.show(battery,(568,340),False,self.p)
        self.assertFalse(hud.controls['meter_fill'].visible)

    def test_zoom_stays_inside_canvas_and_touch_bar(self):
        hud,_=self.make_hud()
        c=Card('无尽贪婪'*15,'示例模组'*25)
        c.lines=['§b材料'*10]*10
        c.icon=brief('furnace')
        c.furnace=([brief('iron_ore',16),brief('coal',2),brief('iron_ingot',32)],1)
        for size in ((80,80),(160,96),(256,145),(320,180),(568,340),(1136,680)):
            for percent in (50,75,100,149,150,200):
                for x,y,touch in ((0,0,False),(50,1,True),(100,100,True),(100,0,False)):
                    self.p.update(x=x,y=y,scale=percent)
                    hud.show(c,size,touch,self.p)
                    w,h=hud.panel.size
                    left,top=hud.panel.pos
                    self.assertEqual((size[0]-w)*x//100,left)
                    self.assertGreaterEqual(top,21 if touch and y<10 else 1)
                    self.assertLessEqual(left+w,size[0])
                    self.assertLessEqual(top+h,size[1])
                    self.assertEqual(percent,self.p['scale'])
                    for key in hud.previous:
                        ctrl=hud.controls[key]
                        a,b=ctrl.pos
                        u,v=ctrl.size
                        self.assertTrue(0<=a<a+u<=w and 0<=b<b+v<=h,
                                        (size,percent,key,ctrl.pos,ctrl.size,(w,h)))
        hud.show(c,(0,0),False,self.p)
        self.assertFalse(hud.panel.visible)

    def test_compact_machine_still_shows_first_progress_line(self):
        hud,_=self.make_hud()
        c=Card('自定义名称特别长的暗物质熔炉','等价交换')
        c.lines=['烧炼进度: §b50%','输入: 铁矿石','燃料: 煤炭','剩余燃烧时间: 23 秒']
        c.icon=brief('furnace')
        c.furnace=([brief('iron_ore',3),brief('coal',2),brief('iron_ingot',64)],14)
        for zoom in range(50,201):
            self.p['scale']=zoom
            hud.show(c,(256,145),True,self.p)
            self.assertEqual(zoom/100.,hud.scale)
            texts=[v[3] for k,v in hud.previous.items() if k.startswith('r') and v[2]=='text']
            self.has(texts,'烧炼进度: §b50%',c.source)
            line=next(ctrl for k,ctrl in hud.controls.items()
                      if k.startswith('r') and k!='right' and ctrl.visible and '烧炼进度' in ctrl.value)
            n=hud.controls['n0']
            self.assertLessEqual(n.pos[1]+n.size[1],line.pos[1])


class Project(Case):
    def test_packs_and_world(self):
        uuids=[]
        for root,kind,typ in ((BP,'behavior','data'),(RP,'resource','resources')):
            manifest=read_json(root,'manifest.json')
            refs=read_json(SRC,'world_'+kind+'_packs.json')
            meta=manifest['header']
            self.assertEqual(2,manifest['format_version'])
            self.assertEqual(meta['uuid'],refs[0]['pack_id'])
            self.assertEqual(meta['version'],refs[0]['version'])
            self.assertEqual(typ,manifest['modules'][0]['type'])
            for rec in [meta]+manifest['modules']:
                uuids.append(uuid.UUID(rec['uuid']))
            self.assertTrue(read(root,'pack_icon.png').startswith('\x89PNG'))
        self.assertEqual(len(set(uuids)),4)
        self.assertTrue(read_json(SRC,'studio.json')['CodeEnable'])

    def test_registration_and_ui(self):
        refs=read_json(RP,'ui','_ui_defs.json')
        self.assertIn('ui/wawla.json',refs['ui_defs'])
        ui=read_json(RP,'ui','wawla.json')
        self.assertEqual('wawla_display',ui['namespace'])
        panel=ui['content']['controls'][0]['wawla_box']
        nodes=dict(kv.items()[0] for kv in panel['controls'])
        self.assertEqual(len(panel['controls']),len(nodes))
        self.assertLess(len(panel['controls']) + max(len(nodes[name]['controls']) for name in
                                                    ('status','grid')), 220)
        for name in ('status','grid'):
            for child in nodes[name]['controls']:
                self.assertNotIn(child.keys()[0],nodes)
                nodes.update(child)
        for k in list(frame(120,60))+['in0','in1','in2','arrow_fill','icon','n0','n1','n2']+[
                'r%d'%i for i in xrange(LIMIT)]+['h%d'%i for i in xrange(20)]:
            self.assertIn(k,nodes)
        for name,node in nodes.items():
            if node['type']=='image':
                self.assertIs(node['keep_ratio'],False)
                self.assertTrue(read(RP,node['texture']+'.png').startswith('\x89PNG'))
        self.assertFalse(ui['hud@common.base_screen']['absorbs_input'])

    def test_syntax_json_and_qa_separation(self):
        count=0
        for folder,directories,files in os.walk(SRC):
            for name in files:
                self.assertFalse(name.endswith(('.zip','.mcpack','.mcaddon','.pyc','.pyo','.log','.err','.jar','.class')))
                if name.endswith('.json'):
                    self.assertTrue(read_json(folder,name))
                elif name.endswith('.py'):
                    src=read(folder,name)
                    compile(src, name, 'exec')
                    count+=1
                    self.lacks(src,'WawlaQA','[WQA]','SetCommand(', 'SpawnItemToPlayerInv(', 'SetEntityItem(',
                               'SetBlockNew(', 'SetExtraData(', 'SetEntityNBTTags(', 'import subprocess')
                    for node in ast.walk(ast.parse(src,name)):
                        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
                            self.assertNotIn(node.func.id, ('open','file','execfile'))
        self.assertGreaterEqual(count,25)
        if os.path.isfile(os.path.join(ROOT,'.mcdev.json')):
            dev=read_json(ROOT,'.mcdev.json')
            self.assertEqual(['./src'],dev['included_mod_dirs'])
            self.assertFalse(dev['reset_world'])

    def test_sources_are_readable(self):
        for folder in ('client','server','common'):
            self.assertTrue(os.path.isfile(os.path.join(BP,'WawlaScripts',folder,'__init__.py')))
        self.assertIn('WawlaScripts.client.hud.Tooltip',read(BP,'WawlaScripts','client','system.py'))
        self.assertIn('WawlaScripts.server.system.Inspector',read(BP,'WawlaScripts','modMain.py'))
        self.assertIn('WawlaScripts.client.system.Overlay',read(BP,'WawlaScripts','modMain.py'))
