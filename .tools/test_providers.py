# -*- coding: utf-8 -*-
from test_support import Case, MC, Obj, brief, item, nbt, server, enums
from WawlaScripts.common.values import inspected_item
from WawlaScripts.server.system import Inspector, Request
from WawlaScripts.server.providers import Providers, public_view
from WawlaScripts.client.system import Overlay
from WawlaScripts.client.targeting import Focus
from WawlaScripts.client.session import Session
from test_display import Display

make_hud=Display.make_hud.im_func
del Display
ADDRESS=(2,70,-2)
KEY='demo:tank'


class Integration(Case):
    make_hud=make_hud

    def example(self):
        return {'progress':{'value':1,'max':4}, 'energy':{'value':800,'max':1600},
                'fluid':{'label':'水','value':750,'max':1000},'slots':4,
                'items':[item('apple',3,userData={'Contents':'SECRET'})], 'private':'SECRET'}

    def test_whitelist_validation_and_long_counters(self):
        public=public_view(self.example(),False)
        self.assertNotIn('SECRET',repr(public))
        self.assertEqual({'store','progress','fluid','energy'},set(public))
        self.assertEqual('mB',public['fluid']['unit'])
        maxlong=9223372036854775807L
        self.assertEqual(str(maxlong),public_view({'energy':{'value':maxlong,'max':maxlong}},True)['energy']['value'])
        self.assertIsNone(public_view({'energy':{'value':-1,'max':4},'fluid':{},'progress':{'value':1,'max':0}},True))
        self.assertIsNone(public_view({'slots':1000,'items':[item('apple')],'energy':{'value':1,'max':float('nan')}},True))
        self.assertEqual({'store':{'state':'locked'}},public_view(dict(self.example(), Locked=True),True))

    def test_visuals_three_independent_bars_switches_and_text_fallback(self):
        public=public_view(self.example(),False)
        data={'id':KEY,'public':public}
        card=self.cards.block(data,None,0,0)
        self.assertEqual([250,500,750],[x[2] for x in card.gauges])
        self.assertEqual(['meter','energy','water'],[x[0] for x in card.gauges])
        self.assertEqual(1,len(card.named))
        hud,_=self.make_hud()
        for size in ((568,340),(256,145),(130,92)):
            self.p.update(scale=200)
            hud.show(card,size,True,self.p)
            w,h=hud.panel.size
            x,y=hud.panel.pos
            self.assertLessEqual(y+h,size[1])
            for key in hud.previous:
                c=hud.controls[key]
                self.assertTrue(0<=c.pos[0]<c.pos[0]+c.size[0]<=w and
                                0<=c.pos[1]<c.pos[1]+c.size[1]<=h,(size,key,c.pos,c.size))
            self.assertEqual('textures/wawla/water_fill',hud.controls['gauge2_fill'].value)
        self.p.update(energy_detail=True,fluid_detail=True)
        c=self.cards.entity(data,None,False,0,'Shift')
        self.assertEqual(1,len(c.gauges))
        self.p.update(meters=False,storage=False)
        c=self.cards.entity(data,None,True,0,'Shift')
        self.assertFalse(c.gauges or c.named)
        self.has(c.lines,'25%','800 / 1,600 FE','750 / 1,000 mB')
        hud.show(c,(568,340),False,self.p)
        self.assertFalse(hud.controls['gauge2_fill'].visible)
        self.p.update(energystorage=False,fluidstorage=False,customprogress=False)
        self.assertFalse(self.cards.entity(data,None,True,0,'Shift').lines)

    def test_actual_target_permission_and_detach(self):
        i=Inspector.__new__(Inspector)
        i.providers=Providers()
        rights,reads={},[]
        i.cf=Obj(CreatePlayer=lambda p:Obj(GetPlayerAbilities=lambda:rights))
        read=lambda *args:reads.append(args) or self.example()
        self.assertFalse(i.RegisterWawlaProvider(MC+'chest',read))
        self.assertFalse(i.RegisterWawlaProvider('bad id',read))
        self.assertFalse(i.RegisterWawlaProvider(KEY,'read'))
        self.assertTrue(i.RegisterWawlaProvider(KEY,read))
        msg={'__id__':'p','pos':ADDRESS,'universal':1}
        opt=Request(msg,False,True)
        target={'id':KEY}
        i.add_public_view(target,1,msg,opt)
        self.assertFalse(reads)
        rights['opencontainers']=True
        i.add_public_view({'id':MC+'chest'},1,msg,opt)
        self.assertFalse(reads)
        i.add_public_view(target,1,msg,opt)
        self.assertEqual([('p',1,ADDRESS,True)],reads)
        self.assertNotIn('SECRET',repr(target))
        self.assertTrue(i.RegisterWawlaProvider(KEY,None))
        i.add_public_view(target,1,msg,opt)
        self.assertEqual(1,len(reads))
        self.assertTrue(i.RegisterWawlaProvider(KEY,read,True))
        i.add_public_view(target,1,{'entity':'-10'},opt)
        self.assertEqual(('p',1,'-10',True),reads[1])

    def test_provider_request_invalidated_after_target_change(self):
        sent=[]
        s=Session(Obj(NotifyToServer=lambda event,msg:sent.append(msg)),self.cards)
        f=Focus(ADDRESS,KEY)
        s.select(f,1,False,0)
        self.assertTrue(sent[-1]['universal'])
        result={'seq':1,'target':{'id':KEY,'public':public_view(self.example(),False)}}
        self.assertTrue(s.accept(result,2))
        self.assertEqual(8,s.interval())
        self.p.update(energy_detail=True,fluid_detail=True)
        s.select(f,4,True,1)
        self.assertNotIn('public',s.data)
        s.select(Focus(ADDRESS,MC+'stone'),6,False,1)
        self.assertNotIn('universal',sent[-1])
        self.assertFalse(s.accept(result,7))

    def test_enchantments_clipped_and_no_lore(self):
        tag={'StoredEnchantments':nbt([nbt({'id':nbt(0),'lvl':nbt(4)}),nbt({'id':nbt(17),'lvl':nbt(3)})]),
             'display':{'Lore':['SECRET']}}
        stack=inspected_item(item('enchanted_book',userData=tag))
        self.assertEqual([[0,4],[17,3]],stack['enchants'])
        self.assertNotIn('SECRET',repr(stack))
        self.has(self.entity('item',{'drops':stack}).lines,'保护 IV','耐久 III')
        more=inspected_item(item('book',enchantData=[(n,300) for n in xrange(24)]))
        self.assertEqual(12,len(more['enchants']))
        self.assertTrue(all(p[1]==255 for p in more['enchants']))

    def test_lookup_prefers_displayed_item(self):
        h=Overlay.__new__(Overlay)
        h.names=self.names
        h.player=Obj(isSneaking=lambda:False)
        stack=brief('apple')
        h.session=Obj(target=Focus('42',MC+'item'),data={'id':MC+'item','drops':stack})
        self.assertEqual(stack,h.recipe_target())
        h.session=Obj(target=Focus(ADDRESS,MC+'frame'),data={'id':MC+'frame','frame':stack})
        self.assertEqual(stack,h.recipe_target())
        f=Focus(ADDRESS,MC+'chiseled_bookshelf',0,(2.5,70.75,-2.),2)
        book=brief('book')
        h.session=Obj(target=f,data={'id':f.name,'books':{'1':book},'states':{'direction':2}})
        self.assertEqual(book,h.recipe_target())
        h.player.isSneaking=lambda:True
        self.assertEqual(f.name,h.recipe_target()['id'])
