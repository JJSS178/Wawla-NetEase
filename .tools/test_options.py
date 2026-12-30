# -*- coding: utf-8 -*-
"""Regression coverage for player-facing controls, target changes and the HUD tree."""
from test_support import Case, Obj, MC, brief, client, enums
from test_display import SettingControl, Display
from WawlaScripts.config import GROUPS, NUMBERS, STORE, preferences
from WawlaScripts.client.settings import Settings
from WawlaScripts.client.system import Overlay
from WawlaScripts.client.session import Session
from WawlaScripts.client.targeting import Picking, Focus, Digging
from WawlaScripts.server.storage import summarize
from WawlaScripts.server.system import Request
from WawlaScripts.server.providers import public_view

make_hud = Display.make_hud.im_func
del Display


class NativeOptions(Case):
    def setUp(self):
        Case.setUp(self)
        self.native = SettingControl()
        self.records = {}
        self.actions = []
        store = Obj(GetConfigData=lambda k,glob:self.records.get(k),
                    SetConfigData=lambda k,v,glob:self.records.update({k:dict(v)}))
        window = Obj(RegisterSettingInst=lambda *args:self.native,
                     OpenSettingUI=lambda:self.actions.append('open') or True,
                     CloseSettingUI=lambda:self.actions.append('close') or True)
        self.config=Settings(Obj(CreateConfigClient=lambda _:store, CreateNeteaseWindow=lambda _:window),0,False)
        self.config.register()

    def visit(self, target):
        key='wa_page_%d'%target
        self.native.callbacks[key](key,None)
        self.config.tick('setting_screen',1)
        self.config.tick('hud_screen',2)
        self.assertEqual(target,self.config.page)
        self.assertEqual(['close','open'],self.actions[-2:])
        if target:
            self.config.tick('setting_screen',3)

    def test_groups_return_and_close(self):
        for i in range(1,len(GROUPS)+1):
            self.visit(i)
            self.assertNotIn('wa_x',self.native.values)
            self.visit(0)
            self.assertEqual(50,self.native.values['wa_x'])
        self.visit(1)
        self.config.tick('hud_screen',4)
        self.assertEqual(0,self.config.page)
        self.assertEqual(50,self.native.values['wa_x'])

    def test_unrelated_screen_prevents_navigation(self):
        self.config.navigate('wa_page_2')
        self.config.tick('inventory_screen',1)
        self.assertEqual([],self.actions)
        self.assertEqual(0,self.config.page)
        self.assertIsNone(self.config.pending_page)

    def test_numeric_bounds_invalid_input_and_reset(self):
        for key,_,default,lo,hi in NUMBERS:
            control='wa_'+key
            for text,value in [('999',hi),('0',lo),('x',lo),('',lo),('1.5',lo),(str(hi-1),hi-1)]:
                self.native.values[control]=text
                self.native.callbacks[control](control,text)
                self.assertEqual(value,self.records[STORE][key])
                self.assertEqual(str(value),self.native.values[control])
        self.config.reset('wa_reset')
        self.assertEqual(preferences(),self.records[STORE])
        for k,_,d,_,_ in NUMBERS:
            self.assertEqual(str(d),self.native.values['wa_'+k])

    def test_hold_ctrl_tab_and_touch(self):
        h=Overlay.__new__(Overlay)
        h.ready, h.enums, h.settings, h.p = True,enums,self.config,self.config.prefs
        h.sneak,h.debug_key,h.debug_info,h.touch=16,False,False,False
        h.ctrl=h.tab=h.overlay_key=False
        h.p.update(hold=True,hidetab=True)
        def key(k,state=1,screen='hud_screen'):
            h.key({'key':k,'isDown':state,'screenName':screen})
        self.assertFalse(h.visible())
        key(97)
        self.assertTrue(h.visible())
        key(9)
        self.assertFalse(h.visible())
        key(9,0)
        key(17)
        self.assertTrue(h.ctrl and h.visible())
        key(17,0,'inventory_screen')
        self.assertFalse(h.ctrl)
        key(97,0)
        key(97,1,'chat_screen')
        self.assertFalse(h.visible())
        self.assertTrue(h.p['show'])
        h.touch=True
        self.assertTrue(h.visible())
        h.p['hidedebug']=h.debug_info=True
        self.assertFalse(h.visible())


class PickingOptions(Case):
    def test_direct_pickup_does_not_steal_mining_focus(self):
        picker=Picking.__new__(Picking)
        picker.mining=(0,65,3)
        picker.location=Obj(GetPos=lambda:(.5,65.7,.5))
        picker.rot=Obj(GetRot=lambda:(0.,0.))
        picker.reach=Obj(GetPickRange=lambda:5.)
        picker.blocks=Obj(GetBlock=lambda p:(MC+'oak_log',0))
        old=getattr(client,'GetDirFromRot',None)
        try:
            client.GetDirFromRot=lambda rot:(0.,0.,1.)
            for hit in (None,Focus('1',MC+'item'),Focus('2',MC+'xp_orb')):
                self.assertEqual(picker.mining,picker.mining_hit(hit).address)
            self.assertIsNone(picker.mining_hit(Focus('3',MC+'cow')))
            self.assertIsNone(picker.mining_hit(Focus((0,65,2),MC+'stone')))
            client.GetDirFromRot=lambda rot:(1.,0.,0.)
            self.assertIsNone(picker.mining_hit(None))
        finally:
            client.GetDirFromRot=old

    def test_slow_break_and_lite_progress(self):
        d=Digging()
        f=Focus((0,65,2),MC+'obsidian')
        d.start(Obj(GetPlayerDestroyTotalTime=lambda _:250.),{'blockName':f.name,'pos':f.address},0)
        self.assertEqual(1,d.percent(f,2))
        c=self.block('wheat',{'states':{'growth':3}},progress=8)
        c.simplify()
        self.assertEqual(['挖掘进度: 8%'],c.lines)
        self.assertIsNone(c.meter)

    def test_relative_coords_floor_negative_axes_and_keep_distance(self):
        picker=Picking.__new__(Picking)
        picker.location=Obj(GetPos=lambda:(-.5,65.7,-2.8))
        f=Focus((-2,66,1),MC+'stone')
        self.p.update(position=True,relative=True,distance=True)
        self.has(picker.location_lines(f,self.p,False),'-2 66 1')
        self.has(picker.location_lines(f,self.p,True),'相对 XYZ','-1 1 4','距离')

    def test_custom_preview_request_and_server_cap(self):
        sent=[]
        s=Session(Obj(NotifyToServer=lambda _,msg:sent.append(msg)),self.cards)
        target=Focus((0,65,3),MC+'chest')
        self.p.update(preview=13,expanded=35)
        for k,sneak,limit in [(0,False,13),(2,True,35)]:
            s.select(target,k,sneak,0)
            self.assertEqual(limit,Request(sent[-1],False,sneak).item_limit)
        items=[brief('type_%d'%i) for i in range(64)]
        self.assertEqual(13,len(summarize([{'Items':items}],64,False,13)['items']))
        self.assertEqual(54,len(summarize([{'Items':items}],64,True,90)['items']))
        self.assertIsNone(public_view({'items':items},False,0))
        for invalid in (True,75,-1,{},3.2,'50'):
            self.assertIsNone(Request({'itemLimit':invalid},False,False).item_limit)


class ControlLayout(Case):
    make_hud=make_hud

    def test_frame_enchantments_are_optional(self):
        frame={'frame':brief('diamond_sword',enchants=[[9,5],[17,3]],star=True)}
        self.has(self.block('glow_frame',frame).lines,'锋利 V','耐久 III')
        self.p['focus_enchants']=False
        self.lacks(self.block('glow_frame',frame).lines,'锋利','耐久')

    def test_max_health_armor_and_wrapping(self):
        hud,_=self.make_hud()
        self.p.update(heart_columns=5,heart_limit=100,armor_limit=100,square=True)
        profile={'hp':[99,100],'armor':99}
        c=self.entity('cow',profile)
        hud.show(c,(460,280),False,self.p)
        self.assertEqual('textures/wawla/heart1',hud.controls['h49'].value)
        self.assertEqual('textures/wawla/armor1',hud.controls['a49'].value)
        self.assertGreater(hud.controls['h5'].pos[1],hud.controls['h4'].pos[1])
        self.assertEqual(0,hud.controls['cap'].pos[0])
        self.p.update(heart_limit=0,armor_limit=0)
        c=self.entity('cow',profile)
        self.has(c.lines,'99 / 100','99')
        hud.show(c,(460,280),False,self.p)
        self.assertFalse(hud.controls['h49'].visible or hud.controls['a49'].visible)

    def test_grid_threshold_and_disabled_preview(self):
        data={'store':{'items':[brief('apple',n+1) for n in range(9)],'types':9}}
        self.p.update(item_columns=3,named_limit=9)
        hud,_=self.make_hud()
        hud.show(self.block('barrel',data),(480,290),False,self.p)
        self.assertTrue(hud.controls['small8'].visible)
        self.p['named_limit']=0
        hud.show(self.block('barrel',data),(480,290),False,self.p)
        self.assertFalse(hud.controls['small8'].visible)
        self.assertGreater(hud.controls['stack3'].pos[1],hud.controls['stack2'].pos[1])
        self.p['preview']=0
        c=self.block('barrel',data)
        self.assertFalse(c.stacks or c.named or c.lines)
