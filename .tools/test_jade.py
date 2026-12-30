# -*- coding: utf-8 -*-
"""Public data contracts and display behavior of the Jade-style overlay."""
import os
import glob
from test_support import Case, ROOT, RP, MC, item, brief, nbt, read_json, read, Obj, enums, server
from test_display import Display
from WawlaScripts.common.blocks import block_stats, harvest_hint
from WawlaScripts.common.inspection import extra_key, capacity
from WawlaScripts.common.values import compact, plain
from WawlaScripts.client.cards import Card
from WawlaScripts.client.session import Session
from WawlaScripts.client.targeting import Focus, Picking
from WawlaScripts.client.details import focus_book, instrument, inventory
from WawlaScripts.server.entities import describe_entity, effects, EntityReader
from WawlaScripts.server.system import Inspector, Request
from WawlaScripts.server.blocks import BlockReader
from WawlaScripts.server.stations import brew, enchant_power, details
from WawlaScripts.server.storage import storage, summarize
from WawlaScripts.config import VERSION

POS = (-15,151,102)
make_hud = Display.make_hud.im_func
del Display


def slot(i, key='apple', amount=1, aux=0, **fields):
    raw = {'Slot':nbt(i), 'Count':nbt(amount), 'Name':nbt(MC+key), 'Damage':nbt(aux)}
    raw.update(fields)
    return nbt(raw)


def box(items=(), **extra):
    return dict(extra, Items=nbt(list(items)))


class Storage(Case):
    def test_opt_in_namespaces_and_special_boxes(self):
        for key in ('chest','trapped_chest','red_shulker_box','undyed_shulker_box','dispenser',
                    'dropper','hopper','barrel'):
            self.assertEqual('storage', extra_key(MC+key))
            self.assertGreater(capacity(key),0)
            self.assertEqual('',extra_key('other:'+key))
        for key in ('ender_chest','trapped_ender_chest','structure_block','player','inventory'):
            self.assertFalse(extra_key(MC+key))
        self.assertEqual('commands',extra_key(MC+'chain_command_block'))
        self.assertEqual('waxed',extra_key(MC+'cherry_hanging_sign'))

    def test_summary_merges_by_public_identity_only(self):
        secret = {'Private':'SECRET','display':{'Name':'红苹果'}, 'Items':[slot(1,'stone')]}
        tag = box([slot(0,amount=64),slot(1,amount=4),slot(2,amount=3,tag=secret),
                   slot(3,amount=2,tag={'ench':nbt([1])}),slot(4,aux=1),
                   slot(4,'stone'),slot(9,'diamond'),slot(6,'air'),slot(7,amount=0)])
        data = summarize([tag],9,False)
        self.assertEqual((4,5,9),(data['types'],data['used'],data['capacity']))
        self.assertEqual([68,3,2,1],[i['count'] for i in data['items']])
        self.assertEqual('红苹果',data['items'][1]['name'])
        self.assertTrue(data['items'][2]['star'])
        self.assertNotIn('SECRET',repr(data))
        self.assertNotIn('minecraft:stone',repr(data))
        self.assertTrue(all(set(s) <= {'id','aux','count','name','star'} for s in data['items']))

    def test_locked_and_loot_table_never_return_contents(self):
        items=[slot(0,'diamond',55)]
        for k in ('Lock','lock','Locked','isLocked','LootTable','loot_table'):
            tag=box(items,**{k:nbt('SECRET')})
            self.assertEqual({'state': 'loot' if 'oot' in k else 'locked'},summarize([box(items),tag],27,True))
        self.assertIsNone(summarize([{}],27,True))
        self.assertEqual(0,summarize([box()],9,False)['used'])

    def test_both_halves_require_reciprocal_coordinates_and_exact_block(self):
        tag=box([slot(0)],pairx=nbt(-14),pairz=nbt(102))
        mate=box([slot(0,amount=3)],pairx=nbt(-15),pairz=nbt(102))
        calls=[]
        info=Obj(GetBlockNew=lambda pos,dim:{'name':MC+'chest'},
                 GetBlockEntityData=lambda dim,pos:calls.append((dim,pos)) or nbt(mate))
        def view():
            return storage(info,2,POS,'chest',tag,False)
        self.assertEqual(54,view()['capacity'])
        self.assertEqual([(2,(-14,151,102))],calls)
        self.assertEqual(4,view()['items'][0]['count'])
        mate['pairx']=nbt(9)
        self.assertEqual(27,view()['capacity'])
        info.GetBlockNew=lambda pos,dim:{'name':'mod:chest'}
        calls[:]=[]
        self.assertEqual(27,view()['capacity'])
        self.assertFalse(calls)
        tag['pairz']=nbt(130)
        self.assertEqual(27,view()['capacity'])
        self.assertFalse(calls)

    def test_nine_and_fifty_four_limits_and_local_collapse(self):
        tags = [box([slot(i,'part_%d'%(n*27+i),2) for i in range(27)]) for n in range(2)]
        small,full = [summarize(tags,27,expanded) for expanded in (False,True)]
        self.assertEqual(9,len(small['items']))
        self.assertEqual(54,len(full['items']))
        self.assertEqual(54,small['types'])
        c=Card('箱子','Minecraft')
        inventory(c,self.names,full,False)
        self.assertEqual(9,len(c.stacks))
        self.has(c.lines,'45 种','潜行')
        fullcard=Card('箱子','Minecraft')
        inventory(fullcard,self.names,full,True)
        self.assertEqual(54,len(fullcard.stacks))
        self.has(fullcard.lines,'54 / 54')
        self.assertEqual(54,len(full['items']))

    def test_stale_expansion_and_switch_off_invalidate_old_reply(self):
        sent=[]
        s=Session(Obj(NotifyToServer=lambda e,msg:sent.append(msg)),self.cards)
        target=Focus(POS, MC+'chest')
        s.select(target,0,True,0)
        self.assertTrue(sent[0]['extra'])
        self.assertNotIn('sneak',sent[0])
        snap={'id':target.name,'store':{'items':[brief('apple')]*18,'types':18,'used':18,'capacity':27}}
        self.assertTrue(s.accept({'seq':1,'target':snap},1))
        s.select(target,2,False,0)
        self.assertEqual(9,len(s.data['store']['items']))
        self.assertFalse(s.accept({'seq':1,'target':snap},3))
        self.p['storage']=False
        s.select(target,4,False,1)
        self.assertNotIn('extra',sent[-1])
        self.assertNotIn('store',s.data)
        self.assertFalse(s.accept({'seq':2,'target':snap},5))
        s.select(Focus(POS,'sample:chest'),6,False,1)
        self.assertNotIn('extra',sent[-1])

    def test_vehicle_only_exposes_public_items_with_permission(self):
        rights, reads={},[]
        cf=Obj(CreateEngineType=lambda eid:Obj(GetEngineTypeStr=lambda:MC+'chest_boat',GetEngineType=lambda:0),
               CreatePlayer=lambda pid:Obj(GetPlayerAbilities=lambda:rights),
               CreateEntityDefinitions=lambda eid:Obj(GetEntityNBTTags=lambda:reads.append(1) or
                    {'ChestItems':[slot(1,'carrot',7)],'Owner':'SECRET'}))
        r=EntityReader(cf,enums)
        q=Request({'vehicles':1,'__id__':'p'},False,False)
        self.assertNotIn('store',r.read('9',q))
        self.assertFalse(reads)
        rights['opencontainers']=True
        data=r.read('9',q)
        self.assertEqual(7,data['store']['items'][0]['count'])
        self.assertNotIn('SECRET',repr(data))
        self.assertNotIn('store',r.read('9',Request({},False,False)))


class Permissions(Case):
    def setUp(self):
        Case.setUp(self)
        self.reads=[]
        self.name=MC+'chest'
        self.tag=box([slot(0,'diamond')],id='Chest',Command='SECRET')
        self.rights={}
        self.mode=0
        self.r=Inspector.__new__(Inspector)
        self.r.cf=Obj(CreatePlayer=lambda pid:Obj(GetPlayerAbilities=lambda:self.rights))
        self.r.enums=enums
        self.r.game=Obj(GetPlayerGameType=lambda pid:self.mode)
        info=Obj(GetBlockNew=lambda p,d:{'name':self.name},
                 GetBlockEntityData=lambda d,p:self.reads.append((d,p)) or self.tag)
        factory=Obj(CreateBlockInfo=lambda l:info,CreateBlockState=lambda l:Obj(GetBlockStates=lambda p,d:{}),
                    CreateBlockEntity=lambda l:None,CreateItem=lambda l:Obj(GetItemInfoByBlockName=lambda n,a:None))
        self.r.blocks=BlockReader(factory,0,self.rules)
        self.r.blocks.stats=lambda k:{}
        old=getattr(server,'getEntitiesOrBlockFromRay',None)
        self.addCleanup(setattr,server,'getEntitiesOrBlockFromRay',old)
        server.getEntitiesOrBlockFromRay=lambda *args:[{'pos':POS}]

    def look(self, extra=1, sneak=False):
        msg={'__id__':'p','pos':POS,'extra':extra,'sneak':1,'expanded':1}
        return self.r.block(msg,0,(-14.5,151.5,99.5),Request(msg,False,sneak))

    def test_access_before_lookup_and_server_side_sneaking(self):
        self.assertNotIn('store',self.look())
        self.assertFalse(self.reads)
        self.rights['opencontainers']=True
        self.assertNotIn('store',self.look(0))
        self.tag=box([slot(i,'part_%d'%i) for i in range(14)],Command='SECRET')
        self.assertEqual(9,len(self.look()['store']['items']))
        self.assertEqual(14,len(self.look(sneak=True)['store']['items']))
        self.assertNotIn('SECRET',repr(self.look()))
        self.name=MC+'ender_chest'
        self.reads[:]=[]
        self.assertNotIn('store',self.look())
        self.assertFalse(self.reads)
        self.name=MC+'chest'
        server.getEntitiesOrBlockFromRay=lambda *a:[{'pos':(-15,151,101),'identifier':MC+'stone'}]
        self.assertIsNone(self.look())
        self.assertFalse(self.reads)

    def test_workplace_slots_need_opencontainers(self):
        for k in ('furnace','brewing_stand','chiseled_bookshelf','lectern','campfire'):
            self.name=MC+k
            row=self.look()
            self.assertFalse(set(row)&{'books','brew','book','fire','slots'})
            self.assertFalse(self.reads)

    def test_command_shortened_and_creative_operator_only(self):
        self.name=MC+'command_block'
        self.tag['Command']=nbt('say '+'甲'*50+'END')
        self.assertNotIn('command',self.look())
        self.rights['op']=True
        self.assertNotIn('command',self.look())
        self.assertFalse(self.reads)
        self.mode=1
        text=self.look()['command']
        self.assertEqual(40,len(text.decode('utf8')))
        self.assertTrue(text.endswith('...'))
        self.assertNotIn('END',text)
        self.assertNotIn('command',self.look(0))


class ExtraTargets(Case):
    def test_bees_pitch_wax_and_redstone(self):
        row={'states':{'honey_level':5}}
        details(None,0,POS,'beehive',{'Occupants':nbt([1,2,3])},row)
        card=self.block('beehive',row)
        self.has(card.lines,'§a5 / 5','§a3')
        self.assertEqual(('honey',1000),(card.meter_kind,card.meter))
        self.p['bees']=False
        self.assertFalse(self.block('beehive',row).lines)
        self.assertEqual('吉他',instrument('green_wool'))
        self.has(self.block('noteblock',{'note':24,'below':'gold_block'}).lines,'铃铛','F♯')
        self.has(self.block('tnt',{'states':{'explode_bit':True}}).lines,'不稳定')
        self.has(self.block('hopper',{'states':{'toggle_bit':True}}).lines,'漏斗已关闭')
        self.has(self.block('powered_comparator',{'signal':6,'states':{}}).lines,'红石强度: §f6')
        row={}
        details(None,0,POS,'standing_sign',{'IsWaxed':nbt(1),'Text':'SECRET'},row)
        self.assertEqual(MC+'honeycomb', self.block('standing_sign',row).badge['id'])
        self.assertNotIn('SECRET',repr(row))

    def test_brewing_campfire_and_lectern(self):
        data=brew(box([slot(0,'nether_wart'),slot(4,'blaze_powder',2)],CookTime=nbt(210),FuelAmount=nbt(19)))
        card=self.block('brewing_stand',{'brew':data},ticks=10)
        self.assertEqual(500,card.meter)
        self.assertEqual(2,len(card.stacks))
        self.has([s for _,s in card.named],'10 秒','19')
        r={}
        details(None,0,POS,'soul_campfire',{'Item2':slot(2,'beef'),'ItemTime2':nbt(380)},r)
        self.has(self.block('soul_campfire',r,ticks=20).named[0][1],'10 秒')
        r={}
        tag={'book':nbt({'tag':{'title':'书名','pages':nbt(['SECRET']*3)}}),'page':nbt(1)}
        details(None,0,POS,'lectern',tag,r)
        self.assertNotIn('SECRET',repr(r))
        self.has(self.block('lectern',r).lines,'2 / 3')

    def test_book_selection_and_empty_slots(self):
        f=Focus(POS,MC+'chiseled_bookshelf',0,(-14.5,151.75,102.),2)
        states={'direction':2}
        self.assertEqual('1',focus_book(f,states))
        f.hit=(-14.02,151.4,102.)
        self.assertEqual('3',focus_book(f,states))
        data={'id':f.name,'states':states,'books':{'1':brief('book'),'3':brief('enchanted_book',star=True)}}
        c=self.cards.block(data,None,0,0,False,f)
        self.assertEqual(MC+'enchanted_book',c.icon['id'])
        self.has(c.lines,'已附魔')
        self.assertEqual(2,len(self.cards.block(data,None,0,0,True,f).stacks))
        f.face=3
        self.assertIsNone(focus_book(f,states))

    def test_bookshelves_obstructions_and_fractional_power(self):
        lookup={(-13,151,102):MC+'bookshelf',(-13,152,102):'addon:magic',(-17,152,103):MC+'bookshelf'}
        self.rules.power['addon:magic']=.5
        info=Obj(GetBlockNew=lambda p,d:{'name':lookup.get(p,MC+'air')})
        self.assertEqual(2.5,enchant_power(info,0,POS,self.rules))
        lookup[(-14,152,102)]=MC+'glass'
        self.assertEqual(1.,enchant_power(info,0,POS,self.rules))

    def test_living_effects_and_timers(self):
        active=effects([{'effectName':'speed','amplifier':1,'duration':58,'duration_f':58.5},
                        {'effectName':'poison','duration':12},{'effectName':'invisibility','duration':-1}])
        self.assertEqual(1170,active[0][2])
        c=self.entity('wolf',{'effects':active,'owner':'Alex'},ticks=10)
        self.has(c.lines,'§a速度 II','0:58','§c中毒','∞','主人: §fAlex')
        self.lacks(self.entity('wolf',{'effects':active},ticks=245).lines,'中毒')
        for mob,tag,label in [('allay','AllayDuplicationCooldown','复制冷却'),('chicken','EggLayTime','产卵冷却'),
                              ('zombie_villager_v2','ConversionTime','转化时间')]:
            r={}
            describe_entity(r,mob,{tag:nbt(1200)},set(['timers']))
            self.has(self.entity(mob,r).lines,label,'1:00')
        self.p.update(effects=False,timers=False,owner=False)
        self.assertFalse(self.entity('wolf',{'effects':active,'owner':'Alex','timers':['egg',80]}).lines)

    def test_dropped_falling_spawner_and_sneak_gear(self):
        drop=compact(item('apple',10,customName='青苹果',userData={'Command':'SECRET'}))
        c=self.entity('item',{'drops':drop})
        self.has(c.title,'青苹果','10')
        self.assertNotIn('SECRET',repr(c.signature()))
        r={}
        describe_entity(r,'falling_block',{'FallingBlock':{'name':MC+'stone'}},set(['falling']))
        self.has(self.entity('falling_block',r).title,'石头')
        self.has(self.block('mob_spawner',{'spawn':MC+'cow'}).title,'（牛）')
        self.has(self.entity('villager_v2',{'job':'farmer','trade':4}).lines,'农民','专家')
        self.has(self.entity('llama',{'strength':3},sneak=True).lines,'3 / 5')

    def test_location_faces_and_distance(self):
        f=Focus(POS,MC+'stone',0,(-14.5,151.5,102.),2)
        picker=Picking.__new__(Picking)
        self.assertEqual([],picker.location_lines(f,self.p))
        picker.location=Obj(GetPos=lambda:(-14.5,151.5,99.5))
        self.p.update(position=True,face=True,distance=True)
        self.has(picker.location_lines(f,self.p),'北','-15 151 102','2.5 格')


class Visuals(Case):
    make_hud=make_hud

    def test_tool_and_mining_color_are_independent_of_text(self):
        stats=block_stats(MC+'diamond_ore',{},(),self.rules)
        c=self.block('diamond_ore',{'stats':stats},item('stone_pickaxe'),34)
        self.assertEqual(MC+'iron_pickaxe',c.tool['id'])
        self.assertFalse(c.can_drop or c.tool_ok)
        self.assertEqual(34,c.breaking)
        self.has(c.lines,'34%')
        self.p.update({'breakprogress.percent':False,'toolicons':False,'harvestable':False})
        d=self.block('diamond_ore',{'stats':stats},item('iron_pickaxe'),37)
        self.assertTrue(d.can_drop)
        self.assertEqual(37,d.breaking)
        self.assertFalse(d.lines or d.tool)
        wood=block_stats(MC+'oak_log',{},(),self.rules)
        self.assertEqual((MC+'wooden_axe',True,None),harvest_hint(wood,('',-1)))
        self.assertTrue(harvest_hint(wood,('axe',2))[2])
        self.p.update(toolicons=True)
        self.assertFalse(self.block('diamond_ore',{'stats':stats,'creative':True}).tool)
        self.p.update(toolcreative=True)
        self.assertIsNotNone(self.block('diamond_ore',{'stats':stats,'creative':True}).tool)

    def test_theme_switch_red_bar_and_no_stale_hud(self):
        hud,updates=self.make_hud()
        c=self.block('stone',{'stats':block_stats(MC+'stone',{},(),self.rules)},None,40)
        hud.show(c,(330,162),False,self.p)
        self.assertEqual('textures/wawla/break_bad',hud.controls['breaking'].value)
        self.assertEqual('textures/wawla/no',hud.controls['check'].value)
        self.assertEqual('textures/wawla/dark_base',hud.controls['fill'].value)
        self.p.update(dark=False)
        hud.show(c,(330,162),False,self.p)
        self.assertEqual('textures/wawla/base',hud.controls['fill'].value)
        self.assertEqual(2,len(updates))
        c=self.entity('zombie',{'hp':[11,30],'armor':5})
        hud.show(c,(330,162),False,self.p)
        self.assertEqual('textures/wawla/armor1',hud.controls['a2'].value)
        self.assertGreater(hud.controls['a2'].pos[1],hud.controls['h11'].pos[1])
        for k in ('breaking','check','tool','icon'):
            self.assertFalse(hud.controls[k].visible,k)

    def test_full_grid_stays_on_screen_and_pooled_controls_retire(self):
        hud,_=self.make_hud()
        chest=self.block('chest')
        chest.stacks=[brief('stone',i+2) for i in range(54)]
        chest.lines=['已用格数: 54 / 54']
        chest.tool={'id':MC+'wooden_axe'}
        chest.tool_ok=True
        for size in ((80,80),(256,145),(320,180),(568,340)):
            for scale in (50,77,100,125,171,200):
                self.p.update(x=100,y=0,scale=scale)
                hud.show(chest,size,True,self.p)
                x,y=hud.panel.pos
                w,h=hud.panel.size
                self.assertTrue(0<=x<x+w<=size[0] and 21<=y<y+h<=size[1])
                self.assertTrue(hud.controls['amount53'].visible)
                for key in hud.previous:
                    ctrl=hud.controls[key]
                    a,b=ctrl.pos
                    u,v=ctrl.size
                    self.assertTrue(0<=a<a+u<=w and 0<=b<b+v<=h,(size,scale,key,ctrl.pos,ctrl.size,(w,h)))
        hud.show(self.block('stone'),(568,340),False,self.p)
        self.assertFalse(any(hud.controls[k].visible for k in ('stack53','amount1','check','tool')))

    def test_ui_pool_and_textures(self):
        nodes=read_json(RP,'ui','wawla.json')['content']['controls'][0]['wawla_box']['controls']
        groups=dict(n.items()[0] for n in nodes)
        keys=set(groups)
        for name in ('status','grid'):
            keys.update(next(iter(n)) for n in groups[name]['controls'])
        for prefix,total in (('amount',54),('stack',54),('small',9),('caption',9),('a',50),('h',50)):
            self.assertTrue(all(prefix+str(i) in keys for i in range(total)))
        for name in ('armor1','armor2','dark_base','dark_upper','dark_lower','dark_gradient','yes','no',
                     'break_ok','break_bad','energy_fill','magic_fill','water_fill','honey_fill','crop_fill'):
            self.assertTrue(read(RP,'textures','wawla',name+'.png').startswith('\x89PNG'))

    def test_captured_ui(self):
        if not os.path.isfile(os.path.join(ROOT,'.tools','verify_jade_log.py')):
            self.skipTest('Local ModPC capture checks are outside the source distribution')
        from verify_jade_log import scene_checks, verify_mining, verify_fixtures
        files=glob.glob(os.path.join(ROOT,'.references','qa-jade-*.json'))
        self.assertTrue(files)
        for path in files:
            result=read_json(path)
            self.assertEqual(VERSION,result['pack'])
            scene_checks(result['scenes'])
            verify_mining(result['mining'])
            if 'renderFixtures' in result:
                verify_fixtures(result['renderFixtures'])
            self.lacks(read(path),'__id__','extraId','userData','playerId','account')
