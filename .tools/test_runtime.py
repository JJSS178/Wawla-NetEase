# -*- coding: utf-8 -*-
from test_support import Case, Obj, item, brief, MC, enums, server, client, nbt
from WawlaScripts.client.system import Overlay
from WawlaScripts.client.targeting import Focus, Digging, intersect, ray_cells, Picking
from WawlaScripts.client.session import Session
from WawlaScripts.server.system import Inspector, Request, aim, position, close_to
from WawlaScripts.server.blocks import BlockReader
from WawlaScripts.server.entities import EntityReader


class Selection(Case):
    def setUp(self):
        Case.setUp(self)
        self.sent = []
        self.s = Session(Obj(NotifyToServer=lambda evt,msg:self.sent.append(msg)),self.cards)
        self.a = Focus((0,65,1), MC+'furnace')
        self.b = Focus((0,65,2), MC+'furnace')
        self.e = Focus('-1234',MC+'wolf')

    def receive(self, index=0, obj=None, tick=1):
        return self.s.accept({'seq':self.sent[index]['seq'],'target':obj or {'id':self.a.name}},tick)

    def test_request_rate(self):
        for tick in xrange(300):
            self.s.select(self.a,tick,False,0)
            if tick % 2==0:
                self.receive(-1,tick=tick)
        self.assertTrue(36 <= len(self.sent) <= 39)
        self.assertEqual(tuple(self.a.address),self.sent[0]['pos'])

    def test_reordered_replies(self):
        self.s.select(self.a,0,False,0)
        self.s.select(self.a,7,False,0)
        self.assertTrue(self.receive(1,tick=12))
        self.assertFalse(self.receive(0,tick=13))
        self.assertFalse(self.receive(1,tick=14))
        self.assertEqual(2,self.s.applied)

    def test_adjacent_identical_targets(self):
        self.s.select(self.a,0,False,0)
        self.s.select(self.b,1,False,0)
        self.assertFalse(self.receive(0))
        self.s.select(self.b,2,False,0)
        self.assertFalse(self.receive(0))
        self.assertTrue(self.receive(1))
        self.s.clear()
        self.s.select(self.a,4,False,0)
        self.assertFalse(self.receive(1))
        self.assertEqual([1,2,3],[q['seq'] for q in self.sent])
        self.assertEqual(0,self.s.applied)

    def test_session_recreation_rejects_previous_replies(self):
        for i in xrange(5):
            self.s.select(self.a,0,False,0)
            self.assertEqual(i+1,self.sent[-1]['seq'])
            for j in xrange(i):
                self.assertFalse(self.receive(j))
            self.assertTrue(self.receive(i))
            self.s=Session(self.s.host,self.cards,self.s.seq)

    def test_wrong_name_malformed_and_future(self):
        self.s.select(self.a,0,False,0)
        for invalid in (None,[],{}, {'seq':1,'target':True}, {'seq':'1','target':{}},
                        {'seq':2,'target':{'id':self.a.name}}, {'seq':True,'target':{'id':self.a.name}}):
            self.assertFalse(self.s.accept(invalid,1))
        self.assertFalse(self.receive(obj={'id':'minecraft:chest'}))

    def test_gear_visibility_and_late_sneak(self):
        self.s.select(self.e,0,False,0)
        self.assertEqual(0,self.sent[-1]['gear'])
        self.s.select(self.e,2,True,0)
        self.assertEqual(1,self.sent[-1]['gear'])
        target = {'id':self.e.name, 'gear':{'feet':brief('apple')}}
        self.assertFalse(self.receive(0, target))
        self.assertTrue(self.receive(1, target))
        self.has(self.s.card(None,True,0,3,'Shift').lines,'脚部: 苹果')
        self.s.select(self.e,4,False,0)
        self.assertNotIn('gear',self.s.data)
        self.assertFalse(self.receive(1,target))
        self.assertFalse(self.s.card(None,False,0,5,'Shift').lines)

    def test_invalidated_and_stale_snapshots(self):
        self.s.select(self.e,0,False,0)
        self.assertTrue(self.receive(0,{'id':self.e.name,'hp':[1,7],'age':-150}))
        self.s.select(self.e,66,False,0)
        self.assertNotIn('age', self.s.data)
        self.assertFalse(self.receive(0,{'id':self.e.name,'hp':[1,7]}))
        self.assertIsNone(self.s.received)

    def test_first_frame_and_elapsed(self):
        self.s.select(Focus((0,1,2),MC+'diamond_ore'),0,False,0)
        card=self.s.card(item('wooden_pickaxe'),False,0,0,'Shift')
        self.assertEqual(MC+'iron_pickaxe',card.tool['id'])
        self.assertIs(card.tool_ok,False)
        self.has(self.s.card(item('wooden_pickaxe'),True,0,0,'Shift').lines,'所需等级: 2')
        self.s.select(Focus('2',MC+'tnt'),2,False,0)
        self.assertTrue(self.receive(-1,{'id':MC+'tnt','fuse':80},2))
        self.has(self.s.card(None,False,0,32,'Shift').lines,'0:03')
        self.assertEqual(3,self.s.interval())

    def test_ray_grid_negative_coordinates(self):
        result = list(ray_cells((-.1,3.5,.1),(-1.,0.,0.),3))
        self.assertEqual([(-2,3,0),(-3,3,0),(-4,3,0)],[cell for cell,d in result])
        self.assertAlmostEqual(.9,result[0][1])
        self.assertFalse(list(ray_cells((0.,0.,0.),(0.,0.,0.),8)))
        self.assertLessEqual(len(list(ray_cells((0,0,0),(1,0,0),1000))),24)

    def test_special_pick_hit_and_miss(self):
        self.assertAlmostEqual(2.81,intersect((.5,.1,0),(0.,0.,1.),(.5,0,3),.19,6.))
        self.assertIsNone(intersect((.5,.6,0),(0.,0.,1.),(.5,0,3),.19,6.))
        self.assertIsNone(intersect((.5,.1,0),(0.,0.,1.),(.5,0,3),.19,2.))
        self.assertIsNone(intersect((.5,.1,0),(0.,0.,1.),(.5,0,-3),.19,6.))

    def test_liquid_and_nearest_wall(self):
        x=Picking.__new__(Picking)
        x.chosen=None
        x.special={}
        x.player='1'
        x.location=Obj(GetPos=lambda:(.5,2.1,.5))
        x.rot=Obj(GetRot=lambda:(0.,0.))
        x.reach=Obj(GetPickRange=lambda:6.)
        client.GetSystem=lambda ns, name:None
        client.GetDirFromRot=lambda r:(0.,0.,1.)
        x.camera=Obj(PickFacing=lambda:{'type':'Block','x':0,'y':2,'z':4,'hitPosZ':4.})
        x.blocks=Obj(GetBlock=lambda pos:(MC+{1:'water',4:'stone'}.get(pos[2],'air'),0))
        self.assertEqual(MC+'stone',x.pick(10,self.p).name)
        self.p['liquid']=True
        self.assertEqual(MC+'water',x.pick(10,self.p).name)
        x.special={'-12':MC+'xp_orb'}
        x.cf=Obj(CreatePos=lambda e:Obj(GetFootPos=lambda:(.5,2.,3.5), GetPos=lambda:(.5,2.1,3.5)))
        self.assertEqual(MC+'water',x.pick(10,self.p).name)
        self.p['liquid']=False
        self.assertEqual(MC+'xp_orb',x.pick(10,self.p).name)
        x.cf=Obj(CreatePos=lambda e:Obj(GetFootPos=lambda:(.5,2.,5.5)))
        self.assertEqual(MC+'stone',x.pick(10,self.p).name)

    def test_digging_estimate_release_and_change(self):
        self.d = Digging()
        p=Obj(GetPlayerDestroyTotalTime=lambda key:2.0)
        event={'pos':(0.0,65.0,1.0),'auxValue':0,'blockName':self.a.name}
        self.d.start(p,event,0)
        self.assertEqual(50,self.d.percent(self.a,30))
        self.assertEqual(99,self.d.percent(self.a,60))
        self.assertEqual(0,self.d.percent(self.a,64))
        self.d.start(p,event,70)
        self.assertEqual(0,self.d.percent(self.b,80))
        self.assertEqual(0,self.d.percent(self.a,82))
        self.d.start(p,event,90)
        self.d.stop()
        self.assertEqual(0,self.d.percent(self.a,100))

    def test_digging_cancel_and_unbreakable(self):
        d=Digging()
        args={'blockName':MC+'stone','pos':(-2.,64.,3.),'auxValue':2}
        seen=[]
        player=Obj(GetPlayerDestroyTotalTime=lambda key:seen.append(key) or -1)
        d.start(player,args,1)
        self.assertEqual([MC+'stone:2'],seen)
        self.assertIsNone(d.pos)
        args.update(cancel=True)
        d.start(player,args,3)
        self.assertEqual(1,len(seen))


class MiningOverlay(Case):
    def setUp(self):
        Case.setUp(self)
        self.slot = 0
        self.stack = item('oak_log', itemName=MC+'log', auxValue=0)
        self.target = Focus((0, 65, 1), MC+'oak_log')
        self.rows = []
        h = self.h = Overlay.__new__(Overlay)
        h.ready, h.pid, h.frame = True, '1', 0
        h.dig, h.held = Digging(), self.stack
        h.items = Obj(GetSlotId=lambda: self.slot, GetCarriedItem=lambda: self.stack)
        self.duration = 3.
        self.queries = []
        h.player = Obj(GetPlayerDestroyTotalTime=self.destroy_time, isSneaking=lambda: False)
        h.picker = Obj(pick=lambda tick, prefs: self.target)
        h.session = Session(Obj(NotifyToServer=lambda *args: None), self.cards)
        h.settings = Obj(revision=0)
        h.p, h.size, h.touch, h.caption = self.p, (800, 600), False, 'Shift'
        h.hud = Obj(show=lambda card, *args: self.rows.append(card.lines))
        self.event = {'playerId': h.pid, 'blockName': self.target.name, 'pos': self.target.address}
        h.start_dig(self.event)

    def destroy_time(self, key):
        self.queries.append(key)
        return self.duration

    def inspect(self, frame):
        self.h.frame = frame
        self.h.inspect()
        return self.rows[-1]

    def change(self, stack):
        self.stack = stack
        self.h.carried({'itemDict': stack})

    def test_pickup_keeps_progress_and_updates_held_stack(self):
        self.has(self.inspect(18), '挖掘进度: 20%')
        self.change(item('oak_log', 2))
        self.assertEqual(2, self.h.held['count'])
        self.has(self.inspect(20), '挖掘进度: 22%')
        self.has(self.inspect(36), '挖掘进度: 40%')
        self.change(item('oak_log', 3))
        self.has(self.inspect(54), '挖掘进度: 60%')
        self.assertEqual([MC+'oak_log'], self.queries)
        self.h.stop_dig()
        self.lacks(self.inspect(56), '挖掘进度')

    def test_faster_tool_then_empty_hand_keeps_completed_fraction(self):
        self.has(self.inspect(18), '挖掘进度: 20%')
        self.duration = 1.
        self.change(item('iron_axe'))
        self.has(self.inspect(18), '挖掘进度: 20%')
        self.has(self.inspect(24), '挖掘进度: 40%')
        self.duration = 3.
        self.change(None)
        self.has(self.inspect(42), '挖掘进度: 60%')
        self.has(self.inspect(78), '挖掘进度: 99%')
        self.lacks(self.inspect(82), '挖掘进度')

    def test_change_variant_and_repeated_start_keep_progress(self):
        self.inspect(18)
        self.change(item('oak_log', 2, newAuxValue=1))
        self.h.start_dig(self.event)
        self.has(self.inspect(36), '挖掘进度: 40%')
        self.h.stop_dig()
        self.h.start_dig(self.event)
        self.has(self.inspect(54), '挖掘进度: 20%')

    def test_different_slot_with_same_item_keeps_progress(self):
        self.inspect(18)
        self.slot = 2
        self.change(item('oak_log', 8))
        self.has(self.inspect(36), '挖掘进度: 40%')
        self.target = Focus((0, 65, 2), MC+'oak_log')
        self.lacks(self.inspect(38), '挖掘进度')

    def test_invalid_tool_time_during_switch_does_not_clear_progress(self):
        self.inspect(18)
        self.duration = -1
        self.change(item('iron_axe'))
        self.has(self.inspect(20), '挖掘进度: 22%')
        self.duration = 1.
        self.inspect(24)
        self.has(self.inspect(30), '挖掘进度: 46%')

    def test_refresh_without_carried_event(self):
        self.stack = item('oak_log', 2)
        self.has(self.inspect(12), '挖掘进度: 13%')
        self.assertEqual(2, self.h.held['count'])
        self.stack = item('iron_axe')
        self.duration = 1.
        self.has(self.inspect(24), '挖掘进度: 26%')
        self.has(self.inspect(30), '挖掘进度: 46%')


class ServerChecks(Case):
    def setUp(self):
        Case.setUp(self)
        self.r = Inspector.__new__(Inspector)
        self.requests=[]
        self.reads=[]
        self.r.frame=0
        self.r.last={}
        self.r.enums=enums
        self.r.game=Obj(IsEntityAlive=lambda e:True,CanSee=lambda *args:True,GetPlayerGameType=lambda p:0)
        self.r.cf=Obj(CreatePos=lambda e:Obj(GetPos=lambda:(0,65,0)),
                      CreateDimension=lambda e:Obj(GetEntityDimensionId=lambda:0),
                      CreatePlayer=lambda e:Obj(isSneaking=lambda:True,GetPlayerAbilities=lambda:{'opencontainers':True}))
        self.r.NotifyToClient=lambda pid,evt,data:self.requests.append((pid,evt,data))
        self.r.blocks=Obj(info=Obj(GetBlockNew=lambda p,d:{'name':MC+'furnace','aux':0}),
                          read=lambda d,p,b,opts:self.reads.append(opts) or {'id':b['name']})
        self.r.entities=Obj(read=lambda e,opts:self.reads.append(opts) or {'id':MC+'wolf'})
        server.GetPlayerList=lambda:['-1']
        self.aim=(0,65,2)
        self.hit={'pos':self.aim,'identifier':MC+'furnace','hitPos':(.5,65.5,2.)}
        server.getEntitiesOrBlockFromRay=lambda *args:[self.hit]

    def query(self, **kwargs):
        msg={'__id__':'-1','seq':1}
        msg.update(kwargs)
        self.r.query(msg)
        self.r.frame+=2

    def test_boundaries(self):
        for bad in (None,'345',('3',4,5),[False,2,3],[9.2,54,90],(30000001,1,0),[4,5],[],{}):
            self.assertIsNone(position(bad))
        self.assertEqual((3,4,5),position([3,4,5]))
        self.assertFalse(close_to((0.,0.,0.),(0.,8.1,0.)))
        self.assertTrue(close_to((0.,0.,0.),(0.,8.,0.)))
        self.assertEqual((.5,65.5,2.5),aim(self.aim,(123.,33.,4.)))
        self.assertEqual((.5,65.5,2.5),aim(self.aim,[float('nan'),65,2]))
        self.assertAlmostEqual(.005,aim(self.aim,(0.,65.5,2.5))[0])

    def test_authenticated_sender_and_rate(self):
        for inp in (None,{},['entity'],{'__id__':'-1','seq':True},{'__id__':'-1','seq':-4}):
            self.r.query(inp)
        self.query(__id__='-99',pos=self.aim)
        self.query(seq=2147483648,pos=self.aim)
        self.assertFalse(self.requests)
        msg={'__id__':'-1','playerId':'-2','seq':1,'pos':self.aim}
        self.r.query(msg)
        self.r.query(msg)
        self.r.tick()
        self.r.query(msg)
        self.assertEqual(1,len(self.requests))
        self.assertEqual('-1',self.requests[0][0])
        self.r.tick()
        self.r.query(msg)
        self.assertEqual(2,len(self.requests))
        self.r.leave({'id':'-1'})
        self.assertFalse(self.r.last)

    def test_server_never_trusts_debug_flag(self):
        self.query(pos=self.aim,debug=1)
        self.assertFalse(self.reads[-1].debug)
        self.r.game.GetPlayerGameType=lambda p:1
        self.query(entity='-2',debug=1)
        self.assertTrue(self.reads[-1].debug and self.reads[-1].sneak)
        self.query(entity='-2',debug=0)
        self.assertFalse(self.reads[-1].debug)

    def test_entity_bad_ids_and_world_checks(self):
        for raw in (-2,'','-','-1','1A','3.0',None,'12345678901234567890','9999999999999999999'):
            self.query(entity=raw)
        self.r.game.IsEntityAlive=lambda e:False
        self.query(entity='12')
        self.r.game.IsEntityAlive=lambda e:True
        self.r.game.CanSee=lambda *args:False
        self.query(entity='12')
        self.r.game.CanSee=lambda *args:True
        self.r.cf.CreateDimension=lambda e:Obj(GetEntityDimensionId=lambda:0 if e=='-1' else 2)
        self.query(entity='12')
        self.r.cf.CreateDimension=lambda e:Obj(GetEntityDimensionId=lambda:0)
        self.r.cf.CreatePos=lambda e:Obj(GetPos=lambda:(0,65,0) if e=='-1' else (0,65,100))
        self.query(entity='12')
        self.assertFalse(self.reads)

    def test_solid_occlusion_and_water(self):
        self.query(pos=(0,65,40))
        self.assertFalse(self.requests)
        wall={'pos':(0,65,1),'identifier':MC+'stone','hitPos':(.5,65.5,1.)}
        server.getEntitiesOrBlockFromRay=lambda *args:[wall,self.hit]
        self.query(pos=self.aim)
        self.assertFalse(self.reads)
        wall['identifier']=MC+'water'
        self.query(pos=self.aim)
        self.assertEqual(1,len(self.reads))
        server.getEntitiesOrBlockFromRay=lambda *args:[]
        self.query(pos=self.aim)
        self.assertEqual(1,len(self.reads))
        self.r.blocks.info.GetBlockNew=lambda pos,dim:{'name':MC+'water'}
        self.query(pos=self.aim)
        self.assertEqual(2,len(self.reads))

    def test_local_settings_chat(self):
        self.r.chat({'playerId':'-1','message':'normal chat'})
        self.assertFalse(self.requests)
        msg={'playerId':'-1','message':' .WaWla '}
        self.r.chat(msg)
        self.assertTrue(msg['cancel'])
        self.assertEqual({'settings':True},self.requests[0][2])

    def test_block_snapshot_filters_sensitive_data(self):
        tags={'id':nbt('Furnace'),'Command':'PRIVATE','Items':nbt([item('iron_ore',3)]),
              'BurnTime':nbt(111),'CustomName':nbt('PRIVATE')}
        reader=BlockReader(Obj(CreateBlockInfo=lambda l:Obj(GetBlockEntityData=lambda d,p:tags),
                           CreateBlockState=lambda l:Obj(GetBlockStates=lambda p,d:{'growth':5}),
                           CreateBlockEntity=lambda l:Obj(GetFrameItem=lambda p,d:item('apple')),
                           CreateItem=lambda l:Obj(GetOutputSlotItem=lambda p,d:item('iron_ingot'),
                              GetItemInfoByBlockName=lambda n,a:item('furnace'))),0,self.rules)
        options=Request({'debug':1},True,False)
        options.containers=True
        result=reader.read(0,self.aim,{'name':MC+'furnace'},options)
        self.assertEqual(111,result['burn'])
        self.assertEqual('Furnace',result['tile'])
        self.assertEqual(set(('0','2')),set(result['slots']))
        self.assertNotIn('PRIVATE',repr(result))
        self.assertNotIn('states',result)

    def test_entity_snapshot_gear_and_player_privacy(self):
        calls=[]
        def tags():
            calls.append(True)
            return {'Health':nbt(30),'Inventory':'SECRET','BreedCooldown':nbt(150)}
        def eq(where,index,extra):
            if where==enums.ItemPosType.CARRIED:
                return item('diamond_sword',enchantData=[(9,2)])
            if where==enums.ItemPosType.ARMOR and index==1:
                return item('iron_chestplate')
        cf=Obj(CreateName=lambda e:Obj(GetName=lambda:'Alex'),
               CreateEntityDefinitions=lambda e:Obj(GetEntityNBTTags=tags,IsTamed=lambda:True,IsSitting=lambda:True),
               CreateEngineType=lambda e:Obj(GetEngineTypeStr=lambda:MC+e,GetEngineType=lambda:0x1300 if e=='wolf' else 0x100),
               CreateItem=lambda e:Obj(GetEntityItem=eq),
               CreateAttr=lambda e:Obj(GetAttrValue=lambda code:9, GetAttrMaxValue=lambda code:20))
        reader=EntityReader(cf,enums)
        opts=Request({'debug':1,'gear':1},True,True)
        player=reader.read('player',opts)
        self.assertEqual(0,len(calls))
        self.assertEqual({},player['nbt'])
        self.assertEqual(9,player['armor'])
        self.assertTrue(player['gear']['mainhand']['star'])
        self.assertEqual(MC+'iron_chestplate',player['gear']['chest']['id'])
        wolf=reader.read('wolf',opts)
        self.assertEqual(150,wolf['age'])
        self.assertTrue(wolf['tamed'] and wolf['sitting'])
        self.assertNotIn('SECRET',repr(wolf))
        wolf=reader.read('wolf',Request({},False,False))
        self.assertNotIn('gear',wolf)
        self.assertNotIn('nbt',wolf)

    def test_renamed_gear_uses_engine_when_the_display_tag_is_hidden(self):
        original=item('diamond_boots',userData={'opaque':'PRIVATE'})
        calls=[]
        comp=Obj(GetEntityItem=lambda kind,i,extra:original if kind==1 and i==3 else None,
                 GetCustomName=lambda stack:calls.append(stack) or u'钻石靴子·疾风')
        reader=EntityReader(Obj(CreateItem=lambda e:comp),enums)
        feet=reader.gear('2')['feet']
        self.assertEqual([original],calls)
        self.assertEqual('钻石靴子·疾风',feet['name'])
        self.assertNotIn('PRIVATE',repr(feet))
