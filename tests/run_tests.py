"""단소히어로 회귀 테스트 (station.html)

Three.js 대신 가짜 THREE(STUB)를 넣고 게임 로직만 돌립니다. 화면은 그리지 않아요.
게임 내부는 window.__g 로 열려 있습니다 (G, P, enemies, newGame, tick, mkBoss ...).

준비:  pip install playwright && python -m playwright install chromium
실행:  python tests/run_tests.py            # 저장소 루트의 station.html
       python tests/run_tests.py 경로.html  # 다른 파일
       python tests/run_tests.py station.html guard save_resume   # 일부만
수정할 때마다 전부 통과하는지 확인하고 커밋하세요.
"""
import asyncio, os, sys
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
FILE = ARGS.pop(0) if ARGS and ARGS[0].endswith('.html') else os.path.join(HERE, '..', 'station.html')
ONLY = set(ARGS)
STUB = ("(()=>{const mk=()=>{const f=function(){};return new Proxy(f,{get:(t,k)=>{if(k===Symbol.toPrimitive)return()=>0;"
        "if(k==='then')return undefined;if(!(k in t))t[k]=mk();return t[k]},set:(t,k,v)=>{t[k]=v;return true},"
        "apply:()=>mk(),construct:()=>mk()})};window.THREE=mk()})();")
TIPS = "localStorage.setItem('danso3d-tips','{\"bin\":1,\"bench\":1,\"vend\":1,\"fire\":1,\"gd\":1,\"gr\":1,\"dd\":1}');"
# 공통 JS 도우미: 새 게임 시작, 첫 웨이브 정리, 키 입력, 프레임 진행
PRE = TIPS + """const g=__g,P=g.P,G=g.G;const run=n=>{for(let i=0;i<n;i++)g.tick(1/60)};
const kd=c=>window.dispatchEvent(new KeyboardEvent('keydown',{code:c})),ku=c=>window.dispatchEvent(new KeyboardEvent('keyup',{code:c}));
const tap=c=>{kd(c);g.tick(1/60);ku(c)};const idx=f=>g.LOOKS.findIndex(f);
const start=()=>{G.pick='d';g.newGame();G.state='play';run(20);g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(100);G.ptr=null;G.phase='fight';G.arrFn=null;for(const q of g.props)if(q.type==='bin')q.x=999};
const unlockGuard=()=>{P.lv=2;P.sk={...P.sk,k1:1}};
const boss=bk=>{const e=g.mkBoss(idx(l=>l.bk===bk),21.1,0);e.hp=e.max=2000;e.awake=true;e.intro=0;e.cd=99;e.ubT=99;e.said=1;e.bip=0;e.tkT=99;e.ang=-Math.PI/2;return e};
const face=e=>{e.x=21.1;e.z=0;P.x=20;P.z=0;P.ang=Math.PI/2;P.vx=P.vz=0};"""

TESTS = {}
def test(name):
    def d(f): TESTS[name] = f; return f
    return d

def json_arr(x):
    import json; return json.loads(re_dot(x))
def re_dot(x):
    import re; return re.sub(r"(?<![\d])\.(\d)", r"0.\1", x)

async def ev(pg, body, arg=None):
    return await pg.evaluate("async (A)=>{" + PRE + body + "}", arg)

@test('kit_files')
async def t_kit(pg):
    import json, re, struct
    root = os.path.dirname(os.path.abspath(FILE)); src = open(FILE, encoding='utf-8').read(); names = set()
    for k in ('char', 'gear', 'station', 'cabin', 'hall', 'stair', 'street', 'car', 'van'):
        d = open(os.path.join(root, 'models', k + '-kit.glb'), 'rb').read(); names |= {n['name'] for n in json.loads(d[20:20 + struct.unpack('<I', d[12:16])[0]])['nodes']}
    used = set(re.findall(r"(?:gK|kitInst)\('(\w+)'", src)) | set(re.findall(r'KIT\.([A-Z]\w+)', src))
    tex = [f for f in set(re.findall(r"kitTex\('([\w.]+)'", src)) if not os.path.exists(os.path.join(root, 'models', f))]
    miss = []
    for x in 'mf':
        d = open(os.path.join(root, 'models', 'people-%s.glb' % x), 'rb').read(); nn = {n.get('name') for n in json.loads(d[20:20 + struct.unpack('<I', d[12:16])[0]])['nodes']}
        miss += [x + n for n in ('Head', 'Top', 'Pants', 'Vest', 'Mask', 'ArmSkin', 'LegSkin') if x + n not in nn]
        miss += [f for f in ('%s_%s_%s.webp' % (x, p, t) for p in ('head', 'top', 'pants', 'vest', 'mask') for t in 'cn') if not os.path.exists(os.path.join(root, 'models', 'people', f))]
    mo = json.load(open(os.path.join(root, 'models', 'motion.json'), encoding='utf-8')); miss += [] if len(mo) else ['motion.json']
    return len(used) > 40 and used <= names and not tex and not miss, [len(used), sorted(used - names), tex, miss]

@test('build_mark')
async def t_build(pg):
    import re
    src = open(FILE, encoding='utf-8').read(); a = re.findall(r'<meta name="build" content="(\w+)">', src); b = re.findall(r'var cur="(\w+)"', src)
    return len(a) == 1 and a == b, [a, b]

@test('master_look')
async def t_master(pg):
    src = open(FILE, encoding='utf-8').read(); l = [x for x in src.split('\n') if "name:'무협고수'" in x]
    ok = len(l) == 1 and all(k in l[0] for k in ('rescue:true', 'vest:', 'bare:true', '주황색')) and 'jumper:' not in l[0]
    return ok and "if(s.rescue){const gl=" in src, len(l)

@test('load')
async def t_load(pg):
    r = await ev(pg, "start();run(120);return [P.hp>0, g.enemies.length>=0]")
    return all(r), r

@test('skill_pose')
async def t_skill_pose(pg):
    r = await ev(pg, "start();P.lv=6;P.sk={k1:1,k2:1};const e=boss('umb');face(e);P.inv=9;P.ki=100;const h=e.hp;tap('KeyT');const a=[P.skA,P.ki,e.hp<h];run(60);P.ki=100;tap('KeyG');const b=[P.skA,P.ki];run(60);return [a,b,P.skA]")
    return r == [['gb', 70, True], ['es', 50], 0], r

@test('skill_moves')
async def t_skill_moves(pg):
    # 헛점찌르기는 멀리서 파고들고, 발도술은 제자리에서 앞의 적만 베고, 대지강타는 뛰어내려 찍고, 음파밀치기는 적 공격 순간에 시간을 늦추고, 광역기는 적을 끌어모은다
    r = await ev(pg, """const o={};const reset=c=>{start();if(c==='j'){G.pick='j';g.newGame();G.state='play';run(20);g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(100);G.phase='fight';G.arrFn=null}P.lv=12;P.sk={k1:1,k2:1,s3:1};P.ki=300;P.x=20;P.z=0;P.ang=Math.PI/2;for(const q of g.props)q.x=999};
      const mob=(x,z=0)=>{const e=boss('umb');e.boss=false;e.x=x;e.z=z;e.hp=e.max=5000;e.awake=true;e.st='stun';e.stT=9;return e};
      reset('d');let e=mob(25.5);tap('KeyT');const early=e.hp;run(40);o.thrust=[early===5000,e.hp<5000,+(e.x-P.x).toFixed(1)<2.2,!P.lg];
      reset('j');e=mob(22.4);const m=mob(21.2,.4),far=mob(21.2,3),bk=mob(18.6);tap('KeyT');run(30);o.iai=[e.hp<5000,m.hp<5000,far.hp===5000,bk.hp===5000,Math.abs(P.x-20)<.3,!P.lg];reset('j');e=mob(24.5);tap('KeyT');run(20);o.iaiFar=[e.hp===5000,P.ki===300];
      reset('j');e=mob(24.5);tap('KeyG');const mid=e.hp;run(12);const up=P.y;run(30);o.leap=[mid===5000,up>.8,e.hp<5000,P.y===0,!P.lg];
      reset('d');e=mob(22);tap('KeyG');o.nowitch=!(P.wt>0);reset('d');e=mob(22);e.st='wind';e.stT=3;tap('KeyG');o.witch=P.wt>1.5;run(120);o.back=!(P.wt>0);
      for(const c of['d','j']){reset(c);e=mob(24.5);const x0=e.x;tap('KeyR');run(c==='j'?90:50);o['pull'+c]=e.x<x0-1.2}
      return o""")
    ok = all(all(v) if isinstance(v, list) else v for v in r.values())
    return ok, r

@test('ult_police_cap')
async def t_ult_cap(pg):
    # 두 주인공의 시간 정지 필살기: 특공대장·장갑차·로봇도 대상, 큰 보스는 한 번에 체력 35%까지만
    r = await ev(pg, """const o=[];for(const c of['d','j']){start();if(c==='j'){G.pick='j';g.newGame();G.state='play';run(20);g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(60)}P.lv=50;P.st.str=60;P.st.ki=60;P.sk={m1:5,s3:5};g.recalc();
      const e=boss('umb');face(e);const D=g.muDmg();o.push(g.muTarget()===e);e.hp=e.max=1000;g.muStart(e);run(260);o.push(!G.mu&&e.hp>=1000*(1-g.MUC)-1&&e.hp<900);e.hp=0;e.st='dead';
      const t=boss('umb');t.boss=false;t.sheriff=true;t.tier=3;face(t);o.push(g.muTarget()===t);t.tier=2;o.push(g.muTarget()!==t)}return o""")
    return all(r), r

@test('chief_runs')
async def t_chief_runs(pg):
    # 병원장은 장면을 건너뛰어도 실제로 달려서 비상구로 나간다
    r = await ev(pg, BIO + """g.bioSet(3);G.cs=null;G.quiet=1;P.x=53;P.z=0;G.chR=0;g.labOut();const a=G.chR;run(330);return [a,G.chR]""")
    return r == [1, 2], r

@test('hard_score')
async def t_hard_score(pg):
    # 고수 모드는 점수가 두 배, 초보와 1:1 대결은 그대로
    r = await ev(pg, """start();const S=n=>{const a=G.score;g.addScore(n);return G.score-a};P.S.score=0;G.mode='e';const a=S(100);G.mode='h';const b=S(100);G.mode='e';return [a,b]""")
    return r == [100, 200], r

@test('dash_attack')
async def t_dash_attack(pg):
    # 대시는 2.4~2.9m. 대시 공격은 허공이면 짧게 미끄러지고, 앞에 적이 있으면 뚫고 가지 않고 그 앞에서 멈춰 때린다
    r = await ev(pg, """const go=(at,ex)=>{start();G.cs=null;P.x=20;P.z=0;P.ang=Math.PI/2;P.dashCd=0;P.sinceDash=9;let e=null,h=0;if(ex){e=boss('umb');e.boss=false;e.hp=e.max=1e6;e.gdCd=1e9;e.cd=99;e.x=20+ex;e.z=0;h=e.hp}P.db=G.t+.2;run(16);const d=P.x-20;if(at){P.buf=.3;P.bufT='d';run(80)}else run(30);return [+(P.x-20).toFixed(2),e?e.hp<h:0,e?P.x<e.x:0]};
      return [go(0,0),go(1,0),go(1,5)]""")
    a, b, c = r
    return 2.3 < a[0] < 2.95 and 3 < b[0] < 5 and c[1] is True and c[2] is True, r

@test('perfect_dodge')
async def t_perfect_dodge(pg):
    # 맞기 직전 대시면 안 다치고 적의 시간이 느려지며, 다음 한 방만 1.6배. 늦게 피하면 보통 무적만
    r = await ev(pg, """start();const e=boss('umb');face(e);P.S.crit=0;P.S.def=0;const h=P.hp;P.dashT=.3;P.sinceDash=.05;P.inv=.36;g.hurtPlayer(e,50);const a=[P.hp===h,P.wt>0,P.pdT>G.t];
      G.hitstop=0;const At={dmg:20,r:2,kb:1,nb:1};e.st='walk';e.gdCd=1e9;let q=e.hp;g.hitEnemy(e,At,1);const d1=q-e.hp;e.st='walk';q=e.hp;g.hitEnemy(e,At,1);const d2=q-e.hp;
      P.wt=0;P.pdC=0;P.dashT=.05;P.sinceDash=.29;P.inv=.1;g.hurtPlayer(e,50);return [...a,Math.round(d1/d2*10)/10,P.wt,P.hp===h]""")
    return r == [True, True, True, 1.6, 0, True], r

@test('boss_break')
async def t_boss_break(pg):
    # 패링과 공격 끊기로 보스 자세 게이지가 차고, 다 차면 무방비가 되며 다음 게이지는 더 길다. 가만두면 줄어든다
    r = await ev(pg, """start();const e=boss('umb');face(e);g.grog(e,36);g.grog(e,36);const a=[e.gr,e.st];g.grog(e,36);const b=[e.st,Math.round(e.grm),e.gr,e.grT>G.t];g.grog(e,50);const c=e.gr;
      e.grT=0;e.st='walk';g.grog(e,50);e.grL=G.t-4;g.foeTick(1);return [...a,...b,c,Math.round(e.gr)]""")
    return r == [72, 'walk', 'stun', 130, 0, True, 0, 43], r

@test('final_blow')
async def t_final_blow(pg):
    # 자세가 무너진 보스에게 기술을 넣으면 결정타가 한 번만 크게 들어간다
    r = await ev(pg, """start();const e=boss('umb');face(e);e.hp=e.max=1e6;Math.random=()=>.99;e.grm=100;g.grog(e,120);const hit=()=>{const h=e.hp;g.hitEnemy(e,{dmg:100,aoe:1,nb:1,kiSkill:1},1);return h-e.hp};const a=hit(),b=hit();return [e.grF,Math.round(a/b*10)/10]""")
    return r == [1, 1.8], r

@test('wall_bounce')
async def t_wall_bounce(pg):
    # 콤보 마무리로 날아간 적이 벽에 부딪히면 피해를 더 받고 반대쪽으로 튕겨 나온다
    r = await ev(pg, """start();const e=boss('umb');e.boss=false;e.hp=e.max=1e6;P.x=50;e.x=59;e.z=0;e.st='down';e.stT=1.4;e.dinvT=G.t+1.4;e.vy=3.4;e.kx=6;e.kz=0;e.kickT=G.t+.6;const h=e.hp;let b=0;for(let i=0;i<30;i++){run(1);if(e.kx<-1)b=1}return [b,e.hp<h,e.st]""")
    return r == [1, True, 'down'], r

@test('combo_rank')
async def t_combo_rank(pg):
    # 10연타부터 등급 이름이 붙고 점수와 기를 받는다. 맞으면 처음부터 다시 센다
    r = await ev(pg, """start();const e=boss('umb');face(e);e.hp=e.max=1e6;P.ki=0;G.combo=0;const hit=()=>g.hitEnemy(e,{dmg:5,aoe:1,nb:1,kiSkill:1},1);const T=()=>(document.querySelector('#combo i')||{}).textContent||'';for(let i=0;i<9;i++)hit();const a=[G.combo,T()],k=P.ki;hit();const b=[G.combo,T(),Math.round((P.ki-k)*100)/100];P.inv=0;P.guard=false;P.dashT=0;g.hurtPlayer(e,10,true);return [...a,...b,G.combo]""")
    return r == [9, '', 10, '좋아', 1.2, 0], r

@test('perk_pick')
async def t_perk(pg):
    # 보스를 잡으면 강화 셋이 뜨고 게임이 멈춘다. 고르면 저장되어 피해가 늘고, 3단계가 끝이며, 처음부터 시작하면 비워진다
    r = await ev(pg, """start();G.pkT=1;g.pkReset();const e=boss('umb');face(e);e.hp=e.max=1e6;Math.random=()=>.99;const hit=()=>{const h=e.hp;g.hitEnemy(e,{dmg:100,aoe:1,nb:1},1);return h-e.hp};const d0=hit();g.pkOpen();const a=[G.pause,G.pkw.length,new Set(G.pkw).size];G.pkw=['atk','def','ki'];G.pkS=-999;g.pkPick(0);const d1=hit(),b=[G.pause,g.PK('atk'),d1>d0,JSON.parse(localStorage.getItem(G.pkId)).atk];const sh=g.pkHtml().includes('매운 손 1단계');for(let i=0;i<4;i++){G.pkw=['atk'];G.pkS=-999;g.pkPick(0)}const c=g.PK('atk');let q=0;for(let i=0;i<20;i++){g.pkOpen();if(G.pkw.includes('atk'))q++}g.pkReset();return [...a,...b,sh,c,q,g.PK('atk')]""")
    return r == [True, 3, 3, False, 1, True, 1, True, 3, 0, 0], r

@test('occluder_fade')
async def t_occ(pg):
    # 승강장 자판기와 간판이 카메라와 주인공 사이를 막으면 비치고, 비키면 다시 또렷해진다
    r = await ev(pg, """start();G.zone='plat';G.cs=null;const v=g.OCC.find(o=>o.x===18.25&&o.y0<0),sim=()=>{for(let i=0;i<60;i++)g.occTick(.05);return v.k};Object.assign(g.camPos,{x:15.5,y:2.4,z:1.1});P.x=20.5;P.z=1.1;P.y=0;const a=sim(),o=v.ms()[0].material.opacity;Object.assign(g.camPos,{x:18.3,y:2.4,z:v.z});P.x=21;P.z=v.z;const nr=sim();Object.assign(g.camPos,{x:15.5,y:2.4,z:-2});P.z=-2;return [a<.25,o<.25,nr,sim(),v.ms()[0].material.opacity]""")
    return r == [True, True, 0, 1, 1], r

@test('offscreen_warn')
async def t_thr(pg):
    # 화면 밖에서 공격을 준비하는 적은 방향이 표시되고, 준비가 아니거나 너무 멀면 표시되지 않는다
    r = await ev(pg, """start();G.cs=null;G.pause=false;G.bint=0;const e=boss('umb');Object.assign(g.camPos,{x:P.x-4.5,y:2.4,z:P.z});Object.assign(g.camTgt,{x:P.x+.6,y:1.3,z:P.z});e.npc=0;const at=(x,z,st)=>{e.x=P.x+x;e.z=P.z+z;e.st=st;return g.thrList().filter(q=>q[1]>0)};const b=at(-7,0,'wind'),rt=at(-7,3,'wind'),lf=at(-7,-3,'wind');return [b.length,Math.abs(b[0][0])>3,rt[0][0]>0,lf[0][0]<0,at(-7,0,'walk').length,at(-15,0,'wind').length]""")
    return r == [1, True, True, True, 0, 0], r

@test('npc_occluder')
async def t_npco(pg):
    # 승객이 카메라와 주인공 사이에 서면 감추고, 비키면 다시 보인다
    r = await ev(pg, """start();G.cs=null;G.cineOn=false;const n={x:P.x-2,z:P.z,rig:{root:{visible:true}}},keep=g.npcs.splice(0);g.npcs.push(n);Object.assign(g.camPos,{x:P.x-4.5,y:2.4,z:P.z});g.occTick(.05);const a=n.rig.root.visible;n.z=P.z+2;g.occTick(.05);const b=n.rig.root.visible;n.x=P.x+1;n.z=P.z;g.occTick(.05);const c=n.rig.root.visible;g.npcs.splice(0);g.npcs.push(...keep);return [a,b,c]""")
    return r == [False, True, True], r

@test('danger_feel')
async def t_dang(pg):
    # 맞으면 진동이 울리고, 체력이 30% 아래면 화면 가장자리가 붉어지며, 회복하면 사라진다
    r = await ev(pg, """start();G.cs=null;const L=[];Object.defineProperty(navigator,'vibrate',{value:q=>{L.push(q);return true},configurable:true});const lv=()=>document.getElementById('lowv').classList.contains('on');P.hp=P.max;g.hud();const a=lv(),e=boss('umb');P.inv=0;P.guard=false;P.dashT=0;g.hurtPlayer(e,5);const n=L.length;P.hp=P.max*.2;g.hud();const b=lv();P.hp=P.max;g.hud();return [a,n>0,b,lv()]""")
    return r == [False, True, True, False], r

@test('foe_occluder')
async def t_foeo(pg):
    # 적이 카메라 코앞을 막으면 몸만 감추고 공격 방향은 표시하며, 비키거나 쓰러지면 다시 보인다
    r = await ev(pg, """start();G.cs=null;G.cineOn=false;G.pause=false;G.bint=0;const e=boss('umb');e.npc=0;Object.assign(g.camPos,{x:P.x-3.3,y:2,z:P.z});Object.assign(g.camTgt,{x:P.x+.6,y:1.3,z:P.z});const at=(x,st)=>{e.x=P.x+x;e.z=P.z;e.st=st;g.occTick(.05);return e.rig.root.visible};const a=at(-2.2,'wind'),n=g.thrList().length;return [a,n,at(-.8,'wind'),at(-2.2,'walk'),at(-2.2,'dead'),at(3,'walk'),(P.dead=true,at(-2.2,'walk'))]""")
    return r == [False, 1, True, False, True, True, False], r

@test('boss_rank')
async def t_brank(pg):
    # 보스전 평가: 안 맞고 잘 치면 S, 많이 맞으면 내려간다. S면 강화를 넷 중에서 고르고 표시는 한 번만 한다
    r = await ev(pg, """start();G.pkT=1;g.pkReset();const q=(h,c,p)=>g.rkOf({h,c,p}).g;G.rkR=g.rkOf({h:1,c:30,p:2});g.pkOpen();const n=G.pkw.length,t=document.getElementById('pkr').textContent.includes('30연타');G.pkS=-999;g.pkPick(3);const v=G.pause;g.pkOpen();const m=G.pkw.length,u=document.getElementById('pkr').textContent;G.pkS=-999;g.pkPick(0);g.pkReset();G.rk=null;G.rkE=null;const e=boss('umb');face(e);e.npc=0;e.hp=e.max=1e6;g.hitEnemy(e,{dmg:5,aoe:1,nb:1},1);const w=!!G.rk;return [w,q(0,0,0),q(4,20,0),q(9,20,1),q(20,10,0),n,t,v,m,u]""")
    return r == [True, 'S', 'A', 'B', 'C', 4, True, False, 3, ''], r

@test('ko_tip')
async def t_ko(pg):
    # 쓰러지면 상대 이름과 피하는 법이 나오고, 다시 시작하면 사라진다. 게임 도중 설정 단추가 있다
    r = await ev(pg, """start();G.cs=null;const o=document.getElementById('ovk'),e=boss('umb');P.inv=0;P.guard=false;P.dashT=0;P.hp=P.max;g.hurtPlayer(e,5);const n=!!P.koL&&P.koL.name;g.koTip();const a=!o.hidden&&o.textContent.startsWith(n);P.koL=null;g.koTip();const b=o.hidden,h=g.drawCfgTab();return [!!n,a,b,h.includes('data-cf="snd:0"')&&h.includes('data-cf="gfx:2"')]""")
    return r == [True, True, True, True], r

@test('play_speed')
async def t_speed(pg):
    # 싸울 때만 기본 0.88배, 단추로 0.78배와 1배. 대결은 늘 0.88배, 대사 장면은 1배. 고른 값은 저장된다
    r = await ev(pg, """start();G.cs=null;G.mu=null;G.duelMode=false;const o=[];for(const v of[0,1,2]){g.spdSet(v,1);o.push(g.playRate())}G.duelMode=true;o.push(g.playRate());G.duelMode=false;G.cs={};o.push(g.playRate());G.cs=null;o.push(localStorage.getItem('danso3d-spd'),g.drawCfgTab().includes('data-cf="spd:1"'));document.getElementById('spdb').click();o.push(g.playRate());return o""")
    return r == [.88, .78, 1, .88, 1, '2', True, .88], r

@test('stat_cap')
async def t_statcap(pg, reload):
    # 능력치 하나에 100포인트까지 넣을 수 있고, 저장했다가 불러와도 깎이지 않는다
    await ev(pg, "localStorage.setItem('danso3d-prog',JSON.stringify({d:{lv:50,xp:0,pts:9,st:{str:99,def:100,agi:100,vit:0,ki:100},sk:{}},j:null,seen:[],al:[0,0]}));localStorage.setItem('danso3d-char','d');return 1")
    pg2 = await reload()
    r = await ev(pg2, """start();const a={...P.st};P.lv=50;P.st={str:99,def:100,agi:100,vit:0,ki:100};P.pts=9;g.recalc();document.getElementById('stb').click();
      const B=k=>document.querySelector('#stw [data-k='+k+']');const o=[B('str').disabled,B('agi').disabled];B('str').click();o.push(P.st.str,P.pts,B('str').disabled);B('str').click();o.push(P.st.str,P.pts);return [a,o]""")
    return r == [{'str': 99, 'def': 100, 'agi': 100, 'vit': 0, 'ki': 100}, [False, True, 100, 8, True, 100, 8]], r

@test('hero_speed_ki')
async def t_hsk(pg):
    # 단소 히어로는 자르반보다 빠르되 차이는 30% 안쪽, 기강 통은 1포인트마다 5씩 똑같이 커진다
    r = await ev(pg, """const o={};for(const c of['d','j']){start();G.pick=c;g.newGame();G.state='play';o[c]=[];for(const [lv,ag,q] of[[1,0,0],[20,10,0],[30,20,1],[40,40,2]]){P.lv=lv;P.st.agi=ag;for(const k in P.eq)if(P.eq[k]&&q){P.eq[k].b=P.eq[k].g=q*2;P.eq[k].lv=q*4}g.recalc();o[c].push([1+P.S.spd,1+P.S.aspd])}}
      const rt=o.d.map((v,i)=>v.map((x,k)=>+(x/o.j[i][k]).toFixed(3)));const T=n=>{P.st.ki=n;P.ki=0;g.addKi(1e6);return P.ki};const U=n=>{T(n);P.lv=20;P.sk={m1:1,s3:1};run(6);return +document.getElementById('tMU').textContent.replace(/\\D/g,'').slice(-3)};return [rt,T(0),T(10),T(40),[U(0),U(10),U(15),U(40)].join()==='150,150,175,200']""")
    return all(1.05 < x < 1.3 for v in r[0] for x in v) and r[1:] == [100, 150, 300, True], r

@test('car_yaw')
async def t_caryaw(pg):
    # 객차 안에서는 시점이 앞뒤 방향에서 53도 안쪽에만 머물러 카메라가 머리 위에 붙지 않는다
    r = await ev(pg, """start();const H=Math.PI/2,o=[];for(const c of [H,-H,1,-2])for(let a=-3.1;a<3.2;a+=.1)o.push(Math.abs(Math.sin(g.carYaw(a,c))));return [Math.min(...o),g.carYaw(H,-H),g.carYaw(-H,H),g.carYaw(0,H)>0,g.carYaw(0,-H)<0]""")
    return r[0] > .6 and abs(r[1] - 1.5708) < .01 and abs(r[2] + 1.5708) < .01 and r[3] and r[4], r

@test('gear_repair')
async def t_gearrep(pg):
    # 깨진 장비 저장도 바로잡아 읽는다: 강화는 0~10, 번호가 없으면 새로 매기고, 장비가 아닌 것은 버린다
    r = await ev(pg, """start();const D=(id,lv)=>({id,s:'vest',b:1,g:1,lv});const ok=g.gearApply({eq:{danso:{id:1,s:'danso',b:0,g:0,lv:7},vest:D(2,{})},gear:[D(3,1e9),D([],-4),D(5,'x'),D(6,9),null,'x',5],mat:{}});return [ok,P.eq.danso.lv,P.eq.vest.lv,P.gear.map(q=>q.lv),P.gear.every(q=>Number.isFinite(q.id)),new Set(P.gear.map(q=>q.id)).size]""")
    return r == [True, 7, 0, [10, 0, 0, 9], True, 4], r

@test('resume_scale')
async def t_resume_scale(pg):
    # 시작 화면에서 이어 할 때 처음 깔리는 적과 역 보스에도 레벨 보정이 걸린다(전에는 첫 적만 빠져 고수 저레벨이 한 대에 쓰러졌다)
    r = await ev(pg, """start();const o=[],F=()=>{const z=g.enemies.find(e=>e.kind==='zombie'),b=g.enemies.find(e=>e.boss);return [z.dm,z.max,b?b.dm:0,b?b.max:0].map(v=>+v.toFixed(3))};
      for(const [m,k,w,lv] of[['h','locHD',1,2],['e','locD',3,30],['h','locHD',3,30]]){const q=[];for(const re of[1,0]){G.mode=m;G.pick='d';g.setChar('d');g.PR.d={lv,xp:0,pts:0,st:{str:lv*2,vit:lv*2,def:lv,agi:0,ki:0},sk:{k1:1},spt:0};for(const x in g.PR)if(/^loc/.test(x))g.PR[x]=null;g.PR[k]={route:2,w,bn:w-1,mx:w,rd:0,fd:0,rb:0,hall:0,cp:0,pw:1,bio:0,c:0,k:0,t:Date.now(),sc:10};G.resume=true;G.state='title';g.newGame();if(!re){g.enemies.splice(0);g.spawnWave()}q.push(JSON.stringify(F()))}o.push(q[0]===q[1],G.state)}return o""")
    return r == [True, 'play'] * 3, r

@test('cs_hold')
async def t_cs_hold(pg):
    # 장면이 끝나고 어두워지는 동안 마지막 화면을 붙잡아 둔다: 전투 버튼이 잠깐 뜨거나 카메라가 튀지 않는다. 맵이 바뀌면 풀린다
    r = await ev(pg, BIO + """g.bioSet(2);run(5);const st=document.getElementById('stage'),o=[!!G.cs,st.classList.contains('cine')];const c={...g.camPos};G.cs=null;G.trans=true;run(12);o.push(st.classList.contains('cine'),!!G.cineOn,Math.hypot(g.camPos.x-c.x,g.camPos.z-c.z)<1.5);G.trans=false;run(12);o.push(st.classList.contains('cine'),!!G.cineOn);/* 싸우다가 화면이 바뀔 때는 숨기지 않는다 */G.trans=true;run(12);o.push(st.classList.contains('cine'));return o""")
    return r == [True, True, True, True, True, False, False, False], r

@test('cs_cut')
async def t_cs_cut(pg):
    # 장면이 끝나면 카메라가 반대로 홱 돌거나 멀리서 날아오지 않고 주인공 뒤로 바로 온다. 비슷한 자리면 부드럽게 잇는다
    r = await ev(pg, BIO + """g.bioSet(3);run(5);const m=(dx,tx)=>{G.cs={t:0,i:0,dur:9,ev:[],end(){},cam:()=>[P.x+dx,2,P.z,P.x+tx,1.3,P.z]};run(20);G.cs=null;run(1);const d=Math.hypot(g.camPos.x-P.x,g.camPos.z-P.z);run(80);return [d,Math.hypot(g.camPos.x-P.x,g.camPos.z-P.z),+P.x.toFixed(2)]};P.x=20;g.setYaw(0);m(3,-1);const a=m(3,-1),b=m(12,20),c=m(-5.6,1);return [a,b,c].map(q=>+Math.abs(q[0]-q[1]).toFixed(2))""")
    return r[0] < .3 and r[1] < .3 and r[2] > .3, r

@test('hall_camera')
async def t_hallcam(pg):
    # 대합실 카메라가 편의점 벽 뒤로 들어가지 않는다
    r = await ev(pg, """start();const at=(x,z,cx,cz)=>{P.x=x;P.z=z;return g.hallCam(cx,cz)};return [at(30,0,28,-4),at(36,-4,33,-4),at(20,-4,23,-4),at(28,-4,36,-4),at(40,0,36,0)]""")
    ok = r[0][1] > -2.3 and r[1][0] > 34.2 and r[2][0] < 21.9 and r[3][0] < 34.2 and r[4] == [36, 0]
    return ok, r

@test('prop_slam')
async def t_pslam(pg):
    # 콤보 마무리로 날아간 적이 자판기에 부딪히면 자판기가 부서지고 벽꽝보다 피해가 크다
    r = await ev(pg, """start();const v=g.props.find(p=>p.type==='vend'&&!p.dead);const go=(x,z,kx)=>{const e=boss('umb');e.boss=false;e.hp=e.max=1e6;e.x=x;e.z=z;e.st='down';e.stT=1.4;e.dinvT=G.t+1.4;e.vy=3.4;e.kx=kx;e.kz=0;e.kickT=G.t+.6;const h=e.hp;for(let i=0;i<24;i++)run(1);const d=h-e.hp;e.st='dead';e.stT=0;run(1);return d};P.x=40;P.z=-2;const w=go(59,0,6),a=v.dead,b=go(v.x-1.4,v.z,6);return [!!a,!!v.dead,w>0,b>w]""")
    return r == [False, True, True, True], r

@test('atk_assist')
async def t_assist(pg):
    # 살짝 먼 적에게 미끄러져 가며 때리고, 스틱을 놓고 있으면 바로 뒤의 적도 돌아서 때린다. 아주 먼 적은 끌려가지 않는다. 일찍 누른 대시는 기억한다
    r = await ev(pg, """const go=(dx,ang)=>{start();P.x=20;P.z=0;P.ang=ang;const e=boss('umb');e.boss=false;e.hp=e.max=1e6;e.x=20+dx;e.z=0;const h=e.hp;run(2);g.pressed.atk=true;run(24);return [e.hp<h,+(P.x-20).toFixed(2)]};const f=Math.PI/2;const a=go(2.9,f),b=go(-1.2,f),c=go(5,f);start();P.x=20;P.z=0;P.dashCd=.15;P.dashT=0;g.pressed.dash=true;run(2);const d0=P.dashT>0;run(12);return [a[0],a[1]>.9,b[0],c[0],c[1]<1,d0,P.dashT>0]""")
    return r == [True, True, True, False, True, False, True], r

@test('hold_attack')
async def t_hold(pg):
    # 공격을 누르고 있으면 계속 때리고, 떼면 멈춘다
    r = await ev(pg, """start();P.x=20;P.z=0;P.ang=Math.PI/2;const e=boss('umb');e.boss=false;e.hp=e.max=1e6;let n=0,h=e.hp;const go=t=>{n=0;for(let i=0;i<t;i++){e.x=21.2;e.z=0;e.st='stun';e.stT=1;P.x=20;P.z=0;P.hurtT=0;run(1);if(e.hp<h){n++;h=e.hp}}return n};g.pressed.atk=true;g.held.atk=true;const a=go(180);g.held.atk=false;go(60);const b=go(90);return [a,b]""")
    return r[0] >= 4 and r[1] == 0, r

@test('seoul_checkpoint')
async def t_seoul_ck(pg):
    # 서울 거리에서 세 번째 중간 보스에게 지면 물리친 두 명은 건너뛰고, 첫 번째에게 지면 처음부터 시작한다
    r = await ev(pg, """const o=[];for(const [mid,h] of[[1,'j'],[3,'d']]){start();G.pick=h;g.newGame();G.wave=5;G.bn=3;G.hallCleared=true;G.sv={w:5,c:0};g.enterSeoul();const m0=G.midN;G.midN=G.thN=mid;P.inv=0;P.shield=0;P.hp=1;const e=boss('umb');for(let i=0;i<50&&!P.dead;i++){P.inv=0;g.hurtPlayer(e,99,1);run(1)}const dead=P.dead;P.dead=false;P.hp=P.max;G.state='play';g.enterSeoul();o.push([m0,dead,G.midN,G.thN])}return o""")
    return r == [[0, True, 0, 0], [0, True, 2, 2]], r

@test('bubble_size')
async def t_bub(pg):
    # 말풍선은 카메라 코앞에서도 화면을 덮지 않는다: 거리에 비례해 작아진다. 가짜 3D에는 크기가 남지 않아서 set을 가로채 잰다
    r = await ev(pg, """start();run(5);const e=boss('umb'),o=[],q=[];let k=0,y=0,p=null;const hook=()=>{const b=e.bub;b.scale={set:(a,h)=>{k=h}};b.position={x:0,y:0,z:0,set(a,b,c){this.x=a;this.y=b;this.z=c}}};
      g.shout(e,'시험');hook();const c=g.camPos;for(const d of[1,2,6]){e.x=c.x+d;e.z=c.z;e.y=c.y-2.45;e.bubT=2;g.bubMove(e,0);o.push(+(k/d).toFixed(3))}
      /* 싸우는 중 보스의 말풍선은 다른 자리에서 그린다 */const v=g.cam.position;e.y=0;for(const d of[.6,1.2,3,6]){g.shout(e,'시험');hook();e.st='walk';e.hp=e.max=1e6;k=0;g.cam.position.x=P.x-d;g.cam.position.y=2.5;g.cam.position.z=P.z;e.x=P.x;e.z=P.z;P.inv=9;run(1);const b=e.bub.position;q.push(+(k/Math.hypot(b.x-g.cam.position.x,b.y-g.cam.position.y,b.z-g.cam.position.z)).toFixed(3))}return [o,q]""")
    v = r[0] + r[1]
    return all(isinstance(x, (int, float)) and .05 < x < .125 for x in v) and abs(r[0][0] - r[0][2]) < .01, r

@test('stat_window')
async def t_stat_window(pg):
    # 능력치 창: 스크롤 없이 다 보이고, +를 누르고 있으면 계속 오르며, 보스 기록은 따로 있다. 역이 아닌 곳에는 '역'을 붙이지 않는다
    r = await ev(pg, """start();P.pts=40;P.st={str:0,def:0,agi:0,vit:98,ki:0};g.recalc();G.tab='st';g.openStats();const w=document.getElementById('stw'),q=s=>w.querySelector(s),o=[w.querySelectorAll('.stp').length,w.scrollHeight<=w.clientHeight+1,!!q('.rks')];
      const dn=k=>q('[data-k='+k+']').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true})),wait=t=>new Promise(r=>setTimeout(r,t));dn('str');await wait(900);window.dispatchEvent(new PointerEvent('pointerup'));const n=P.st.str;await wait(250);o.push(n>2,P.st.str===n,P.pts===40-n);
      dn('vit');await wait(900);window.dispatchEvent(new PointerEvent('pointerup'));o.push(P.st.vit,q('[data-k=vit]').disabled);q('[data-t=rc]').click();o.push(!!q('.rks'));q('#stx').click();o.push(w.hidden);return o""")
    q = await ev(pg, """const R=document.getElementById('rkm'),b=document.getElementById('rkx');R.hidden=false;const o=document.getElementById('rkl');o.innerHTML='<li>가</li>'.repeat(40);const c=R.firstElementChild;c.scrollTop=9999;const x=b.getBoundingClientRect(),y=c.getBoundingClientRect(),r=[c.scrollTop>0,x.top>=y.top&&x.bottom<=y.top+80];b.click();return [...r,R.hidden,g.rkPlace({station:'청담',wave:3}),g.rkPlace({station:'한강 다리',wave:7})]""")
    return r == [5, True, False, True, True, True, 100, True, True, True] and q == [True, True, True, '청담역 · 3번째 역', '한강 다리'], [r, q]

@test('result_phone')
async def t_result_phone(pg):
    # 폰 크기에서 완주 화면의 버튼이 아래로 잘리지 않고, 감염 글씨가 콤보 숫자와 겹치지 않는다
    v = pg.viewport_size
    o = []
    try:
        for w, h in ((844, 390), (667, 375)):
            await pg.set_viewport_size({'width': w, 'height': h})
            o.append(await ev(pg, """start();P.lv=45;G.bio=10;g.bioWin();await new Promise(r=>setTimeout(r,2200));const v=document.getElementById('ov'),b=document.getElementById('duelb').getBoundingClientRect(),q=[v.hidden,v.scrollHeight-v.clientHeight,b.height>0&&b.bottom<=innerHeight];
              v.hidden=true;const m=document.getElementById('itm'),h=m.innerHTML,c=m.className;m.className='vir';m.innerHTML='<span>감염 82%</span><small>곧 증상이 나타납니다</small>';m.hidden=false;const x=m.getBoundingClientRect(),y=document.getElementById('combo').getBoundingClientRect();q.push(x.bottom<=y.top+1);m.hidden=true;m.innerHTML=h;m.className=c;return q"""))
    finally:
        if v:
            await pg.set_viewport_size(v)
    return all(not q[0] and q[1] <= 1 and q[2] and q[3] for q in o), o

@test('outfit_cache')
async def t_outfit_cache(pg):
    # 옷 그림은 정해진 장수까지만 두고, 화면에 있는 사람의 옷은 지우지 않으며, 지운 옷은 다시 그린다 (시험용 three.js에는 진짜 그림이 없어 보관함만 본다)
    r = await ev(pg, """start();const O=g.PPL.ov;for(const k in O)delete O[k];const mk=()=>({off:0,dispose(){this.off++}}),a=mk(),b=mk();O['시험a']=a;O['시험b']=b;for(let i=0;i<60;i++)O['시험'+i]=mk();
      const tv=g.scene.traverse;g.scene.traverse=f=>f({isMesh:true,material:{map:a}});try{for(let i=0;i<40;i++)g.ovTex('새'+i,()=>{})}finally{g.scene.traverse=tv}
      const n=Object.keys(O).length,o=[n<=g.OVMAX+1,O['시험a']===a,a.off,!O['시험b'],b.off];g.ovTex('시험b',()=>{});o.push(!!O['시험b']&&O['시험b']!==b);for(const k in O)delete O[k];return o""")
    return r == [True, True, 0, True, 1, True], r

@test('stat_phone')
async def t_stat_phone(pg):
    # 폰 크기에서도 능력치 다섯 줄이 스크롤 없이 다 보이고, 제목 하나뿐인 창은 제목이 닫기 버튼과 같은 줄에 있다
    v = pg.viewport_size
    o = []
    try:
        for w, h in ((844, 390), (667, 375)):
            await pg.set_viewport_size({'width': w, 'height': h})
            o.append(await ev(pg, """start();P.pts=12;P.lv=40;G.tab='st';await new Promise(r=>setTimeout(r,250));g.openStats();const w=document.getElementById('stw'),a=[w.scrollHeight-w.clientHeight];w.querySelector('#stx').click();
              for(const t of['eq','it','dx','cf']){G.tab=t;g.openStats();const h=[...w.querySelectorAll('h3')],x=w.querySelector('#stx').getBoundingClientRect(),y=h[0].getBoundingClientRect();a.push(h.length===1&&!!h[0].closest('.tabs')&&Math.abs(x.top+x.height/2-y.top-y.height/2)<12);w.querySelector('#stx').click()}return a"""))
    finally:
        if v:
            await pg.set_viewport_size(v)
    return all(q[0] <= 1 and all(q[1:]) for q in o), o

@test('rank_window')
async def t_rank_window(pg):
    # 랭킹 창: 10위 밖인 내 기록은 맨 아래 덧붙고 내 줄이 표시된다. 1:1 대결 탭도 창 안에서 바뀐다
    r = await ev(pg, """const B=[...Array(14)].map((_,i)=>({id:i+1,name:'가'+i,lv:50-i,score:10,at:i,station:'청담',wave:1}));g.rkShow(B,{id:13},[{uid:'z',name:'대결왕',win:3,loss:1,rating:1040}]);const L=()=>[...document.querySelectorAll('#rkl li')],o=[L().length,L()[10].className,L()[10].firstChild.textContent,L()[9].firstChild.textContent];g.rkShow(B,{id:2});o.push(L().length,L()[1].className,L()[1].firstChild.textContent);
      const T=q=>document.querySelector('#rtb2 [data-rt='+q+']').click();T('d');o.push(L().length,L()[0].textContent.includes('대결왕'));T('s');o.push(L().length);return o""")
    return r == [11, 'me', '13', '10', 10, 'me', '2', 1, True, 10], r

@test('boss_report')
async def t_report(pg):
    # 보스 성적표: 가장 좋은 평가만 남고, 낮은 평가로 덮어쓰지 않는다. 표의 보스 이름이 모두 있다
    r = await ev(pg, """start();const k='danso3d-rk-';for(const q of Object.keys(localStorage))if(q.startsWith(k))localStorage.removeItem(q);const a=g.rkSave('jb',{g:'B'}),b=g.rkSave('jb',{g:'S'}),c=g.rkSave('jb',{g:'C'}),h=g.rkHtml();return [a,b,c,g.rkBest().jb,h.includes('무협고수'),h.includes('S 1/15'),g.RKB.every(q=>q==='rival'||idx(l=>l.bk===q)>=0)]""")
    return r == [False, True, False, 'S', True, True, True], r

@test('pal_aid')
async def t_pal_aid(pg):
    # 최종전에서 밀리거나 보스가 절반이 되면 고르지 않은 쪽 주인공만 한 번 도우러 온다
    r = await ev(pg, BIO + """const o=[];for(const [h,low] of[['d',1],['j',0]]){start();G.pick=h;g.newGame();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(6);G.cs=null;G.quiet=1;g.enemies.length=0;const e=g.monSpawn('chief',20,0,{still:1});e.bip=0;e.said=1;e.han.in=1;e.han.m='deck';e.han.mt=0;e.han.cd=99;G.hallBoss=e;G.phase='bioBoss';P.x=16;P.z=0;P.hp=P.max;run(5);const a=!!G.aid;
      if(low)P.hp=P.max*.3;else e.hp=e.max*.45;run(3);const A=G.aid,h0=e.hp;for(let i=0;i<600;i++){P.inv=9;e.han.cd=99;run(1)}o.push([a,A&&A.name,A&&A.L.length,G.aid===A,e.hp<h0,P.hp>P.max*.3])}return o""")
    return r == [[False, '자르반', 1, True, True, True], [False, '단소히어로', 1, True, True, True]], r

@test('boss_loot_rank')
async def t_boss_loot(pg):
    # 센 보스일수록 좋은 등급이 나올 비율이 높다
    src = open(FILE, encoding='utf-8').read(); import re
    m = re.search(r'const BOSR=\{([^}]*)\}', src); k = [x.split(':')[0] for x in m.group(1).split(',')]
    g = json_arr(re.search(r'GRB=\[GRT\.b,(.*?\])\];', src).group(1).join('[]')); top = [sum(x[3:]) for x in g]; my = [x[5] for x in g]
    return k[-5:] == ['chief', 'splay', 'sky', 'prof', 'cmdr'] and len(g) >= 11 and top == sorted(top) and my == sorted(my) and top[-1] > top[0] and all(abs(sum(x) - 100) < .01 for x in g), [k, g]

@test('boss_atk')
async def t_boss_atk(pg):
    # 보스 공격력: 갓 만난 초보에게는 그대로, 튼튼하게 키운 주인공에게는 세진다(최대 2.4배)
    r = await ev(pg, """start();G.mode='e';const L=g.LOOKS.find(l=>l.bk==='mask'),dm=hp=>{P.max=hp;return g.mkEnemy(L.kind,10,0,L).dm};P.S.def=0;const a=dm(300),b=dm(600),c=dm(2000),d=dm(99999);return [a,b,c,d]""")
    return abs(r[0] - r[1]) < 1e-6 and r[2] > r[1] * 1.5 and abs(r[3] / r[0] - 2.4) < .01, r

@test('down_talk')
async def t_down_talk(pg):
    # 보스가 등장 대사 도중 쓰러져도 남은 등장 대사 대신 쓰러지는 말이 나온다
    r = await ev(pg, """start();G.quiet=0;const L=g.LOOKS.find(l=>l.bk==='umb'),e=g.mkEnemy(L.kind,P.x+1,P.z,L);e.awake=true;e.intro=0;e.bip=1;g.enemies.push(e);e.hp=1;g.hitEnemy(e,{dmg:99,sb:0},1);const n=document.querySelector('#dlg').textContent;return [e.st,e.bip,n]""")
    return r[0] == 'dead' and r[1] == 0 and '우산을 휘둘렀지' in r[2], r

@test('touch_labels')
async def t_touch_labels(pg):
    # 폰 버튼: 두 주인공 모두 '공격'이고 아이콘이 실제로 있다
    r = await ev(pg, """const o=[];for(const c of['d','j']){g.setChar(c);G.pick=c;g.newGame();run(5);const b=[...document.querySelectorAll('svg.bi use')].map(u=>u.getAttribute('href')||u.getAttribute('xlink:href'));o.push([document.querySelector('#tA .lb')?.textContent,b.length,b.every(h=>document.querySelector(h))])}return o""")
    return all(x[0] == '공격' and x[1] == 11 and x[2] for x in r), r

@test('title_pick')
async def t_title_pick(pg):
    # 시작 화면: 빈 곳이나 캐릭터를 눌러도 시작되지 않고, 시작 버튼으로만 시작된다
    r = await pg.evaluate("()=>{const g=__g,d=(e)=>{for(const t of['pointerdown','pointerup','click'])e.dispatchEvent(new PointerEvent(t,{bubbles:true}))},q=s=>document.querySelector(s),o=[];d(q('#ov'));o.push(g.G.state);d(q('#who'));o.push(g.G.state);d(q('#chs [data-ch=j]'));o.push(g.G.state,g.G.pick);d(q('#chs [data-ch=d]'));o.push(g.G.pick);d(q('#chs [data-ch=j]'));d(q('#ovb'));o.push(g.G.state,g.PCH);return o}")
    return r == ['title', 'title', 'title', 'j', 'd', 'play', 'j'], r

@test('title_fit')
async def t_title_fit(pg):
    # 시작 화면: 로그인, 설치, 처음부터 시작 버튼이 모두 나와도 스크롤 없이 한 화면에 들어온다
    out = []
    for w, h in [(640, 300), (740, 320), (844, 390), (915, 412), (800, 500), (1024, 600), (1280, 640), (1920, 1000)]:
        await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(80)
        out.append(await pg.evaluate("()=>{const q=i=>document.getElementById(i);for(const i of['klog','nwb','inst'])q(i).hidden=false;q('klt').textContent='카카오 로그인하면 랭킹 등록과 장비 유지가 돼요';const o=q('ov'),b=o.getBoundingClientRect(),R=i=>q(i).getBoundingClientRect(),w=R('who');return o.scrollHeight<=o.clientHeight+1&&b.bottom<=innerHeight+1&&['ovt','ovb','mds','rkb','duelb','nwb','klb','inst','who','cft'].every(i=>{const r=R(i);return r.width>0&&r.top>=b.top-1&&r.bottom<=b.bottom+1&&r.left>=b.left-1&&r.right<=b.right+1})&&['nwb','klb'].every(i=>{const r=R(i);return r.right<=w.left||r.bottom<=w.top})}"))
    return all(out), out

@test('title_brush')
async def t_title_brush(pg):
    # 시작 화면: 노선도 장식과 역 이름 안내가 없다. 붓글씨 그림은 파일로 있고, 그림을 못 받으면(시험 환경) 글자 제목과 네모 단추가 보인다
    z = await pg.evaluate("""()=>{const o=document.getElementById('ov'),t=document.getElementById('ovt'),F=()=>getComputedStyle(t);
      const a=[!document.querySelector('#ov .rl,#ov .rb,.badge'),!/건대입구|7호선|승강장/.test(o.innerText),t.textContent==='단소히어로'];
      o.classList.add('nb');a.push(parseFloat(F().fontSize)>30);o.classList.remove('nb');const r=t.getBoundingClientRect();a.push(F().backgroundImage.includes('title.webp'),r.width>200&&Math.abs(r.width/r.height-3.66)<.1);o.classList.add('nb');return a}""")
    m = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'models')
    z += [os.path.getsize(os.path.join(m, f)) > 1000 for f in ('title.webp', 'stroke.webp')]
    return all(z), z

@test('level_persist')
async def t_level(pg, reload):
    lv = await ev(pg, "start();g.addXp(700);run(10);return P.lv")
    pg2 = await reload()
    lv2 = await ev(pg2, "G.pick='d';g.newGame();return P.lv")
    return lv > 1 and lv2 == lv, [lv, lv2]

@test('gear_persist')
async def t_gear(pg, reload):
    a = await ev(pg, "start();g.gainGear({id:500,s:'hat',b:4,g:4,lv:3});P.mat.tok=7;g.recalc();run(120);return [P.eq.hat&&P.eq.hat.b,P.mat.tok]")
    pg2 = await reload()
    b = await ev(pg2, "G.pick='d';g.newGame();return [P.eq.hat&&P.eq.hat.b,P.mat.tok]")
    return a == [4, 7] and b == [4, 7], [a, b]

@test('guard')
async def t_guard(pg):
    # 보스가 막는 동안 데미지 0, 3번째 막힌 타격에 반격, 기강 가드 파괴로 가드 해제와 피해 확인
    r = await ev(pg, """start();unlockGuard();P.hp=P.max;const e=boss('lady');g.gdStart(e);const o=[e.st];
      for(let i=0;i<2;i++){e.gdT=99;face(e);tap('KeyJ');run(30);P.atk=0;run(10);o.push(e.st+':'+e.gh+':'+(2000-e.hp))}
      const e2=boss('umb');e.hp=0;e.st='dead';g.gdStart(e2);e2.gdT=99;face(e2);run(70);face(e2);P.ki=30;tap('KeyT');run(30);o.push(e2.st==='stun'&&e2.hp<2000&&P.ki===0);
      run(70);const e3=boss('flora');e2.hp=0;e2.st='dead';g.gdStart(e3);for(let i=0;i<3;i++){e3.gdT=99;face(e3);tap('KeyJ');run(30);P.atk=0;run(10)}o.push('3rd:'+e3.st);return o""")
    ok = r[0] == 'guard' and r[1] == 'guard:1:0' and r[2] == 'guard:2:0' and r[3] is True and r[4] != '3rd:guard'
    return ok, r

@test('guard_pose')
async def t_guard_pose(pg):
    # 막기는 보호막이 아니라 자세로 보인다(우산만 물건이 나온다). 맞으면 뒤로 밀리고, 막는 자세가 없는 거대 보스는 막지 않는다
    r = await ev(pg, """start();const o=[];for(const bk of['mask','thumb','flora','cult','chair','jb','umb','lady']){const e=boss(bk);e.st='walk';e.intro=0;e.awake=true;G.t=Math.max(G.t,9);const c=g.canGd(e);e.han={};const h=g.canGd(e);delete e.han;g.gdStart(e);e.anim='guard';e.gdF=0;const p=g.poseOf(e,G);e.gdF=1;const q=g.poseOf(e,G);o.push([bk,c,h,!!e.gdM,p.own===1&&!p.clip&&p.lArm[0]+p.lFore[0]<-1.5,q.spine[0]<p.spine[0]]);e.hp=0;e.st='dead'}return o""")
    return len(r) == 8 and all(x[1] and not x[2] and x[3] == (x[0] == 'umb') and x[4] and x[5] for x in r), r

@test('guard_fx')
async def t_guard_fx(pg):
    # 막힌 것은 글씨 없이 그림으로만 보인다: 섬광과 되튀는 불꽃, 주인공 무기가 튕김, 반격 직전에는 몸이 떤다
    r = await ev(pg, """start();G.cs=null;const e=boss('flora');e.hp=e.max=1e6;face(e);g.gdStart(e);e.gdT=99;const T=()=>[...document.querySelectorAll('.ft')].map(q=>q.textContent).join('|'),F=()=>document.querySelectorAll('.ft').length,f0=F(),pf=[Math.sin(P.ang),Math.cos(P.ang)],o={};
      const n=g.fxs.length,k=g.sparks.length;g.gdHit(e,{dmg:5},pf);o.fx=g.fxs.length>n;const L=g.sparks.slice(k);o.back=L.length>5&&L.every(q=>q.vx*pf[0]+q.vz*pf[1]<0);const h=g.heroPose();o.recoil=!!(h.add&&h.add.rArm&&h.add.rArm[0]>.3);
      g.gdHit(e,{dmg:5},pf);o.gh=e.gh;e.anim='guard';const a=g.poseOf(e,G).spine[0];e.gh=0;const b=g.poseOf(e,G).spine[0];o.shake=Math.abs(a-b)>.03;e.gh=2;g.gdHit(e,{dmg:5},pf);o.counter=e.st;o.text=F()-f0;o.words=/막|반격/.test(T());run(40);o.calm=!(g.heroPose().add&&P.rcE>G.t);return o""")
    return r == dict(fx=True, back=True, recoil=True, gh=2, shake=True, counter='wind', text=0, words=False, calm=True), r

@test('guard_break_interrupt')
async def t_guard_break_interrupt(pg):
    r = await ev(pg, """start();unlockGuard();const e=g.mkBoss(1,21,0);e.hp=e.max=500;e.awake=true;e.st='wind';e.stT=3;e.atkKind='smash';face(e);e.ang=-Math.PI/2;P.ki=30;tap('KeyC');const removed=e.st==='wind'&&P.ki===30;tap('KeyT');return [removed,e.st,e.hp,P.ki]""")
    return r[0] and r[1]=='stun' and r[2]<500 and r[3]==0, r

@test('skill_tree_unlock')
async def t_skill_tree_unlock(pg, reload):
    r = await ev(pg, """start();P.lv=10;P.spt=3;G.tab='sk';g.drawStats();
      const box=document.getElementById('stw'),result=[box.querySelectorAll('[data-sk^=uk]').length];
      for(const key of ['k1','k2','s3']){box.querySelector('[data-ss='+key+']').click();box.querySelector('[data-sk='+key+']').click();result.push(box.querySelector('[data-ss='+key+']').textContent.includes('1/'+g.SKN[key].m))}
      return [...result,P.spt]""")
    await ev(pg, """const key='danso3d-prog',save=JSON.parse(localStorage.getItem(key));save.d.sk={uk1:1,uk2:1,k2:5,uk3:1,k3:2,o2:1};save.d.spt=0;localStorage.setItem(key,JSON.stringify(save));return true""")
    pg2 = await reload()
    migrated = await ev(pg2, "G.pick='d';g.newGame();return [P.sk.k1,P.sk.k2,P.sk.s3,P.spt,Object.keys(P.sk).some(k=>k.startsWith('uk'))]")
    return r == [0, True, True, True, 0] and migrated == [1, 5, 1, 4, False], [r, migrated]

@test('difficulty')
async def t_diff(pg):
    # 고수 1번째 역 빌런이 초보 마지막(10번째) 역 빌런보다 확실히 강해야 함. 레벨 1로 고수를 고르면 졸병만 덜 단단하고 덜 아프되 초보보다는 강하다
    r = await ev(pg, """start();const o={},go=(k,m,w)=>{G.mode=m;G.wave=w;G.bn=0;const n0=g.enemies.length;g.spawnWave();
      const e=g.enemies.slice(n0).find(e=>!e.boss&&!e.mid&&e.st!=='dead'&&e.kind==='brawler')||g.mkEnemy('brawler',20,0);o[k]=[e.max,+e.dm.toFixed(2)];g.enemies.forEach(e=>{e.hp=0;e.st='dead'})};
      go('e1','e',1);go('h1low','h',1);P.lv=25;P.st={str:48,vit:36,def:24,agi:0,ki:0};for(const q in P.eq)if(P.eq[q]){P.eq[q].g=3;P.eq[q].b=3;P.eq[q].lv=4}g.recalc();go('e10','e',10);go('h1','h',1);G.mode='e';return o""")
    ok = r['h1'][0] > r['e10'][0] * 1.3 and r['h1'][1] > r['e10'][1] * 2 and r['e1'][0] * 3 < r['h1low'][0] < r['h1'][0] * .5 and r['e1'][1] * 3 < r['h1low'][1] < r['h1'][1] * .5
    return ok, r

@test('hard_act1')
async def t_hard_act1(pg):
    # 고수 1막 보스는 주인공이 셀수록 오래 버틴다. 약한 주인공, 초보, 서울 거리(무협고수)는 그대로다. 공항도둑은 실제 대합실에서 나온 것으로 잰다
    r = await ev(pg, """start();const o={},mk=(m,bk,str)=>{G.mode=m;P.st.str=str;P.lv=str?50:1;g.recalc();const L=bk==='rival'?g.STL('rival'):g.LOOKS[idx(l=>l.bk===bk)],e=g.mkEnemy('brawler',24,0,L),v=[e.max,+e.dm.toFixed(2)];e.st='dead';e.hp=0;return v};
      G.wave=5;G.bn=4;for(const bk of['rival','umb','lady','mask'])o[bk]=[mk('e',bk,0),mk('e',bk,98),mk('h',bk,0),mk('h',bk,98)];
      const z=G.zone;G.zone='seoul';o.jb=[mk('h','jb',0)[0],mk('h','jb',98)[0]];G.zone=z;G.mode='h';P.st.str=98;P.lv=50;g.recalc();g.enemies.length=0;g.enterConcourse(false);G.cs=null;P.inv=9;
      for(let i=0;i<3600&&!G.hallBoss;i++){P.inv=9;P.dead=false;P.hp=P.max;G.state='play';g.DQ.length=0;G.pause=false;for(const e of g.enemies)if(!e.boss){e.hp=0;e.st='dead'}if(!G.cs&&P.x<22)P.x+=.06;g.tick(1/60)}const m=G.hallBoss;o.hall=m?[G.zone,m.max]:null;G.mode='e';return o""")
    b = {k: r[k] for k in ('rival', 'umb', 'lady', 'mask')}
    ok = all(v[0][0] == v[1][0] and v[3][0] > v[2][0] * (1.02 if k == 'mask' else 2) and v[3][1] >= v[2][1] for k, v in b.items())
    h = [b[k][3][0] for k in ('rival', 'umb', 'lady', 'mask')]
    return ok and h == sorted(h) and r['jb'][0] == r['jb'][1] > h[-1] and r['hall'] and r['hall'][0] == 'hall' and r['hall'][1] > b['mask'][2][0] * 1.02, r

@test('rank_auto')
async def t_rank_auto(pg):
    # 랭킹 자동 갱신: 처음 로그인한 계정은 카카오 이름으로 한 번만 올리고, 레벨이 오르면 고친다. 낮추지 않고, 닉네임은 그대로, 점수는 높을 때만 바꾼다
    r = await ev(pg, """start();const db=(rows,fail)=>{const L=[];return{L,rows,fail,from(){const t=this,f=[];let up=null,ins=null;const q={select:()=>q,order:()=>q,limit:()=>q,eq:(k,v)=>{f.push(r=>r[k]===v);return q},lt:(k,v)=>{f.push(r=>r[k]<v);return q},
        lte:(k,v)=>{f.push(r=>r[k]<=v);return q},insert:v=>{ins={id:77,...v};return q},update:v=>{up=v;return q},single:()=>q.maybeSingle(),maybeSingle:async()=>{L.push(ins?'insert':up?'update':'select');if(t.fail)return{data:null,error:{message:'x'}};if(ins){t.rows.push(ins);return{data:{id:ins.id},error:null}}const w=t.rows.find(r=>f.every(c=>c(r)));if(up&&w)Object.assign(w,up);return{data:w?{...w}:null,error:null}}};return q}}};
      const lv=n=>{P.lv=n;for(const k of['d','j'])if(g.PR&&g.PR[k])g.PR[k].lv=1},o={};
      const RA=db([{id:1,uid:'a',name:'가',lv:9,score:5000,station:'대합실',wave:4}]),u={id:'a'};
      lv(20);G.score=100;o.up=[await g.rankSync(RA,u),{...RA.rows[0]}];o.same=[await g.rankSync(RA,u),RA.L.join()];
      lv(21);G.score=9000;o.score=[await g.rankSync(RA,u),RA.rows[0].lv,RA.rows[0].score,RA.rows[0].name];
      lv(5);o.low=[await g.rankSync(RA,u),RA.rows[0].lv];
      const B=db([]),b={id:'b',user_metadata:{name:'아주아주긴카카오이름입니다'}};lv(30);G.score=10;o.none=[await g.rankSync(B,b),await g.rankSync(B,b),B.L.join(),B.rows.length,B.rows[0].name,B.rows[0].lv,B.rows[0].uid];G.score=20;const h=await g.rankSync(B,b),D=Date.now;Date.now=()=>D()+61000;o.late=[h,await g.rankSync(B,b),B.rows[0].score];Date.now=D;
      const C=db([{id:3,uid:'c',name:'다',lv:9,score:1}],true),c={id:'c'};o.err=[await g.rankSync(C,c)];C.fail=false;o.err.push(await g.rankSync(C,c),C.rows[0].lv);
      G.duelMode=1;lv(40);o.duel=[await g.rankSync(C,c),C.rows[0].lv];G.duelMode=0;return o""")
    u = r['up'][1]
    ok = r['up'][0] and u['lv'] == 20 and u['score'] == 5000 and u['station'] == '대합실' and u['name'] == '가' and 'created_at' in u
    return ok and r['same'] == [False, 'select,update'] and r['score'] == [True, 21, 9000, '가'] and r['low'] == [False, 21] and r['none'] == [True, False, 'select,insert', 1, '아주아주긴카카오이름', 30, 'b'] and r['late'] == [False, True, 20] and r['err'] == [False, True, 30] and r['duel'] == [False, 30], r

@test('throw_power')
async def t_throw_power(pg):
    # 던진 물건: 힘이 오르면 피해도 같은 비율로 오르고, 언제나 평타 한 대의 세 배가 넘는다
    r = await ev(pg, """start();Math.random=()=>.99;const thr=(str)=>{P.st.str=str;g.recalc();const o={};for(const ty of['bin','bench']){g.enemies.length=0;const e=boss('umb');face(e);e.hp=e.max=1e7;e.ang=Math.atan2(P.x-e.x,P.z-e.z);
        const p=g.props.find(q=>q.type===ty);p.cm=p.cm||null;P.carry=p;let h=e.hp;e.st='walk';g.throwIt();for(let i=0;i<120&&e.hp===h;i++)g.updProjs(1/60);o[ty]=h-e.hp;for(let i=0;i<120&&g.projs.length;i++)g.updProjs(1/60);h=e.hp;e.st='walk';g.hitEnemy(e,{dmg:12},1);o.hit=h-e.hp}return o};
      return [thr(0),thr(50),thr(100)]""")
    ok = all(a[k] > 3 * a['hit'] for a in r for k in ('bin', 'bench'))
    return ok and r[2]['bin'] > r[1]['bin'] * 1.5 > r[0]['bin'] * 1.5, r

@test('break_more')
async def t_break_more(pg):
    # 다리의 차, 병실 침대, 상자, 수레, 배양 탱크, 볼라드도 때리면 부서지고 길이 트인다. 다시 시작하면 돌아온다
    r = await ev(pg, """start();const o={};for(const z of['seoul','bridge','lab','ruin','park','tower','hive']){g.setZone(z);g.enemies.length=0;const L=g.props.filter(p=>g.WPB[p.type]&&p.zone===z),C=z==='seoul'?null:g.bioG[z].userData.cols,n0=C&&C.length;let hit=0;
        for(const p of L){for(let i=0;i<9&&!p.dead;i++)g.propsHit(p.x,p.z,.2,1);if(p.dead)hit++}
        const n1=C&&C.length,cs=L.reduce((a,p)=>a+p.cs.length,0);g.resetProps(true);o[z]=[L.length,hit,C?n0-n1===cs:true,C?C.length===n0:true,L.every(p=>!p.dead&&p.hp===p.max),[...new Set(L.map(p=>p.type))].join()]}
      return o""")
    ok = all(v[0] > 0 and v[0] == v[1] and v[2] and v[3] and v[4] for v in r.values())
    return ok and r['bridge'][5] == 'car' and 'bed' in r['lab'][5] and 'cart' in r['park'][5], r

@test('level_100')
async def t_level_100(pg):
    # 레벨은 100까지 오르고, 스킬은 Lv.50부터 새 단계가 열린다. 저장했다 불러와도 그대로다
    r = await ev(pg, """start();const o={};P.lv=49;P.xp=0;P.sk={a1:5,s4:3};P.spt=9;g.recalc();o.c49=g.skCan('a1');g.addXp(g.xpNeed(49));o.lv50=P.lv;o.c50=[g.skCan('a1'),g.skCan('s4')];
      g.skUp('a1');o.a1=P.sk.a1;o.n7=g.skCan('a1');o.txt=(G=>{G.tab='sk';G.skS='a1';g.drawStats();return document.querySelector('.skb').textContent})(g.G);P.lv=55;o.c55=g.skCan('a1');
      for(let i=0;i<90;i++)g.addXp(g.xpNeed(P.lv));o.max=P.lv;o.need=[50,51,75,99,100].map(g.xpNeed);
      P.spt=999;for(const k in g.SKN)for(let i=0;i<9;i++)if(!g.SKN[k].o||g.SKN[k].m)g.skUp(k);o.over=Object.keys(P.sk).filter(k=>P.sk[k]>g.SKN[k].m).length;o.top=Object.keys(g.SKN).filter(k=>g.SKN[k].o&&P.sk[k]===g.SKN[k].m).length;
      const sv=JSON.parse(localStorage.getItem('danso3d-prog'));o.sv=sv.d.lv;o.tot=Object.keys(g.SKN).reduce((a,k)=>a+g.SKN[k].m,0);return o""")
    return (r['c49'] is False and r['lv50'] == 50 and r['c50'] == [True, True] and r['a1'] == 6 and r['n7'] is False and 'Lv.55' in r['txt'] and r['c55']
            and r['max'] == 100 and r['over'] == 0 and r['top'] == 15 and r['sv'] == 100), r

@test('easy_foe_hp')
async def t_easy_foe_hp(pg):
    # 초보는 졸병, 보스, 괴물, 로봇 체력이 모두 0.9배. 고수는 그대로 (EHK .7225 기준)
    r = await ev(pg, """const o={};for(const m of['e','h']){start();G.mode=m;G.wave=3;const v=o[m]=[];const jb=g.mkEnemy('brawler',10,0,g.LOOKS.find(l=>l.bk==='jb'));v.push(jb.max);G.bio=2;v.push(g.monSpawn('han',10,0,{still:1}).max);G.bio=6;v.push(g.monSpawn('chief',10,0,{still:1}).max);G.bio=0}
      start();G.mode='e';g.robotStart();o.rb=g.RB.e?g.RB.e.max:Math.max(...g.enemies.map(e=>e.max));o.w=G.wave;return o""")
    rb = round(5355 * 1.344 * .7225 * .9 * (1 + .06 * ((r['w'] or 1) - 1)) * .7)
    return r['e'][1:] == [8128, 20808] and r['h'][1:] == [44795, 83088] and abs(r['rb'] - rb) <= 1, [r, rb]

@test('mastery')
async def t_mastery(pg):
    # 경지: 레벨 100 뒤에 오르고, 하나마다 공격력이나 체력을 0.5% 고른다. 저장·불러오기·합치기·랭킹에 이어지고, 50레벨 뒤로는 레벨업이 느리다
    r = await ev(pg, """start();const o={},N=g.xpNeed;let t=0;for(let i=50;i<100;i++)t+=N(i);o.sum=t;o.up=N(51)>N(50)&&N(100)>N(99);P.lv=99;P.xp=0;P.st.vit=100;P.pg=P.pga=P.pgh=0;g.recalc();g.addXp(N(99));o.a=[P.lv,P.pg];
      g.addXp(N(100)*3+50);o.b=[P.lv,P.pg,g.pgFree(),Math.round(P.xp)];const at=1+P.S.atk,mx=P.max;g.G.tab='st';g.openStats();const q=k=>document.querySelector('.pgr [data-pg='+k+']');q('a').click();q('a').click();q('h').click();
      o.c=[P.pga,P.pgh,g.pgFree(),+((1+P.S.atk)/at).toFixed(3),P.max>mx,q('a').disabled,document.querySelector('.skd h4').textContent];g.addPg('a');o.c.push(P.pga);
      const sv=JSON.parse(localStorage.getItem('danso3d-prog'));o.sv=[sv.d.pg,sv.d.pga,sv.d.pgh];o.rk=[g.rankLevel(),g.lvTxt(103),g.lvTxt(100)];
      P.pg=0;P.pga=0;g.progLoad('d');o.ld=[P.pg,P.pga,P.pgh];g.progMerge({...sv,d:{...sv.d,pg:9,xp:0}});g.progLoad('d');o.mg=P.pg;g.progMerge({...sv,d:{...sv.d,pg:2,xp:9e4}});g.progLoad('d');o.mg2=P.pg;
      g.progMerge({...sv,j:{...sv.d,lv:40,pg:7}});g.progLoad('j');o.low=P.pg;return o""")
    return (4.2e6 < r['sum'] < 4.7e6 and r['up'] and r['a'] == [100, 0] and r['b'] == [100, 3, 3, 50] and r['c'] == [2, 1, 0, 1.01, True, True, '레벨 100 · 경지 3', 2]
            and r['sv'] == [3, 2, 1] and r['rk'] == [103, 'Lv. 100 경지 3', 'Lv. 100'] and r['ld'] == [3, 2, 1] and r['mg'] == 9 and r['mg2'] == 9 and r['low'] == 0), r

@test('flute_power')
async def t_flute_power(pg):
    # 단소 불기만 12% 약하다. 휠윈드와 다른 기술은 그대로
    r = await ev(pg, """start();g.setCam&&0;Math.random=()=>.99;P.lv=60;const e=boss('umb');e.boss=false;const H=A=>{e.st='stun';e.stT=9;e.hp=1e5;g.hitEnemy(e,{dmg:1000,aoe:1,nb:1,...A},1);return 1e5-e.hp};P.castN=1;P.st.str=0;P.rgT=0;g.recalc();return +(H({areaSkill:true})/H({})).toFixed(2)""")
    return r == .88, r

@test('pals_boss')
async def t_pals_boss(pg):
    # 둥지에서 구한 사람들은 외계 박사와 사령관에게 스스로 다가가 때린다. 마지막 한 대는 주인공에게 남긴다
    r = await ev(pg, BIO + """const o={};for(const [ch,k,x0,x1,px] of[[9,'prof',55.6,71.6,60],[10,'cmdr',20.5,41,30]]){G.sv.bio=ch;g.bioSet(ch);skip();g.enemies.splice(0);if(ch===9)g.palSet(3);G.phase='bioBoss';G.bs=3;G.bq=[];G.bmin=x0;G.bmax=x1;P.max=P.hp=1e6;P.x=px;P.z=0;P.lv=45;P.st.str=60;g.recalc();const e=g.monSpawn(k,px+4,0,{still:1});e.bip=0;G.hallBoss=e;e.awake=true;
        const S=()=>{G.pause=false;G.note=0;P.inv=9;P.hp=P.max;run(1)};S();const h0=e.hp,who=new Set();for(let i=0;i<60*20;i++){S();for(const q of G.pals)for(const a of q.A)if(a.hw>0)who.add(q.k)}const per=(h0-e.hp)/20/g.heroHit();
        e.hp=e.max*.021;if(k==='cmdr')e.han.ph=2;for(let i=0;i<60*12;i++)S();o[k]=[[...who].sort().join(),+per.toFixed(2),e.st!=='dead'&&e.hp>0]}return o""")
    return all(v[0] == 'aunt,phone,spread' and .2 < v[1] < 1.6 and v[2] for v in r.values()), r

@test('train_flee')
async def t_train_flee(pg):
    # 첫차: 정체가 드러나면 앉아 있는 승객이 한 명도 없고, 뒤 칸으로 달아나며, 그 틈의 사람이 외계인으로 변한다. 넘겨도 같다. 떠오른 첫차에서도 모두 달아난다
    r = await ev(pg, BIO + """const o=[],sit=()=>g.bioA.filter(a=>a.sit===1).length;
      G.sv.bio=7;G.sv.fin=2;g.bioSet(7);G.quiet=0;for(let i=0;i<900&&G.cs&&G.cs.t<4.6;i++)run(1);o.push(sit(),g.bioA.filter(a=>a.scare).length>6);
      for(let i=0;i<1500&&G.cs;i++)run(1);o.push(sit());P.inv=99;P.max=P.hp=1e6;const n0=G.seat.length;run(60);o.push(g.enemies.some(e=>e.look.mon==='alien'));run(900);o.push(G.seat.filter(a=>g.bioA.includes(a)).length,n0>5);
      g.bioSet(7);run(20);skip();o.push(sit());run(900);o.push(sit());
      g.enemies.splice(0);G.phase='bioWalk';g.bioWave(1);o.push(G.seat.filter(a=>g.bioA.includes(a)).length);
      G.sv.bio=8;g.bioSet(8);run(300);const n8=g.bioA.length;for(let i=0;i<1500&&G.cs;i++)run(1);P.inv=99;run(500);o.push(n8,g.bioA.length);return o""")
    return r == [0, True, 0, True, 0, True, 0, 0, 4, 5, 0], r

@test('drop_caps')
async def t_drop(pg):
    r = await ev(pg, """start();const random=Math.random;Math.random=()=>.999;
      const grade=(src,boss)=>g.rollG(src,0,boss).g;
      G.wave=3;const early=[grade('n'),grade('m'),grade('b','umb')];
      G.wave=4;const bubble=[grade('m'),grade('b','lady')];
      G.inf=true;const endless=[grade('m'),grade('b','flora')];
      Math.random=random;G.inf=false;G.wave=1;return [early,bubble,endless,g.rareDropHtml().includes('table')]""")
    return r == [[2, 2, 2], [3, 3], [3, 3], True], r

@test('myth_gear')
async def t_myth_gear(pg):
    # 신화: 삐에로부터 4막 보스로 갈수록 잘 나오고, 앞 보스와 일반 빌런에게서는 안 나온다. 전설의 1.25배
    r = await ev(pg, """start();G.wave=10;G.hallCleared=true;const R=Math.random;let q=0;const seq=[];
      const best=(src,b)=>{Math.random=()=>.9999;const x=g.rollG(src,0,b);Math.random=R;return x.g};
      const o=[best('n'),best('b','mask'),best('b','amb'),best('b','clown'),best('b','cmdr')];
      const share=[5,6,7,8,9,10,11].map(k=>g.gEff('b',5,k)[5]);
      const sum=[0,1,2,3,4,5,6,7,8,9,10,11].map(k=>g.gEff('b',5,k).reduce((a,b)=>a+b,0));
      Math.random=()=>.9999;const it=g.rollG('b',0,'cmdr');Math.random=R;
      const L=g.gVal({s:'hat',b:4,g:4,lv:0},'hp'),M=g.gVal({s:'hat',b:5,g:5,lv:0},'hp');
      const n0=P.mat.tok;P.gear.push({id:7001,s:'hat',b:5,g:5,lv:0});g.scrapGear(7001);
      return [o,share,sum.every(v=>Math.abs(v-100)<.01),it.g,M/L,P.mat.tok-n0,g.rareDropHtml().includes('외계 사령관')]""")
    up = all(b > a for a, b in zip(r[1], r[1][1:]))
    return r[0] == [2, 4, 4, 5, 5] and r[1][0] == 0 and up and r[2] and r[3] == 5 and abs(r[4] - 1.25) < .001 and r[5] == 20 and r[6], r

@test('myth_hard')
async def t_myth_hard(pg):
    # 고수: 1막 첫 보스와 중간 보스부터 신화가 나오고 뒤로 갈수록 잘 나온다. 초보와 일반 빌런은 그대로
    r = await ev(pg, """start();const R=Math.random,best=(src,b)=>{Math.random=()=>.9999;const x=g.rollG(src,0,b);Math.random=R;return x.g};G.wave=2;
      const o=[];for(const m of['e','h']){G.mode=m;o.push([best('n'),best('m'),best('b','rival')])}
      const w=[0,1,2,3,4,5,6,7,8,9,10,11].map(k=>g.gEff('b',5,k)),e=g.gEff('b',1,0),m=g.gEff('m',1),t=g.rareDropHtml().includes('1막 지하철 보스');G.mode='e';
      return [o,w.map(x=>x[5]),w.concat([e,m]).every(x=>Math.abs(x.reduce((a,b)=>a+b,0)-100)<.01&&x.every(v=>v>=0)),e[5],m[5],t,g.rareDropHtml().includes('1막 지하철 보스')]""")
    return r[0] == [[2, 2, 2], [2, 5, 5]] and r[1] == sorted(r[1]) and r[1][-1] == 32 and r[2] and r[3] == 8 and r[4] == 2 and r[5] and not r[6], r

@test('myth_set')
async def t_myth_set(pg, reload):
    # 신화 세 개면 필살기 우주 이펙트, 두 개면 없음. 저장했다가 다시 켜도 남는다
    r = await ev(pg, BIO + """start();const o=[];for(const n of[2,3]){P.eq={danso:{id:1,s:'danso',b:6,g:5,lv:0}};['hat','vest'].slice(0,n-1).forEach((k,i)=>P.eq[k]={id:2+i,s:k,b:5,g:5,lv:0});g.recalc();
      g.enemies.length=0;const e=boss('umb');face(e);g.muStart(e);o.push([P.S.my,!!G.mu.cos]);run(200);o.push(!G.mu)}
      g.gearFlush&&g.gearFlush();run(120);return o""")
    pg2 = await reload()
    b = await ev(pg2, "G.pick='d';g.newGame();return [P.eq.danso.b,P.eq.hat&&P.eq.hat.g,P.S.my]")
    return r == [[2, False], True, [3, True], True] and b == [6, 5, 3], [r, b]

@test('drop_pity')
async def t_drop_pity(pg):
    # 보스에게서 못 얻으면 다음 보스는 반드시 준다. 비었거나 약한 부위가 더 잘 나온다
    r = await ev(pg, """start();G.wave=10;G.hallCleared=true;const R=Math.random,n=()=>g.items.filter(i=>i.gear||i.kind==='gear'||i.g).length,o=[];
      Math.random=()=>.9999;for(let i=0;i<4;i++){const a=n();g.dropBossGear(3,0,'umb');o.push(n()-a)}Math.random=R;
      ['hat','vest','glove','shoe','wrist'].forEach((k,i)=>{});const ks=Object.keys(g.GB);P.eq={};ks.slice(1).forEach((k,i)=>P.eq[k]={id:50+i,s:k,b:4,g:5,lv:0});
      let c=0;for(let i=0;i<3000;i++)if(g.rollG('b',0,'cmdr').s===ks[0])c++;return [o,c/3000]""")
    return r[0] == [0, 1, 0, 1] and .5 < r[1] < .67, r

@test('recovery_scarce')
async def t_recovery(pg):
    # 체력 음료는 무리마다가 아니라 보스 바로 앞에서만 한 개. 기강은 한 대에 1.5, 10연타 보상 1.2
    r = await ev(pg, BIO + """const o=[];for(const c of[2,3]){g.bioSet(c);skip();let n=0;const ip=g.items.push;g.items.push=function(...a){for(const q of a)if(q.type==='drink'&&Math.abs(q.x-P.x-1.2)<.05)n++;return ip.apply(this,a)};for(let i=0;i<60*400&&G.phase!=='bioBoss';i++){step();if(G.phase==='bioWalk')P.x+=.12;if(i%50===49)live().forEach(kill)}o.push(n);delete g.items.push}
      start();G.cs=null;const e=boss('umb');e.boss=false;e.hp=e.max=1e6;face(e);e.ang=-Math.PI/2;e.st='stun';e.stT=9;P.ki=0;G.combo=0;P.atk=0;tap('KeyJ');run(20);o.push(+P.ki.toFixed(2),G.combo);return o""")
    return r[0] == 1 and r[1] == 1 and r[3] >= 1 and abs(r[2] - 1.5 * r[3]) < .01, r

@test('ki_capacity')
async def t_ki_capacity(pg):
    r = await ev(pg, """start();G.ptr=null;G.phase='fight';const cap=()=>{
      g.tick(1/60);g.tick(1/60);g.tick(1/60);g.tick(1/60);g.tick(1/60);
      return +document.getElementById('kis').textContent.split('/')[1]};
      const d0=cap();P.st.ki=2;const d2=cap();g.setChar('j');P.st.ki=0;const j0=cap();
      P.st.ki=2;return [d0,d2,j0,cap()]""")
    return r == [100, 110, 100, 110], r

@test('bus_door')
async def t_bus_door(pg):
    # 심야버스는 가로수, 가로등, 자전거가 문 앞을 막지 않는 자리에 선다
    r = await ev(pg, """start();P.lv=40;G.wave=5;G.bn=5;g.enemies.length=0;G.hallCleared=true;g.enterSeoul();const o=[];for(const x of [4,8,12,16,20,27,31,34,40,46,52]){g.enemies.length=0;P.x=x;P.z=4;g.pcEnd();run(3);const d=G.busG.userData.tx+4;
      o.push(Math.min(...g.seoul.userData.cols.filter(c=>c.z<-4&&c.z>-8).map(c=>Math.abs(c.x-d)-c.r)));g.scene.remove(G.busG);for(const c of G.busG.userData.c||[]){const L=g.seoul.userData.cols,i=L.indexOf(c);if(i>=0)L.splice(i,1)}G.busG=null}return Math.min(...o)""")
    return r > 1.2, r

@test('m1_note_once')
async def t_m1note(pg):
    # 무음난무 배우기 안내는 영웅마다 한 번만 뜬다(쓰러져 다시 시작할 때마다 뜨지 않게)
    r = await ev(pg, """start();try{localStorage.removeItem('danso3d-m1n')}catch(e){}const o=[],el=document.getElementById('note');
      for(let i=0;i<2;i++){g.newGame();P.lv=20;P.sk={};G.cs=null;G.bint=0;G.note=0;G.pause=false;g.enemies.length=0;el.hidden=true;let n=0;for(let k=0;k<44;k++){G.cs=null;G.pause=false;g.enemies.length=0;await new Promise(r=>setTimeout(r,100));if(!el.hidden&&el.textContent.includes('활성화')){n++;break}}o.push(n);el.hidden=true}
      return o""")
    return r == [1, 0], r

@test('duel_round')
async def t_duel(pg):
    # 1:1 대결: 세 판을 먼저 이기면 끝나고, 나오면 시작 화면에 하던 이야기가 이어하기로 남아 있다(붉은 테두리도 꺼진다)
    r = await ev(pg, """start();G.mode='e';P.lv=22;G.sv={w:5,c:3,cp:1,bio:4,route:2,bn:3,mx:5,rd:1,hall:1};G.hallCleared=true;g.bioSet(4);const D=g.DU,T0=window.setTimeout,q=[];
      window.setTimeout=(f,t)=>{q.push(f);return 0};let o=[];try{D.role='host';g.duelStart('손님',null);for(const j of [0,1])g.duelMsg({t:'sk',j,s:1.5});P.ki=999;P.kiCd=0;P.sk={a2:1,s3:1,sy1:1};P.onG=true;P.hurtT=0;const k0=P.ki;g.pressed.wave=1;g.tick(1/60);o.push(P.ki===k0);o.push(G.duelMode,G.zone,g.enemies.length);for(const l of [false,true,false,false]){g.duelRound(l);while(q.length)q.shift()()}
      o.push(D.sc.join(':'),D.on,document.getElementById('dum').textContent.includes('승리'));P.hp=5;g.hud&&g.hud();g.duelExit()}finally{window.setTimeout=T0}
      o.push(G.state,document.getElementById('ovs').textContent.includes('이어하기'),document.getElementById('hudL').classList.contains('low'),G.duelMode);G.resume=1;g.newGame();G.resume=0;await new Promise(r=>setTimeout(r,900));o.push(G.bio);return o""")
    return r == [True, True, 'plat', 0, '3:1', False, True, 'title', True, False, False, 4], r

@test('smoke_clear')
async def t_smoke(pg):
    # 싸우는 동안 연기는 주인공 앞과 곁에서 옅어지고, 멀리 있거나 이야기 장면이면 그대로다
    r = await ev(pg, """start();g.enemies.length=0;run(5);G.cs=null;G.cineOn=false;G.state="play";const c=g.camPos,p=k=>({x:c.x+(P.x-c.x)*k,z:c.z+(P.z-c.z)*k}),o=[g.smkA(p(1),1.5),g.smkA(p(.6),1.5),g.smkA({x:P.x+30,z:P.z},1.5)];G.cs={t:0,i:0,dur:9,ev:[],end(){}};o.push(g.smkA(p(1),1.5));G.cs=null;return o.concat([c.x,c.z,P.x,P.z,G.state,G.cineOn])""")
    return r[0] < .3 and r[1] < .3 and r[2] == 1 and r[3] == 1, r

@test('slide_props')
async def t_slide(pg):
    # 물건에 정면으로 부딪혀도 옆으로 미끄러져 돌아간다. 원 여러 개가 붙은 홈에서도 끼지 않는다
    r = await ev(pg, """start();P.lv=45;g.recalc();g.enemies.length=0;G.phase='x';const C=g.cols,sv=C.splice(0),o=[];
      for(const L of [[[20,0,.5]],[[20,0,.32],[19.3,0,.14],[20.7,0,.14]],[[20,2.6,.6],[20,3.8,.6]],[[20,-2.6,.6],[20,-3.8,.6]]])for(const s of [1,-1]){C.push(...L.map(([x,z,r])=>({x,z,r})));P.x=20-s*3;P.z=L[0][1];P.vx=P.vz=0;P.slT=-9;let t=0;
        while(t++<300&&(P.x-20)*s<1.8){P.hp=P.max;const a=Math.atan2(20+s*3-P.x,L[0][1]-P.z)-g.camYaw;g.joy.x=-Math.sin(a);g.joy.y=Math.cos(a);g.tick(1/60)}o.push(t<300||[+P.x.toFixed(2),+P.z.toFixed(2),P.slS,G.pause,G.cs?1:0,P.anim,g.enemies.length,+g.camYaw.toFixed(2)].join(" "));C.splice(0)}
      g.joy.x=g.joy.y=0;C.push(...sv);return o""")
    return r == [True] * 8, r

@test('cs_door')
async def t_cs_door(pg):
    # 첫차 타는 장면: 뒤따라온 승객은 다 타고, 남은 넷은 문 앞을 비켜 선다. 다음 장면에서 영웅은 자리에 앉는다
    r = await ev(pg, """start();G.bio=10;g.setZone('hive');g.endBoard();const o=[];let t=0;while(G.cs&&G.cs.t<11.5&&t++<900)g.tick(1/60);
      const q=g.bioA.filter(a=>a.give);o.push(g.bioA.length,q.length,Math.min(...q.map(a=>Math.abs(a.z)))>.8);
      g.endSeat();t=0;while(G.cs&&G.cs.t<5&&t++<400)g.tick(1/60);o.push(P.sit);return o""")
    return r == [4, 4, True, 1], r

@test('train_retry')
async def t_train_retry(pg):
    # 역을 깨고 열차에서 쓰러지면 깬 역을 다시 싸우지 않고 열차가 들어오는 데서 잇는다. 다음 역에 가면 그 역 빌런은 그대로 나온다
    r = await ev(pg, """const L=()=>g.enemies.filter(e=>e.st!=='dead'&&!e.sheriff).length,o=[];for(const k in g.PR)if(/^loc/.test(k))g.PR[k]=null;
      G.pick='d';G.mode='e';g.PR.locD={route:2,w:2,bn:1,mx:2,rd:0,fd:0,c:0,t:Date.now(),sc:100};G.resume=1;g.newGame();o.push(G.wave,L()>0);
      for(const e of g.enemies){e.hp=0;e.st='dead'}run(30);o.push(G.phase,g.PR.locD.k);G.ptr=null;G.arrFn=null;g.goZone('train');for(let i=0;i<40&&G.trans;i++){await new Promise(r=>setTimeout(r,100));run(1)}o.push(G.zone);
      G.state='over';g.newGame();o.push(G.zone,G.wave,L());const sc=G.score;run(400);o.push(G.score-sc);o.push(G.phase==='open'||G.phase==='arrive');G.askW=0;G.trc=0;G.pause=false;
      g.PR.locD={...g.PR.locD,w:3,k:0,c:0};g.newGame();o.push(G.wave,L()>0,G.sv.k);G.resume=0;return o""")
    return r == [2, True, 'arrive', 1, 'train', 'plat', 2, 0, 0, True, 3, True, 0], r

@test('save_resume')
async def t_save(pg, reload):
    await ev(pg, "localStorage.setItem('danso3d-prog',JSON.stringify({d:null,j:null,seen:[],al:[0,0],locD:{route:2,w:3,bn:2,mx:3,rd:0,fd:0,c:1,t:Date.now(),sc:100},locDJ:{w:2,bn:1,mx:2,t:Date.now()}}));localStorage.setItem('danso3d-mode','e');localStorage.setItem('danso3d-char','d');return 1")
    pg2 = await reload()
    t = await pg2.evaluate("document.getElementById('ovs').textContent")
    await pg2.evaluate("document.getElementById('ovb').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))")
    await pg2.wait_for_timeout(300)
    r = await pg2.evaluate("[__g.G.wave,__g.G.station,__g.enemies.some(e=>e.boss&&e.st!=='dead')]")
    s = await ev(pg2, "document.getElementById('svb').click();return document.getElementById('svb').textContent")
    ok = '저장된 곳' in t and r[0] == 3 and not r[2] and '저장됨' in s
    return ok, [t, r, s]

@test('ally_persist')
async def t_ally(pg, reload):
    a = await ev(pg, """start();G.wave=3;G.bn=2;g.setZone('plat');g.spawnWave();const AL=g.allies;const st0=AL[0]&&AL[0].st;if(AL[0]&&AL[0].st==='captive')g.allyJoin(AL[0]);return [st0,AL[0]&&AL[0].st]""")
    pg2 = await reload()
    b = await ev(pg2, "const key='danso3d-prog',saved=JSON.parse(localStorage.getItem(key));saved.locD={route:2,w:4,bn:3,mx:4,t:Date.now()};localStorage.setItem(key,JSON.stringify(saved));return saved.al[0]")
    pg3 = await reload()
    c = await ev(pg3, "G.pick='d';G.resume=true;g.newGame();return g.allies[0]&&g.allies[0].st")
    return a == ['captive', 'free'] and b == 1 and c == 'free', [a, b, c]

@test('equip_toggle')
async def t_eq(pg):
    r = await ev(pg, """start();G.bn=2;g.gainGear(Object.assign(g.rollG('b',1),{s:'hat'}));G.tab='eq';const st=document.getElementById('stw');g.drawStats();st.hidden=false;
      const q=s=>st.querySelector(s),n=()=>Object.keys(P.eq).filter(k=>P.eq[k]).length,id=P.eq.hat.id,k0=n();q('[data-gs="'+id+'"]').click();q('[data-un=hat]').click();const k1=n();
      q('[data-gs="'+id+'"]').click();const b=q('[data-eq="'+id+'"]');b&&b.click();return [k0,k1,n(),P.eq.hat&&P.eq.hat.id===id]""")
    return r[1] == r[0] - 1 and r[2] == r[0] and r[3], r

@test('light_count')
async def t_lightc(pg):
    # 구역을 옮겨도 켜진 조명의 개수는 그대로다(개수가 바뀌면 모든 재질을 새로 만드느라 화면이 멈칫한다). 열차와 대합실에서는 밝기만 0
    r = await ev(pg, """start();const o={};for(const z of['train','platform','hall','seoul','bus','lab','park']){g.setZone(z);let n=0;const v=q=>{if(q.visible===false)return;if(q.isPointLight||/PointLight/.test(q.type||''))n++;for(const c of q.children||[])v(c)};v(g.scene);o[z]=n}return o""")
    return len(set(r.values())) == 1, r

@test('hud_panel')
async def t_hudp(pg):
    # 상태판: 레벨과 경험치 테두리가 맞고, 악명 줄은 악명이 있을 때만 보인다. 같은 말은 겹쳐 뜨지 않는다
    r = await ev(pg, """start();const q=i=>document.getElementById(i),fr=()=>new Promise(r=>setTimeout(r,400)),o=[];
      P.xp=0;P.lv=7;g.addXp(g.xpNeed(7)/2);o.push(q('pfl').textContent,q('pfc').style.getPropertyValue('--x').startsWith('50'));
      const n=()=>[...document.querySelectorAll('.ft')].filter(e=>e.textContent==='시험말').length;for(let i=0;i<4;i++)g.ftext(P.x+1,1.5,P.z,'시험말','sys');o.push(n()<2);
      return (async()=>{G.noto=0;await fr();o.push(q('nor').hidden);G.noto=30;await fr();o.push(q('nor').hidden);return o})()""")
    return r == ['7', True, True, True, False], r

@test('gear_window')
async def t_gw(pg):
    # 장비 창: 고른 장비를 지금 낀 것과 비교하고, 강화는 확인을 거치고, 분해하면 토큰을 받는다. 아이템 카드를 누르면 바로 쓴다. 도감은 여섯 부위 여섯 등급
    r = await ev(pg, """start();const st=document.getElementById('stw'),q=s=>st.querySelector(s),N=s=>st.querySelectorAll(s).length,T=e=>e?e.textContent:'';
      P.eq.hat={id:801,s:'hat',b:0,g:0,lv:0};P.gear.length=0;P.gear.push({id:802,s:'hat',b:4,g:4,lv:6},{id:803,s:'shoe',b:1,g:1,lv:0});P.mat.tok=50;P.mat.charm=1;G.useCharm=false;g.recalc();G.tab='eq';G.pause=true;g.drawStats();st.hidden=false;const o={};
      q('[data-gs="802"]').click();o.cmp=[N('.gpn .up')>0,N('.gpn .dn')];q('[data-upn]').click();o.ask=[!!q('[data-upy]'),P.gear.find(x=>x.id===802).lv];q('[data-upc]').click();o.no=[!!q('[data-upy]'),P.mat.tok];
      q('[data-gs="803"]').click();const t0=P.mat.tok;q('[data-sc="803"]').click();o.sc=[P.gear.length,P.mat.tok>t0];q('[data-gs="802"]').click();q('[data-sc="802"]').click();o.sc2=[P.gear.length,!!q('[data-scy]')];q('[data-scc]').click();
      P.bag.push('power');G.tab='it';g.drawStats();P.pow=0;q('[data-use="3"]').click();o.use=[P.pow>0,P.bag.includes('power'),q('[data-use="3"]').disabled];
      G.tab='dx';g.drawStats();o.dx=N('[data-dx]');q('[data-dx=vest5]').click();o.dn=T(q('.ghd h4'));o.nan=/NaN|undefined/.test(st.textContent);return o""")
    return r == {'cmp': [True, 0], 'ask': [True, 6], 'no': [False, 50], 'sc': [1, True], 'sc2': [1, True], 'use': [True, False, True], 'dx': 36, 'dn': '용왕의 도포', 'nan': False}, r

@test('train_choice')
async def t_train(pg):
    # 1번째 역 정리 후 열차 선택창: '이전 역' 버튼은 숨김
    r = await ev(pg, """G.pick='d';g.newGame();G.state='play';run(30);g.enemies.forEach(e=>{e.hp=0;e.st='dead'});G.rally=0;run(300);await new Promise(r=>setTimeout(r,1200));
      return [document.getElementById('trc').hidden,document.querySelector('[data-tr=back]').hidden,document.querySelectorAll('[data-tr=stay]').length]""")
    return r == [False, True, 0], r

@test('reset')
async def t_reset(pg, reload):
    await ev(pg, "start();g.addXp(3000);g.gainGear(g.rollG('b',1));P.mat.tok=40;document.getElementById('svb').click();G.state='title';return 1")
    for _ in range(2):
        await pg.evaluate("document.getElementById('rsb').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}))")
        await pg.wait_for_timeout(200)
    await pg.wait_for_timeout(1200)
    r = await pg.evaluate("[__g.P.lv,__g.P.gear.length,__g.P.mat.tok,JSON.parse(localStorage.getItem('danso3d-prog')).loc]")
    return r[:3] == [1, 0, 0] and r[3] is None, r

@test('police_bench_civ')
async def t_police_bench_civ(pg):
    # 경찰 별1~5 모두 경험치·드랍, 승강장·2층 벤치 모두 들기, 시민 도망 속도(2.52)
    r = await ev(pg, """start();const cop={},rnd0=Math.random;Math.random=()=>0;let drops=0;const ip=g.items.push.bind(g.items);g.items.push=(...a)=>{drops+=a.length;return ip(...a)};
      for(let t=1;t<=5;t++){const i=idx(l=>l.sheriff&&l.tier===t),e=g.mkBoss(i,21.1,0);e.awake=true;e.intro=0;e.cd=99;e.said=1;e.bip=0;e.hp=1;e.gbT=1e9;face(e);e.ang=-Math.PI/2;
        const x0=P.xp+P.lv*1e6,n0=drops;P.atk=0;tap('KeyJ');run(30);cop[t]=[e.st==='dead',P.xp+P.lv*1e6>x0,drops>n0];e.hp=0;e.st='dead';run(100)}
      Math.random=rnd0;delete g.items.push;const bench=[];for(const z of['plat','hall']){g.setZone(z);run(5);const b=g.props.find(p=>p.type==='bench'&&!p.dead&&!!p.hall===(z==='hall'));
        g.enemies.forEach(e=>{e.hp=0;e.st='dead'});P.carry=null;P.x=b.x;P.z=b.z-.9;P.vx=P.vz=0;tap('KeyF');bench.push(P.carry===b);P.carry=null;
        const b2=g.props.find(p=>p.type==='bench'&&!p.dead&&p!==b&&!!p.hall===(z==='hall'));b2.hp=1;P.x=b2.x;P.z=b2.z-.9;P.ang=0;P.atk=0;tap('KeyJ');run(30);bench.push(!!b2.dead)}
      g.setZone('plat');run(5);const n=g.npcs[0];let sp=null;if(n){n.victim=null;n.hurtT=0;n.scared=5;n.x=20;n.z=0;P.x=10;P.z=0;const x0=n.x,z0=n.z;for(let i=0;i<30;i++)g.tick(1/60);sp=+(Math.hypot(n.x-x0,n.z-z0)*2).toFixed(2)}
      return {cop,bench,sp}""")
    ok = all(all(v) for v in r['cop'].values()) and r['bench'] == [True, True, True, True] and r['sp'] is not None and 2.2 < r['sp'] < 2.6
    return ok, r
@test('seoul_night')
async def t_seoul(pg, reload):
    # 공항도둑 격파 -> 1번 출구 계단 -> 서울 밤거리 -> 중간 보스 3명 -> 무협고수 -> 피해자인 척하는 장면 -> 경찰 포위망, 저장은 서울부터
    r = await ev(pg, """start();const wait=ms=>new Promise(r=>setTimeout(r,ms)),o=[],kill=()=>g.enemies.forEach(e=>{e.hp=0;e.st='dead';e.stT=.1}),live=()=>g.enemies.filter(e=>e.st!=='dead');
      G.wave=5;G.bn=3;G.sv={route:2,w:5,bn:3,mx:5,rd:1};g.enterConcourse(false);kill();P.x=22;P.hp=P.max=9999;run(3);if(G.cs)G.cs.t=99;run(90);if(G.bint)g.bossIntroEnd();kill();run(30);o.push(G.phase);
      P.x=58;P.z=-.6;run(2);await wait(600);o.push(G.zone);P.x=23;run(2);await wait(600);o.push(G.zone,G.phase);
      const mids=[];for(let n=0;n<3;n++){let th=0;for(let i=0;i<900&&!live().some(e=>e.mid);i++){run(1);const L=live();if(L.length&&!L.some(e=>e.mid)){th=Math.max(th,L.length);kill()}}if(th<3)o.push('no thugs');mids.push(live().find(e=>e.mid).look.atk);kill();run(10)}o.push(mids.join());
      for(let i=0;i<900&&G.phase!=='seoulBoss';i++)run(1);const b=live().find(e=>e.boss);o.push(b&&b.look.bk,G.phase);kill();run(260);o.push(G.phase);run(900);o.push(G.inf&&!!G.pc);return o""")
    pg2 = await reload()
    z = await ev(pg2, "G.pick='d';G.resume=true;g.newGame();await new Promise(r=>setTimeout(r,200));return G.zone")
    return r == ['hallExit', 'stair', 'seoul', 'seoulWalk', 'drunk,rider,guitar', 'jb', 'seoulBoss', 'seoulNews', True] and z == 'seoul', [r, z]

@test('jb_rematch')
async def t_jb_rematch(pg):
    # 무협고수에게 지면 다시 도전할 때 중간 보스 없이 바로 재대결하고, 이기면(경찰 포위망이 시작되면) 표시가 지워진다
    r = await ev(pg, """const o=[],live=()=>g.enemies.filter(e=>e.st!=='dead'),seoul=()=>{G.wave=5;G.bn=3;G.hallCleared=true;G.sv={w:5,c:0};g.enterSeoul();G.pause=false;G.note=0},until=f=>{let i=0;for(;i<900&&!f();i++){P.hp=P.max;run(1)}return i<900};
      start();seoul();o.push(G.midN);G.midN=G.thN=3;G.midT=0;g.enemies.forEach(e=>{e.hp=0;e.st='dead'});o.push(until(()=>G.phase==='seoulBoss'));P.shield=0;P.inv=0;P.hp=1;P.guard=false;g.hurtPlayer(live().find(e=>e.boss),9999);o.push(P.dead);
      start();seoul();o.push(G.midN);o.push(until(()=>G.phase==='seoulBoss'));o.push(live().length);g.pcStart(1);start();seoul();o.push(G.midN);return o""")
    return r == [0, True, True, 3, True, 1, 0], r


@test('seoul_road')
async def t_road(pg):
    # 차도 진입, 사람 앞에서 멈춤, 바로 앞에 뛰어들면 충돌, 점프 회피, 때려 부수기와 폭발, 새 차
    r = await ev(pg, """start();g.enterSeoul();G.midT=1e9;g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(60);const o={},C=g.seoul.userData.cars,c=C[0],z=c.z;
      P.hp=P.max=1000;P.inv=0;P.x=30;P.z=-12.8;run(2);o.road=P.z<-12;C.forEach((q,i)=>{if(i)q.z=999});
      const put=(d)=>{P.hp=1000;P.inv=0;P.hurtT=0;P.x=30;P.z=z;P.y=0;P.vx=P.vz=0;c.x=30-d;c.s=11;c.stop=0;c.hp=9;c.wr=0};
      put(14);run(180);o.stop=[P.hp,+c.s.toFixed(2),+(P.x-c.x).toFixed(1)];P.z=0;run(120);o.go=c.s>5;
      put(3);run(20);o.hit=P.hp;put(3);for(let i=0;i<30;i++){P.y=1.6;P.vy=0;run(1)}o.jump=P.hp;
      P.x=10;P.z=0;P.y=0;const e=g.mkEnemy('zombie',30,z);e.awake=false;e.wakeR=0;const h=e.hp;c.x=16;c.s=11;c.stop=0;run(120);o.foe=e.hp===h&&c.s<.5;
      put(9);c.s=0;c.x=30;P.z=z+1.6;P.x=30;P.ang=Math.PI;const h2=e.hp;let n=0;while(!c.wr&&n<60){P.inv=9;P.x=30;P.ang=Math.PI;e.x=33.8;e.z=z;e.st='walk';e.awake=false;g.pressed.atk=1;run(12);n++}o.wreck=c.wr>0;o.boom=e.hp<h2;P.x=5;P.z=0;run(600);o.back=c.wr===0&&c.hp===9;return o""")
    return (r['road'] and r['stop'][0] == 1000 and r['stop'][1] < .3 and 2.3 < r['stop'][2] < 4 and r['go'] and 600 <= r['hit'] <= 850
            and r['jump'] == 1000 and r['foe'] and r['wreck'] and r['boom'] and r['back']), r

@test('jabak_skills')
async def t_jabak(pg):
    # 점혈·따봉 장풍: 가드 불가 + 3초 스턴 + 연속 스턴 면역 / 옆으로 피하기 / 드롭킥·연타는 가드 가능
    r = await ev(pg, """start();g.enterSeoul();G.midT=1e9;const o={};
      const go=(k,opt={})=>{g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(120);const e=boss('jb');P.hp=P.max=5000;P.y=0;P.vx=P.vz=0;P.stunT=0;P.stImm=opt.imm||0;P.inv=0;P.hurtT=0;P.x=22;P.z=0;P.ang=Math.PI/2;e.x=22+(opt.d||2);e.z=0;e.ang=-Math.PI/2;e.st='wind';e.stT=.45;e.atkKind=k;e.cd=99;
        g.K.guard=!!opt.guard;run(10);P.guardT=1;if(opt.side)P.z=2.2;let st=0,n=0;for(let i=0;i<110;i++){run(1);e.cd=99;if(P.stunT>0){st=Math.max(st,P.stunT);n++}}g.K.guard=false;return {hurt:P.hp<5000,stun:+st.toFixed(1),x:+P.x.toFixed(1),est:e.st}};
      o.jeom=go('jeom',{guard:1});o.jeomSide=go('jeom',{side:1});o.jang=go('jang',{guard:1,d:5});o.jangSide=go('jang',{side:1,d:5});o.imm=go('jeom',{imm:9});o.drop=go('drop',{d:3});o.dropG=go('drop',{guard:1,d:3});o.dropSide=go('drop',{side:1,d:3});o.combo=go('combo',{d:1.3});o.comboG=go('combo',{guard:1,d:1.3});
      g.stunPlayer();P.stImm=0;return o""")
    s = lambda k: (r[k]['hurt'], r[k]['stun'] > 2.8)
    ok = (s('jeom') == (True, True) and s('jang') == (True, True) and s('jeomSide') == (False, False) and s('jangSide') == (False, False)
          and s('imm') == (True, False) and s('drop') == (True, False) and s('dropG') == (False, False) and s('dropSide') == (False, False)
          and s('combo') == (True, False) and s('comboG') == (False, False))
    return ok, r

@test('jb_leap')
async def t_leap(pg):
    # 천근추: 공중 무적, 가드 불가 낙하, 멈춘 그림자 밖으로 피하기, 충격파 2겹은 점프로만 넘기, 빗나가면 빈틈, 분노하면 연속(초보 2·고수 3)
    r = await ev(pg, """start();g.enterSeoul();G.midT=1e9;const o={};
      const go=(opt={})=>{G.mode=opt.hard?'h':'e';g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(120);for(const k in g.pressed)delete g.pressed[k];const e=boss('jb');if(opt.rage){e.rage=true;e.ubT=1e9}
        P.dead=false;P.hp=P.max=1e6;P.y=0;P.vx=P.vz=P.vy=0;P.onG=true;P.stunT=0;P.stImm=9;P.inv=0;P.hurtT=0;P.atk=0;P.x=22;P.z=0;P.ang=Math.PI/2;e.x=24;e.z=0;e.st='wind';e.stT=.1;e.atkKind='leap';e.cd=99;
        let land=0,air=0,hits=0,hp=P.hp,was=false,open=0,safe=true,slam=0,jumps=0;g.K.guard=!!opt.guard;
        for(let i=0;i<(opt.rage?620:330);i++){e.cd=99;if(!opt.guard)P.ang=Math.PI/2;const L=e.lp;
          if(L){was=true;const h=e.hp;if(i%7===0){g.hitEnemy(e,{dmg:20},1)}if(e.hp<h)safe=false;air=Math.max(air,e.y);if(opt.dodge&&L.s==='lock'&&L.t<.05&&land<9){P.x+=P.x<24?2.6:-2.6}}
          const w=(e.lw||[]).find(q=>{const d=Math.hypot(P.x-q.x,P.z-q.z);return d-q.r>0&&d-q.r<1.5});
          if(opt.jump&&w&&P.onG&&!P.y&&P.hurtT<=0){tap('Space');jumps++}
          const n0=L?L.n:0;run(1);if(L&&(e.lp!==L||L.n<n0)){land++;if(P.hp<hp)slam++}
          if(P.hp<hp){hits++;hp=P.hp}if(was&&!e.lp&&e.st==='stun')open++}
        g.K.guard=false;return {land,air:Math.round(air),hits,slam,open:+(open/60).toFixed(1),safe,jumps,vis:e.y===0&&!(e.hideT>0),w:!e.lw}};
      o.stay=go();o.guard=go({guard:1});o.dodge=go({dodge:1});o.clean=go({dodge:1,jump:1});o.rageE=go({rage:1,dodge:1,jump:1});o.rageH=go({rage:1,hard:1,dodge:1,jump:1});G.mode='e';return o""")
    ok = (r['stay']['slam'] == 1 and r['guard']['slam'] == 1 and r['dodge']['slam'] == 0 and r['dodge']['hits'] == 2 and r['clean']['hits'] == 0 and r['clean']['jumps'] == 2 and r['clean']['open'] > 1.8
          and r['rageE']['land'] == 2 and r['rageH']['land'] == 3 and all(v['safe'] and v['vis'] and v['w'] and v['air'] == 9 for v in r.values()))
    return ok, r

@test('grenade')
async def t_grenade(pg):
    # 공항도둑 수류탄: 떨어지고 나서 한 번만 피해를 주고, 원 밖으로 피하면 안 맞고, 연막이 남지 않는다
    r = await ev(pg, """start();const go=out=>{g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(80);P.x=20;P.z=0;P.dead=false;P.hp=P.max=1000;P.hurtT=0;const e=g.mkBoss(idx(l=>l.bk==='mask'),25,0);let hits=0,h=P.hp;g.eggThrow(e);
      for(let i=0;i<360;i++){e.x=25;e.z=0;e.st='stun';e.stT=9;if(out&&i>70)P.x=14;P.inv=0;run(1);if(P.hp<h)hits++;h=P.hp}return hits};return [go(false),go(true)]""")
    return r == [1, 0], r

@test('police_challenge')
async def t_police(pg, reload):
    # 무협고수 격파 뒤 경찰 포위망 5단계: 3단계 장갑차·5단계 로봇, 다 잡아야 다음 단계(시간 제한 없음), 깨면 체력 음료, 쓰러지면 단계 안내와 그 단계부터(무협고수 없이), 5단계 뒤에는 심야버스
    r = await ev(pg, """start();G.wave=5;G.sv={route:2,w:5,bn:3,mx:5,rd:1,hall:1};G.hallCleared=true;g.enterSeoul();G.midT=1e9;P.hp=P.max=1e7;const o={n:[],tiers:{},maxAlive:0,vil:0,left:0};
      const live=()=>g.enemies.filter(e=>e.st!=='dead'),kill=e=>{e.hp=0;e.st='dead';e.stT=.1};g.pcStart();
      for(let w=1;w<=4;w++){for(let i=0;i<600&&!(G.pc.on&&G.pc.w===w);i++)run(1);o.n.push(G.pc.q.length);const ts=new Set();
        for(let i=0;i<4000&&G.pc.on;i++){G.noto=0;P.hp=P.max;run(1);const L=live();o.maxAlive=Math.max(o.maxAlive,L.length);o.vil+=L.some(e=>!e.sheriff)?1:0;o.left+=L.some(e=>e.leaving)?1:0;L.forEach(e=>ts.add(e.tier));if(i%40===39)L.forEach(kill)}
        o.tiers[w]=[...ts].sort().join('');o['drink'+w]=(g.items?g.items.filter(q=>q.type==='drink').length:0)+P.bag.filter(q=>q==='drink').length>0}
      for(let i=0;i<600&&!G.pc.on;i++)run(1);o.w=G.pc.w;o.n.push(G.pc.q.length);
      /* 오래 버텨도 단계가 겹치지 않는다 */for(let i=0;i<60*60;i++){P.hp=P.max;run(1)}o.stay=[G.pc.w,live().length<=4];o.robo=false;
      P.max=100;P.hp=1;P.inv=0;for(let i=0;i<3000&&!P.dead;i++){P.inv=0;P.hp=Math.min(P.hp,1);run(1)}
      o.dead=P.dead;o.best=g.pcBest().w;await new Promise(r=>setTimeout(r,1500));o.txt=document.getElementById('ovs').textContent;return o""")
    pg2 = await reload()
    z = await ev(pg2, """G.pick='d';G.resume=true;g.newGame();await new Promise(r=>setTimeout(r,200));for(let i=0;i<600&&!(G.pc&&G.pc.on);i++){P.hp=P.max;run(1)}const a=[G.zone,!!G.pc,G.pc&&G.pc.w,g.enemies.some(e=>e.look.bk==='jb'),g.pcBest().w,G.sv.pw];
      /* 5단계를 끝내면 무한으로 이어지지 않고 버스가 온다 */G.pc.w=5;G.pc.on=true;G.pc.q=[];g.enemies.forEach(e=>{e.hp=0;e.st='dead';e.stT=.1});run(20);a.push(G.phase,G.inf,!!G.pc,G.sv.bio);run(600);a.push(G.zone,!!(G.busG&&G.busG.userData.in));P.x=G.busG.userData.tx+4;P.z=-7.4;run(3);await new Promise(r=>setTimeout(r,600));run(3);a.push(G.zone,G.bio);G.resume=false;g.newGame();return [...a,!!G.pc,G.bio,G.zone]""")
    ok = (r['n'] == [4, 4, 5, 5, 5] and r['maxAlive'] <= 4 and r['vil'] == 0 and r['left'] == 0 and all(('4' in r['tiers'][str(w)]) == (w == 3) for w in range(1, 5)) and all(r['drink%d' % w] for w in range(1, 5))
          and r['w'] == 5 and r['stay'] == [5, True] and r['dead'] and r['best'] == 5 and '5/5단계' in r['txt'] and '경찰 5단계부터' in r['txt'] and '무협고수' not in r['txt']
          and z == ['seoul', True, 5, False, 5, 5, 'busStop', False, False, 1, 'seoul', True, 'bus', 1, False, 0, 'plat'])
    return ok, [r, z]

BIO = """start();P.hp=P.max=1e7;G.wave=5;G.sv={route:2,w:5,bn:3,mx:5,rd:1,hall:1};G.hallCleared=true;const live=()=>g.enemies.filter(e=>e.st!=='dead'),kill=e=>{e.hp=0;e.st='dead';e.stT=.05;e.bm=2};
  const skip=()=>{for(let i=0;i<2400&&G.cs;i++)run(1)},step=()=>{P.hp=P.max;P.vir=0;P.virT=0;if(G.bint)g.bossIntroEnd();G.pause=false;G.note=0;run(1)},wait=n=>new Promise(r=>setTimeout(r,n));"""

@test('ending_kept')
async def t_ending(pg, reload):
    # 끝판: 연타로는 결말이 넘어가지 않고, 보스를 잡은 순간 저장돼 도중에 꺼도 결말부터 잇고, 깬 횟수가 남고, 이어서 4막 첫차로 들어간다
    r = await ev(pg, BIO + """const o=[],w=n=>new Promise(r=>setTimeout(r,n));G.pick='d';g.bioSet(6);G.cs=null;G.quiet=1;const e=g.monSpawn('chief',20,0,{still:1});G.hallBoss=e;G.phase='bioBoss';e.bip=0;kill(e);run(3);o.push(G.phase,g.PR.locD.end,g.PR.locD.bio);
      run(300);o.push(!!G.cs);for(let i=0;i<60;i++){tap('KeyJ');run(5)}o.push(!!G.cs&&G.cs.t>4);return o""")
    pg2 = await reload()
    z = await ev(pg2, """const w=n=>new Promise(r=>setTimeout(r,n));G.pick='d';G.resume=1;g.newGame();G.resume=0;await w(200);const o=[G.bio,G.phase,!!G.cs,G.cs&&G.cs.dur];run(30);kd('KeyJ');run(60);ku('KeyJ');await w(600);o.push(G.fin3);run(30);kd('KeyJ');run(60);ku('KeyJ');o.push(G.state,g.PR.clr.locD,g.PR.locD.bio,g.PR.locD.fin,!!g.PR.locD.end,document.getElementById('ovs').textContent.includes('결말 완료 1번'));return o""")
    pg3 = await reload(); y = await pg3.evaluate("()=>document.getElementById('ovs').textContent")
    return r == ['bioClear', 1, 6, True, True] and z == [6, 'bioCine', True, 45, 1, 'play', 1, 7, 2, False, False] and '결말 완료 1번' in y, [r, z, y]

@test('bio_story')
async def t_bio_story(pg, reload):
    # 2막과 3막: 버스 장면에서 승객이 괴물로 변하고, 여섯 구역의 무리 3번과 보스를 차례로 지나 첫차 결말까지 간다. 장마다 저장되고 이어하기는 그 장부터. 2막까지만 있던 때 끝낸 저장(fin 1)은 3막 첫 장부터
    r = await ev(pg, BIO + """const o={kinds:{},boss:[],zones:[],waves:[],alive:0,save:[]};g.bioSet(1);o.cs=!!G.cs;o.seat=g.bioA.length;const x0=P.x;kd('KeyD');run(120);ku('KeyD');o.held=P.x===x0;skip();o.turned=live().length;o.phase=G.phase;
      let last='';for(let i=0;i<60*1500&&G.state==='play';i++){step();if(G.aid)o.aid=1;const L=live();o.alive=Math.max(o.alive,L.length);L.forEach(e=>o.kinds[e.look.mon]=1);const k=G.bio+':'+G.bs+':'+G.phase;if(k!==last){last=k;if(G.phase==='bioBoss'){o.boss.push(G.hallBoss.look.bk);o.save.push(G.sv.bio)}if(G.phase==='bioFight')o.waves.push(G.bio*10+G.bs)}
        if(!o.zones.includes(G.zone))o.zones.push(G.zone);if(G.phase==='bioWalk'&&G.bio>1)P.x+=.12;if(G.phase==='bioExit'&&!G.trans){o.ex=(o.ex||'')+G.bio;P.x=G.ex.x;P.z=G.ex.z}if(i%50===49)L.forEach(kill);if(G.trans)await wait(30)}
      await wait(50);o.end=[G.state,document.getElementById('ovt').textContent,G.sv.bio,G.sv.fin];o.n=Object.keys(o.kinds).sort().join();return o""")
    pg2 = await reload()
    z = await ev(pg2, """const out=[];
      for(const [b,f] of [[undefined],[2],[3],[19],[4],[5],[6],[1,1],[1,2],[1,0],[7,2],[1,3],[1,4],[1,5],[1,6]]){Object.assign(g.PR.locD,{bio:b,fin:f});G.pick='d';G.mode='e';G.resume=true;g.newGame();await new Promise(r=>setTimeout(r,120));out.push(G.zone);G.resume=false}g.newGame();out.push(G.zone,G.bio);return out""")
    ok = (r['cs'] and r['seat'] == 11 and r['held'] and r['turned'] == 4 and r['phase'] == 'bioFight' and r['zones'] == ['bus', 'bridge', 'lab', 'ruin', 'park', 'tower', 'train', 'roof', 'hive', 'core', 'rail'] and r['boss'] == ['driver', 'han', 'zero', 'amb', 'clown', 'chief', 'splay', 'sky', 'prof', 'cmdr'] and r['save'] == list(range(1, 11)) and r['ex'] == '1234589999'
          and r['waves'] == [c * 10 + i for c in range(1, 11) for i in range(3)] and r['alive'] <= 10 and r['n'] == 'alien,amb,boom,brute,chief,clown,cmdr,cop,crawl,croc,driver,eleph,elite,fly,greed,han,host,lump,monkey,para,parrot,prof,rsr,run,scream,shell,sky,spider,spit,splay,tiger,walk,wall,wing,zebra,zero' and r['end'] == ['over', '올 클리어', 7, 6]
          and z == ['seoul', 'bridge', 'lab', 'seoul', 'ruin', 'park', 'tower', 'ruin', 'train', 'bus', 'train', 'train', 'hive', 'core', 'bus', 'plat', 0])
    return ok, [r, z]

@test('alien_train')
async def t_alien_train(pg):
    # 4막 1스테이지: 첫차 안에서 정체가 드러나는 대사, 감염 게이지 없음, 위장한 외계인의 쓸기는 뛰면 안 맞음, 붙잡힌 승객은 쓰러뜨리면 기생체만 떨어지고 사람은 달아남, 손잡이 촉수에 묶이면 대시로 풀림
    r = await ev(pg, BIO + """const o=[],D=document.getElementById('dlg'),T=[];G.sv.bio=7;G.sv.fin=2;g.bioSet(7);G.quiet=0;
      for(let i=0;i<1500&&G.cs;i++){run(1);const t=D.textContent;if(D.classList.contains('on')&&T[T.length-1]!==t)T.push(t)}
      o.push(G.zone,T.join('/'),G.phase,G.vioT);P.virT=0;g.enemies.splice(0);G.phase='x';G.bq=[];run(30);o.push(P.vir|0);
      const hit=j=>{g.enemies.splice(0);P.hp=P.max=1e6;P.inv=0;P.x=26;P.z=0;P.y=0;P.vx=P.vz=0;const e=g.monSpawn('alien',27.9,0,{still:1});e.cd=0;let n=0,sn=0;for(let i=0;i<600;i++){P.x=26;P.z=0;e.x=27.9;e.z=0;G.pause=false;if(j&&(e.st==='strike'||e.st==='wind'&&e.stT<.1)){P.y=1;P.vy=0}run(1);if(P.hp<P.max){n=1;break}if(e.st==='strike')sn=1;else if(sn)break}return [sn,n]};
      o.push(hit(0),hit(1));
      g.enemies.splice(0);P.inv=99;run(900);const n0=g.bioA.length,h=g.monSpawn('host',28,0,{still:1});kill(h);run(4);o.push(g.bioA.length-n0);run(700);o.push(g.bioA.length-n0);
      G.phase='bioFight';G.bs=2;G.bq=[];g.monSpawn('para',35,0,{still:1});run(90);const q=G.strap[0];o.push(G.strap.length);G.rtI=0;for(let i=0;i<200&&!(G.rootT>0);i++){P.x=q.x;P.z=q.z;P.inv=99;run(1)}o.push(G.rootT>0);P.dashT=.2;run(2);o.push(G.rootT>0);return o""")
    return r[0] == 'train' and 0 <= r[1].find('다리 좀 오므리시오.') < r[1].find('이게 오므린 건데.') < r[1].find('왜 안 싸워? 바이러스까지 뿌려 줬는데!') < r[1].find('어쩐지. 댁들 짓이었소?') < r[1].find('뒤 칸은 내가 맡겠소.') and r[2:] == ['bioFight', 1, 0, [0, 1], [1, 0], 1, 0, 6, True, False], r

@test('splay_boss')
async def t_splay(pg):
    # 쩍벌 외계인: 쓸기는 뛰면 피하고, 세 자리 찍기는 세 번 떨어지며, 천장에서 떨어질 때 피하면 다리가 낀다. 체력 절반에서 열차 폭을 막고, 앞다리를 때리면 넘어진다. 이기면 열차가 떠오른다
    r = await ev(pg, BIO + """G.sv.bio=7;g.bioSet(7);skip();g.enemies.splice(0);G.phase='bioBoss';G.bmin=18.8;G.bmax=35.3;P.max=P.hp=1e6;P.x=26;P.z=0;const e=g.monSpawn('splay',30,0,{still:1}),h=()=>e.han;e.bip=0;G.hallBoss=e;const o=[],S=()=>{G.pause=false;G.note=0;G.aid=null;run(1)};S();S();
      const sw=j=>{e.st='walk';e.atkKind='';h().m='deck';h().first=1;h().cd=0;h().na=0;h().la='lstab';P.hp=P.max;P.inv=0;let n=0,seen=0;for(let i=0;i<500;i++){P.x=e.x-1.5;P.z=0;if(!seen){h().na=0;h().la='lstab'}if(e.atkKind==='lsweep')seen=1;P.y=j&&seen?1.2:0;if(j)P.vy=0;if(e.atkKind==='lstab'){e.st='walk';e.atkKind='';h().sb=null;h().cd=0}S();if(P.hp<P.max)n=1;if(seen&&e.st==='walk')break}return [seen,n]};
      o.push(sw(0),sw(1));
      e.st='walk';e.atkKind='';h().first=0;h().m='drop';h().mt=0;h().k=0;P.inv=0;P.hp=P.max;let st=0;for(let i=0;i<400;i++){P.x=e.x>27?20:34;P.y=0;S();if(e.st==='stun'){st=1;break}}o.push(st,P.hp===P.max);
      e.st='walk';h().m='deck';h().wn=0;e.hp=e.max*.49;P.inv=99;S();o.push(h().m,h().leg.join());let k=0;for(;k<60&&h().m==='wide';k++){P.x=e.x-1.2;e.hp-=5;for(let i=0;i<12;i++)S()}o.push(e.st,k>=8&&k<20);
      P.x=26;kill(e);for(let i=0;i<60*20&&G.bio===7;i++){S();if(G.trans)await wait(30)}await wait(40);o.push(G.state,G.bio,G.sv.bio);return o""")
    return r == [[1, 1], [1, 0], 1, True, 'wide', '4,4', 'stun', True, 'play', 8, 8], r

@test('sky_boss')
async def t_sky(pg):
    # 4막 2스테이지: 지붕에서 떨어지면 체력이 조금 깎이고 도로 던져 올려진다. 하늘 촉수는 끝을 세 번 자르면 눈을 뜬 채 기절하고 그때 피해가 두 배다. 이기면 3스테이지로 이어진다
    r = await ev(pg, BIO + """G.sv.bio=8;g.bioSet(8);skip();const o=[G.zone];g.enemies.splice(0);G.phase='x';g.bioBack(8);o.push(G.zone);const S=()=>{G.pause=false;G.note=0;G.aid=null;if(G.bint)g.bossIntroEnd();run(1)};
      P.max=P.hp=1000;P.inv=0;P.x=15;P.z=3.2;P.y=0;let mn=1e9;for(let i=0;i<240;i++){S();mn=Math.min(mn,P.hp)}o.push(mn<1000&&mn>800,Math.abs(P.z)<2.4);
      G.phase='bioBoss';P.max=P.hp=1e6;P.inv=1e6;const e=g.monSpawn('sky',26,0,{still:1});e.bip=0;G.hallBoss=e;let n=0,st=0;for(let i=0;i<60*60&&!st;i++){S();P.inv=99;for(const q of g.enemies)if(q.look.mon==='stub'&&q.st!=='dead'){kill(q);q.hp=0;n++}if(e.st==='stun')st=1}
      o.push(st,n>=3);kill(e);for(let i=0;i<60*30&&G.bio===8;i++){S();if(G.trans)await wait(30)}await wait(60);o.push(G.bio,G.zone,G.sv.bio);return o""")
    return r == ['train', 'roof', True, True, 1, True, 9, 'hive', 9], r

@test('hive_pals')
async def t_hive(pg):
    # 4막 3스테이지: 무리를 정리하면 고치에서 한 팀씩 구하고, 구한 사람들이 적을 기절시키거나 넘어뜨린다. 바이러스 웅덩이를 밟으면 감염이 오른다
    r = await ev(pg, BIO + """G.sv.bio=9;g.bioSet(9);skip();const o=[G.zone],S=()=>{P.hp=P.max;G.pause=false;G.note=0;run(1)};
      for(let k=0;k<3;k++){for(let i=0;i<60*40&&G.phase!=='bioExit';i++){step();if(G.phase==='bioWalk')P.x+=.12;if(i%40===39)live().forEach(kill)}P.x=G.ex.x;P.z=G.ex.z;for(let i=0;i<200&&!G.cs;i++)step();skip();o.push(G.pals.map(q=>q.k).join('+'))}
      g.enemies.splice(0);G.phase='bioFight';G.bs=1;G.bq=[];P.x=30;P.z=0;for(const q of G.pals)q.cd=.2;const L=[-1,0,1].map(z=>g.monSpawn('shell',32.5,z,{still:1}));let st=0,hp=0;const h0=L.map(e=>e.hp);for(let i=0;i<1500&&!(st&&hp);i++){S();P.x=30;P.inv=9;if(L.some(e=>e.st==='stun'))st=1;if(L.some((e,i)=>e.hp<h0[i]))hp=1}o.push(st,hp);
      g.enemies.splice(0);G.phase='x';P.vir=0;P.inv=0;g.vialPud(P.x,P.z);for(let i=0;i<60;i++){run(1);P.y=0}o.push(P.vir>5);return o""")
    return r == ['hive', 'spread', 'spread+phone', 'spread+phone+aunt', 1, 1, True], r

@test('prof_boss')
async def t_prof(pg):
    # 외계 박사: 쳐낸 병이 탱크를 터뜨리면 기절, 거품은 피해를 막고 여러 번 때리거나 헛점찌르기로 터진다. 체력 절반에서 커진다. 이기면 승강기로 함교에 간다
    r = await ev(pg, BIO + """G.sv.bio=9;g.bioSet(9);skip();g.enemies.splice(0);G.phase='bioBoss';G.bmin=55.6;G.bmax=71.6;P.max=P.hp=1e6;P.x=60;P.z=0;const e=g.monSpawn('prof',65,0,{still:1}),o=[],S=()=>{G.pause=false;G.note=0;P.inv=9;run(1)};e.bip=0;G.hallBoss=e;S();S();const h=()=>e.han;
      h().k='vial';h().wt=.02;for(let i=0;i<20&&!g.eprojs.length;i++)S();const v=g.eprojs.filter(q=>q.prof);o.push(v.length);P.ang=Math.PI/2;for(let i=0;i<200&&e.st!=='stun';i++){if(!v.some(q=>q.ret)){P.x=v[2].x-1;P.z=v[2].z;if(i%6===0)tap('KeyJ')}S()}o.push(e.st,g.bioG.hive.userData.U.tk.filter(t=>t.on).length);
      e.st='walk';e.stT=0;h().cd=99;h().bub=9;h().bubT=99;const hp=e.hp;g.hitEnemy(e,{dmg:50},1);o.push(e.hp===hp,h().bub>0);g.hitEnemy(e,{dmg:50,kiSkill:1},1);o.push(h().bub,e.st);
      e.st='walk';e.hp=e.max*.4;for(let i=0;i<200;i++)S();o.push(!!e.rage,h().gw>.6);
      kill(e);for(let i=0;i<60*30&&G.bio===9;i++){S();if(G.phase==='bioExit'&&!G.trans){P.x=G.ex.x;P.z=G.ex.z}if(G.trans)await wait(30)}await wait(60);o.push(G.bio,G.zone,(G.pals||[]).length);return o""")
    return r == [5, 'stun', 2, True, True, 0, 'stun', True, True, 10, 'core', 3], r

@test('cmdr_boss')
async def t_cmdr(pg, reload):
    # 외계 사령관: 70%에서 의자를 끌어안고 커지고, 쳐낸 부하에 맞고, 돌진을 피하면 벽에 박는다. 25%부터 구한 사람들과 반대쪽 주인공이 네 팔을 붙잡는다. 도중에 꺼도 결말부터 잇고 '올 클리어'로 끝난다
    r = await ev(pg, BIO + """G.sv.bio=10;G.pick='d';g.bioSet(10);skip();const o=[G.zone,G.pals.length];g.enemies.splice(0);G.phase='bioBoss';G.bmin=20.5;G.bmax=41;P.max=P.hp=1e6;P.x=30;P.z=0;const e=g.monSpawn('cmdr',35,0,{still:1}),h=()=>e.han,S=()=>{G.pause=false;G.note=0;P.inv=9;run(1)};e.bip=0;G.hallBoss=e;S();S();
      e.hp=e.max*.59;S();S();o.push(!!G.cs);skip();o.push(h().ph,h().m);for(let i=0;i<30;i++)S();
      e.st='walk';h().cd=99;h().k='charge';h().ra=-Math.PI/2;h().wt=.02;for(let i=0;i<200&&e.st!=='stun';i++){P.x=35;P.z=5.5;S()}o.push(e.st);
      e.st='walk';e.stT=0;h().m='deck';e.x=36;e.z=0;h().cd=99;P.x=30;P.z=0;P.ang=Math.PI/2;const hp=e.hp;h().k='throw';h().wt=.02;for(let i=0;i<260&&e.hp===hp;i++){const q=g.eprojs.find(q=>q.cmd&&!q.ret);if(q&&q.x-P.x<1.6&&i%6===0)tap('KeyJ');P.x=30;P.z=0;P.ang=Math.PI/2;S()}o.push(e.hp<hp);
      e.st='walk';e.stT=0;e.hp=e.max*.2;h().cd=0;for(let i=0;i<60*20&&!h().hold;i++)S();o.push(h().hold,h().hn,G.pals.some(q=>q.k==='hero'&&q.name==='자르반'),e.st);
      kill(e);run(3);o.push(G.phase,g.PR.locD.end,g.PR.locD.bio);return o""")
    pg2 = await reload()
    z = await ev(pg2, """const w=n=>new Promise(r=>setTimeout(r,n));G.pick='d';G.resume=1;g.newGame();G.resume=0;await w(200);const o=[G.bio,!!G.cs],Z=[];for(let i=0;i<60*120&&G.state==='play';i++){run(1);if(Z[Z.length-1]!==G.zone)Z.push(G.zone);if(G.trans)await w(30)}await w(40);o.push(Z.join(),G.state,document.getElementById('ovt').textContent,g.PR.locD.fin,g.PR.locD.bio,!!P.sit);return o""")
    return r == ['core', 3, True, 2, 'deck', 'stun', True, 1, 5, True, 'stun', 'bioClear', 1, 10] and z == [10, True, 'core,hive,rail,train', 'over', '올 클리어', 6, 7, False], [r, z]

@test('end_choice')
async def t_end_choice(pg, reload):
    # 4막 결말 뒤 고르기: 4막부터 다시 하거나 고수로 처음부터. 레벨과 장비는 그대로고, 초보 진행도 4막에 남는다
    A = """const w=n=>new Promise(r=>setTimeout(r,n)),W=()=>{G.sv.bio=10;g.addXp(30000);P.eq.hat={id:77,s:'hat',b:5,g:5,lv:3};g.recalc();g.bioSet(10);G.cs=null;g.bioWin();G.t+=2};const H=document.getElementById('ovh'),B=document.getElementById('ovb'),tp=e=>e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true}));window.confirm=()=>{window.cf=(window.cf||0)+1;return window.cy};"""
    r = await ev(pg, BIO + A + """W();const lv=P.lv,o=[G.state,!H.hidden,H.textContent,B.textContent];tp(B);await w(120);o.push(G.state,G.bio,G.mode,H.hidden,P.lv===lv,P.eq.hat.g);
      W();tp(H);await w(120);o.push(G.state,G.bio,G.mode,G.wave,G.zone,P.lv>=lv&&lv>5,P.eq.hat.g,P.eq.hat.lv,g.PR.locD.bio,window.cf||0);
      G.mode='e';g.PR.locHD={w:3,bn:1,route:2,mx:3,t:1};G.sv=Object.assign({},g.PR.locD);G.state='play';W();window.cy=false;tp(H);await w(60);o.push(G.state,g.PR.locHD.w,window.cf,G.mode);window.cy=true;tp(H);await w(120);o.push(G.state,G.mode,G.wave);return o""")
    return r == ['over', True, '고수 모드로 처음부터', '4막부터 다시 하기', 'play', 7, 'e', True, True, 5, 'play', 0, 'h', 1, 'train', True, 5, 3, 7, 0, 'over', 3, 1, 'e', 'play', 'h', 1], r

@test('han_origin')
async def t_han_origin(pg):
    # 한강 괴물이 나올 때 정체(버린 폐수와 쓰레기)를 말해 준다
    r = await ev(pg, BIO + """G.wave=5;g.bioSet(2);skip();live().forEach(kill);run(20);G.phase='x';G.quiet=0;G.bmin=46;G.bmax=73.6;g.DQ.length=0;const h=g.monSpawn('han',58,0,{still:1}),D=document.getElementById('dlg'),o=[];h.bip=0;h.cd=99;for(let i=0;i<700;i++){P.hp=P.max;P.inv=9;G.pause=false;run(1);const t=D.textContent;if(D.classList.contains('on')&&o[o.length-1]!==t)o.push(t)}return o.join('/')""")
    return 0 <= r.find('그워어') < r.find('폐수와 쓰레기') < r.find('버린 사람을'), r

@test('zoo_origin')
async def t_zoo_origin(pg):
    # 어린이대공원에 들어서면 동물이 왜 변했는지(바이러스가 옮음) 말해 준다
    r = await ev(pg, BIO + """G.wave=5;g.PR.seen=[];G.quiet=0;g.bioSet(5);const D=document.getElementById('dlg'),o=[];for(let i=0;i<60*20&&G.cs;i++){run(1);const t=D.textContent;if(o[o.length-1]!==t)o.push(t)}return o.join('/')""")
    return 0 <= r.find('먹이 주기') < r.find('짐승들한테까지 번졌') < r.find('옮긴 사람이 죄'), r

@test('story_thread')
async def t_story_thread(pg):
    # 이야기 앞뒤: 병원장이 어디로 갔는지, 경찰이 왜 마음을 바꿨는지, 약이 어디서 났는지 결말 전에 나오고, 장면 중에는 공격 버튼만 보인다
    r = await ev(pg, BIO + """const o={cine:[]},D=document.getElementById('dlg'),st=document.getElementById('stage');
      const rec=(b,f)=>{g.bioSet(b);skip();const L=[];let last='';f();run(6);o.cine.push(st.classList.contains('cine'));for(let i=0;i<60*50&&G.cs;i++){run(1);const t=D.textContent;if(t!==last){last=t;L.push(t)}}run(6);o.cine.push(st.classList.contains('cine'));return L.join('/')};
      o.ruin=rec(4,g.ruinOut);o.park=rec(5,g.parkOut);o.tower=rec(6,g.finale);o.top=rec(6,()=>{g.PR.seen=(g.PR.seen||[]).filter(k=>k!=='cs:chiefIn');g.chiefIntro()});return o""")
    t = r['tower']
    ok = (r['cine'][:7] == [True, False] * 2 + [True, True, True] and 0 <= r['top'].find('나도 걸렸는데') < r['top'].find('한 병만') < r['top'].find('남 주느니') and '원장은 약 가방만' in r['ruin'] and '더 흉해졌어요' in r['ruin'] and 'CCTV' in r['park'] and '먼저 덤빈 건' in r['park']
          and 0 <= t.find('아까운 내 약') < t.find('체포합니다') < t.find('한 상자 숨겨') < t.find('마셔도 왜 안') < t.find('먼저… 드세요') < t.find('밀쳐서 미안') < t.find('돌아왔어요') < t.find('이제야 듣는구먼') < t.find('만 안 변하셨') and '뿌' not in t and '무협고수' not in t)
    return ok, r

@test('bio_monsters')
async def t_bio_mon(pg):
    # 괴물 공격마다: 가만히 있으면 맞고, 정해진 방법으로 피하면 안 맞는다. 자폭은 다른 괴물도 날리고, 감염 100%는 잠깐 느려질 뿐 쓰러뜨리지 않는다
    r = await ev(pg, BIO + """g.bioSet(3);skip();G.phase='x';G.bmin=.4;G.bmax=61;const o={};
      const mk=(k,d)=>{live().forEach(kill);run(30);for(const f of g.bioF)f.t=1e9;run(2);P.hp=P.max=1e6;P.x=30;P.z=0;P.y=0;P.vx=P.vz=P.vy=0;P.onG=true;P.inv=0;P.hurtT=0;P.vir=0;P.virT=0;P.slowT=0;P.ang=Math.PI/2;g.K.guard=false;const e=g.monSpawn(k,30+d,0,{still:1});e.hp=e.max=1e6;e.bip=0;e.said=1;e.cd=99;e.tkT=99;e.sumT=99;e.brT=99;e.ubT=99;G.hallBoss=e;return e};
      const go=(k,atk,d,how)=>{const e=mk(k,d);e.cd=0;let i=0;while(e.atkKind!==atk&&i++<4000){G.pause=false;P.inv=9;P.x=30;P.z=0;if(e.st==='cool'||e.st==='strike'){e.st='walk'}e.x=30+d;e.z=0;e.y=0;e.vy=0;e.cd=0;run(1)}if(e.atkKind!==atk)return 'none:'+e.atkKind;for(const f of g.bioF)f.t=1e9;P.inv=0;P.hp=1e6;P.x=30;P.z=0;P.hurtT=0;
        for(i=0;i<170;i++){e.cd=99;if(how==='side'&&P.z<3.3&&(e.st!=='wind'||['mrush','mdash','mbelt'].includes(atk)||atk==='mcough'&&e.stT<.38))P.z+=.09;if(how==='back')P.x-=.1;if(how==='jump'){P.y=1.6;P.vy=0}if(how==='guard'){g.K.guard=true;P.guard=true;P.guardT=1;P.ang=Math.PI/2}run(1);if(P.hp<1e6)break}g.K.guard=false;return P.hp<1e6};
      const T=[['walk','mbite',1.5,'back'],['run','mlunge',3,'side'],['spit','mspit',5,'side'],['crawl','mpounce',3,'side'],['brute','mslam',2,'back'],['brute','mrush',6,'side'],['scream','mshriek',4,'jump'],['spider','mstab',2,'back'],['spider','mleap',5,'side'],['spider','mweb',5,'side'],['driver','mbelt',5,'side'],['driver','mclaw',1.4,'back'],['zero','mdash',5,'side'],['zero','mcough',1.8,'side']];
      for(const [k,a,d,h] of T)o[a+'_'+k]=[go(k,a,d,''),go(k,a,d,h)];
      {const e=mk('boom',2.2);e.cd=0;const w=g.monSpawn('walk',33,.5,{still:1});w.hp=w.max=1000;w.cd=99;for(let i=0;i<200&&e.bm!==2;i++)run(1);o.boom=[P.hp<1e6,w.hp<1000]}
      {const e=mk('boom',6);e.hp=1;g.hitEnemy(e,{dmg:99,aoe:1,nb:1},1);const b=e.st,h0=P.hp;G.pause=false;run(20);const early=e.bm;for(let i=0;i<80;i++){G.pause=false;run(1)}o.boomDead=[b,early,e.bm,P.hp>=h0]}
      {const e=mk('zero',5);e.hp=e.max*.4;run(2);const n=live().length;o.p2=[!!e.p2,e.hideT>0,n];const h=e.hp;g.hitEnemy(e,{dmg:50,aoe:1,nb:1},1);o.p2inv=e.hp===h}
      {mk('walk',9);P.hp=P.max=100;P.hp=3;g.virAdd(100);const a=P.virT>0;let slow=0;for(let i=0;i<420;i++){G.pause=false;live().forEach(e=>{e.x=50;e.cd=99});slow=Math.max(slow,P.slowT||0);run(1)}g.virAdd(50);o.vir=[a,slow>0,P.dead,P.hp>=1,P.virT<=0,P.vir<5]}
      return o""")
    ok = all(v == [True, False] for k, v in r.items() if '_' in k) and r['boom'] == [True, True] and r['boomDead'] == ['dead', 1, 2, True] and r['p2'] == [True, True, 3] and r['p2inv'] and r['vir'] == [True, True, False, True, True, True]
    return ok, r

@test('han_move')
async def t_han_move(pg):
    # 한강 괴물은 한자리에 서 있지 않는다: 난간을 타고 따라오고, 다리 위로 뛰어올라 쫓아오고, 반대편으로 뛰어들어 물속으로 돌아온다. 돌진을 피하면 난간에 박고 기절. 병원장은 타워와 땅을 오간다
    r = await ev(pg, BIO + """const o={};const go=(ch,k,x)=>{g.bioSet(ch);skip();live().forEach(kill);run(20);G.phase='x';G.bmin=ch===2?46:42;G.bmax=ch===2?73.6:65;const e=g.monSpawn(k,x,0,{still:1});e.bip=0;e.said=1;if(k==='chief')e.han.tx=x+2;G.hallBoss=e;const q={m:{},sd:{},far:0,up:0};let lx=e.x,lz=e.z;
        for(let i=0;i<60*75;i++){step();P.x=G.bmin+8+8*Math.sin(i/240);P.z=2*Math.cos(i/170);live().forEach(c=>{if(c!==e)kill(c)});q.m[e.han.m]=1;q.sd[e.han.sd]=1;q.far+=Math.hypot(e.x-lx,e.z-lz);lx=e.x;lz=e.z}return [Object.keys(q.m).sort().join(),Object.keys(q.sd).length,q.far>60]};
      o.han=go(2,'han',60);o.chief=go(6,'chief',62);
      g.bioSet(2);skip();live().forEach(kill);run(20);G.phase='x';G.bmin=46;G.bmax=73.6;const h=g.monSpawn('han',58,0,{still:1});h.bip=0;h.said=1;run(5);h.han.in=1;h.han.m='deck';h.x=59;h.z=0;P.x=52;P.z=0;P.hp=P.max=1e6;P.inv=0;g.gWind(h,'grush',.5);for(let i=0;i<200&&h.st!=='stun';i++){if(i>18){P.z=Math.min(4.6,P.z+.16)}run(1)}o.stun=[h.st,P.hp===1e6];return o""")
    return r == {'han': ['deck,dive,leap,rail,rise,under', 2, True], 'chief': ['deck,dive,leap,rail,rise', 1, True], 'stun': ['stun', True]}, r

@test('boss_retry')
async def t_boss_retry(pg):
    # 보스에게 지면 그 장 처음이 아니라 보스 바로 앞에서 체력을 채우고 다시 시작한다. 무리에게 졌거나 보스를 이긴 뒤에는 장 처음부터
    r = await ev(pg, BIO + """const o={};const die=()=>{for(let k=0;k<30&&!P.dead;k++){P.inv=0;P.shield=0;P.hp=1;P.hurtT=0;g.hurtPlayer(G.hallBoss||live()[0],99999)}return P.dead},again=ch=>{start();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(ch)};
      for(const ch of [1,2,3,4,5,6]){again(ch);skip();G.quiet=1;const at=g.BIOW[ch][3].at||0;G.bs=2;G.phase='bioWalk';P.x=Math.max(P.x,at+.5);for(let i=0;i<2400&&G.phase!=='bioBoss';i++)step();const b=G.phase==='bioBoss';for(let i=0;i<30;i++)step();const d=die();again(ch);const near=G.phase==='bioWalk'&&!G.cs&&Math.abs(P.x-(ch===1?6.8:at-5))<.1&&P.hp===P.max;for(let i=0;i<3000&&G.phase!=='bioBoss';i++){step();if(ch>1&&!G.cs&&G.phase==='bioWalk')P.x+=.1}const re=G.phase==='bioBoss';G.hallT=99;for(let i=0;i<20;i++)step();live().forEach(kill);for(let i=0;i<30&&G.phase==='bioBoss';i++)step();const won=G.phase;again(ch);o[ch]=[b,d,near,re,won,G.phase]}
      return o""")
    return all(v == [True, True, True, True, 'bioClear', 'bioCine'] for v in r.values()) and len(r) == 6, r

@test('wave_aid')
async def t_wave_aid(pg):
    # 초보: 2막과 3막에서 같은 장의 무리에게 질 때마다 보통 괴물 체력이 10%씩(최대 40%) 줄고, 보스를 이기면 처음으로 돌아간다. 고수는 그대로다
    r = await ev(pg, BIO + """const o={};for(const m of['e','h']){o[m]=[];const go=()=>{G.mode=m;start();G.mode=m;G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(5);G.cs=null;G.quiet=1;G.phase='bioFight';const e=g.monSpawn('zebra',20,0,{still:1});o[m].push(e.max);return e};
      for(let i=0;i<6;i++){const e=go();for(let k=0;k<30&&!P.dead;k++){P.inv=0;P.shield=0;P.hp=1;P.hurtT=0;g.hurtPlayer(e,99999)}}
      go();g.bioWave(3);G.phase='bioBoss';G.hallBoss=live().find(e=>e.boss)||G.hallBoss;live().forEach(kill);for(let i=0;i<40&&G.phase==='bioBoss';i++)step();go()}return o""")
    e = [round(v / r['e'][0], 2) for v in r['e']]
    return e == [1, .9, .8, .7, .6, .6, .6, 1] and len(set(r['h'])) == 1, r

@test('boss_poise')
async def t_boss_poise(pg):
    # 2막과 3막의 사람형 보스는 연타를 계속 맞아도 묶이지 않는다: 몇 대 맞으면 버티며 반격하고, 뒤의 보스일수록 더 빨리 버틴다. 기절 중에는 버티지 않는다
    r = await ev(pg, BIO + """const o={};for(const m of['e','h']){o[m]=[];for(const [k,c] of[['driver',1],['zero',3],['amb',4],['clown',5]]){start();G.mode=m;G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(c);G.cs=null;G.quiet=1;const e=g.monSpawn(k,10,0,{still:1});e.hp=e.max=1e7;P.x=9;P.z=0;P.ang=Math.PI/2;e.ang=-Math.PI/2;let n=0;for(;n<30&&!(G.t<(e.psT||0));n++){e.st='hurt';e.stT=.1;g.hitEnemy(e,{dmg:10},1)}const w=e.st+e.atkKind;e.st='walk';g.hitEnemy(e,{dmg:10},1);const kept=e.st;e.psT=0;e.ps=0;let q=0;for(;q<30;q++){e.st='stun';e.stT=2;g.hitEnemy(e,{dmg:10},1)}o[m].push([n,w,kept,G.t<(e.psT||0)])}}return o""")
    ok = lambda L: all(v[1] == 'windmclaw' and v[2] == 'walk' and not v[3] for v in L) and all(x[0] > y[0] for x, y in zip(L, L[1:]))
    return ok(r['e']) and ok(r['h']) and all(a[0] > b[0] for a, b in zip(r['e'], r['h'])), r

@test('boss_level')
async def t_boss_level(pg):
    # 보스 이름 옆에는 레벨 숫자를 붙이지 않는다(1막 승강장 보스와 2막, 3막 보스)
    r = await ev(pg, BIO + """const o=[];for(const [k,c] of[['driver',1],['han',2],['zero',3],['amb',4],['clown',5],['chief',6]]){start();G.wave=5;G.bn=3;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(c);G.cs=null;G.quiet=1;const e=g.monSpawn(k,10,0,{still:1});g.enemies.splice(0,g.enemies.length,e);G.boss=e;for(let i=0;i<6;i++){G.pause=false;run(1)}o.push([document.getElementById('bn').textContent,e.look.name])}start();G.cs=null;G.bio=0;G.bn=3;const e=boss('umb');G.boss=e;for(let i=0;i<6;i++){G.pause=false;run(1)}o.push([document.getElementById('bn').textContent,e.look.name]);return o""")
    return len(r) == 7 and all(a == b and a and 'Lv' not in a for a, b in r), r


@test('first_train')
async def t_first_train(pg):
    # 첫차 결말: 앉은 사람은 모두 좌석 위에 있고(문 앞 허공이 아니다), 할머니도 끝까지 좌석에 앉으며, 끝나면 창밖 색이 되돌아온다
    r = await ev(pg, BIO + """start();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(6);G.cs=null;g.firstTrain();const B=[[.3,2.1],[3.9,8.1],[9.9,14.1],[15.9,17.7]],on=x=>{const q=x%18;return B.some(b=>q>=b[0]+.1&&q<=b[1]-.1)},bad=[];let sat=0;const chk=t=>{for(const a of g.bioA)if(a.sit===1){sat++;if(!on(a.x)||Math.abs(a.z)<1.1)bad.push([t,a.x,a.z])}};
      chk(0);for(let i=0;i<20*30&&G.cs;i++){g.csTick(1/30);if(i%60===0)chk(i/30)}return {bad,sat,cs:!!G.cs}""")
    return not r['bad'] and r['sat'] > 50, r

@test('chief_weak')
async def t_chief_weak(pg):
    # 거대 병원장은 탑에서 뛰어내린 직후와 기절한 동안 두 배로 아프다. 평소와 다른 보스는 그대로다
    r = await ev(pg, BIO + """start();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(6);G.cs=null;G.quiet=1;const o={};const hit=(k,f)=>{g.enemies.length=0;const e=g.monSpawn(k,40,0,{still:1});e.hp=e.max=1e7;e.han=e.han||null;P.S.crit=0;P.x=39;P.z=0;P.ang=Math.PI/2;e.ang=-Math.PI/2;e.st='walk';const R=Math.random;Math.random=()=>.99;f(e);const h=e.hp;g.hitEnemy(e,{dmg:20,nb:1},1);Math.random=R;return h-e.hp};
      o.n=hit('chief',e=>{e.han.wkT=0});o.w=hit('chief',e=>{e.han.wkT=G.t+3});o.s=hit('chief',e=>{e.st='stun';e.stT=2});o.c=hit('clown',e=>{});o.cs=hit('clown',e=>{e.st='stun';e.stT=2});G.mode='h';o.hn=hit('chief',e=>{e.han.wkT=0});o.hs=hit('chief',e=>{e.st='stun';e.stT=2});return o""")
    return r['n'] > 0 and abs(r['w'] - 2 * r['n']) <= 1 and abs(r['s'] - 2 * r['n']) <= 1 and r['c'] == r['cs'] and abs(r['hs'] - 3 * r['hn']) <= 2, r

@test('zone_gaps')
async def t_zone_gaps(pg):
    # 2막과 3막 구역에 괴물이 끼어 못 나오는 막힌 틈이 없다: 0.2 격자로 걸어서 닿지 않는 칸을 센다
    r = await ev(pg, BIO + """const o={};start();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;const Z={2:['bridge',96,5.2],3:['lab',62,4.2],4:['ruin',96,5.6],5:['park',112,5.8],6:['tower',70,6]};
      for(const ch in Z){g.bioSet(+ch);const [z,zx,zz]=Z[ch],C=g.bioG[z].userData.cols,s=.2,nx=Math.floor(zx/s),nz=Math.floor(2*zz/s),B=new Uint8Array(nx*nz);for(let i=0;i<nx;i++)for(let j=0;j<nz;j++){const x=(i+.5)*s,q=-zz+(j+.5)*s;if(C.some(c=>Math.hypot(c.x-x,c.z-q)<c.r+.36)||x<1||x>zx-1||Math.abs(q)>zz-.36)B[i*nz+j]=1}
        const st=[[Math.floor(3/s),Math.floor(nz/2)]];while(st.length){const [i,j]=st.pop();if(i<0||j<0||i>=nx||j>=nz||B[i*nz+j])continue;B[i*nz+j]=2;st.push([i+1,j],[i-1,j],[i,j+1],[i,j-1])}o[z]=[B.filter(v=>v===0).length,B.filter(v=>v===2).length]}return o""")
    return len(r) == 5 and all(v[0] <= 3 and v[1] > 5000 for v in r.values()), r

@test('jump_cancel')
async def t_jump_cancel(pg):
    # 연타하다 누른 점프는 버려지지 않는다: 때린 직후 0.35초 안에 뛰고, 때리기 전에 눌러도 한 대는 나간다. 한 번 누르면 한 번만 뛴다
    r = await ev(pg, BIO + """const o=[];for(const h of['d','j'])for(const w of[1,4,9]){start();g.setHero&&g.setHero(h);G.quiet=1;g.enemies.length=0;P.x=20;P.z=0;P.y=0;P.onG=true;P.atk=0;P.hurtT=0;const pr=g.pressed;pr.atk=true;run(1);pr.atk=false;for(let i=0;i<w;i++)run(1);const a=P.atk;pr.jump=true;run(1);pr.jump=false;let t=-1,hit=false,n=0,up=!P.onG;if(up){t=0;n=1}hit=hit||P.atkHit;for(let i=1;i<90;i++){run(1);if(!P.onG&&!up){up=true;n++;if(t<0)t=i;hit=hit||P.atkHit}if(P.onG)up=false}o.push([a>0,t,hit,n])}return o""")
    return len(r) == 6 and all(v[0] and 0 <= v[1] <= 21 and v[2] and v[3] == 1 for v in r), r

@test('claw_notice')
async def t_claw_notice(pg):
    # 보스 할퀴기는 고수에서도 보고 막을 시간이 있다: 첫 예고 0.4초 이상, 이어지는 할퀴기 사이도 0.3초 이상
    r = await ev(pg, BIO + """const o={};for(const [k,c] of[['driver',1],['zero',3],['amb',4],['clown',5]]){start();G.mode='h';G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(c);G.cs=null;G.quiet=1;g.enemies.length=0;const e=g.monSpawn(k,9.2,0,{still:1});e.hp=e.max=1e7;e.y=0;let last='',w=[],t=0;for(let i=0;i<3600;i++){P.hp=P.max=1e7;P.dead=false;P.x=8;P.z=0;P.y=0;P.vx=P.vz=0;P.inv=9;P.vir=0;P.virT=0;P.stunT=0;G.pause=false;G.note=0;if(G.bint)g.bossIntroEnd();if(Math.abs(e.x-9.2)>1.5||Math.abs(e.z)>1){e.x=9.2;e.z=0}run(1);const s=e.st==='wind'&&e.atkKind==='mclaw'?'w':e.st;if(s==='w'&&last!=='w')t=e.stT;if(last==='w'&&s!=='w')w.push(t);last=s}o[k]=[w.length,Math.min(...w),Math.max(...w)]}return o""")
    return len(r) == 4 and all(v[0] >= 4 and v[1] >= .27 and v[2] >= .36 for v in r.values()), r

@test('giant_full')
async def t_giant_full(pg):
    # 큰 보스를 두 난이도로 90초씩 끝까지 돌린다: 오류 없이 모든 행동(매달리기, 뛰어내리기, 돌아가기)을 하고 몸 부품이 그대로다
    r = await ev(pg, BIO + """const o={};for(const [k,c] of[['han',2],['chief',6]])for(const m of['e','h']){start();G.mode=m;G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(c);G.cs=null;G.quiet=1;g.enemies.length=0;const e=g.monSpawn(k,55,0);e.hp=e.max=1e7;const seen={},kind=()=>Object.entries(e.han).filter(([n,v])=>Array.isArray(v)||(v&&v.isObject3D)).map(([n])=>n).sort().join();let k0='',err='';try{for(let i=0;i<5400;i++){P.hp=P.max=1e7;P.dead=false;P.vir=0;P.virT=0;P.stunT=0;G.pause=false;G.note=0;if(G.bint)g.bossIntroEnd();P.x=52;P.z=0;for(const q of g.enemies)if(q!==e)q.hp=0;run(1);if(i===60)k0=kind();if(e.han)seen[e.han.m]=1}}catch(x){err=String(x)}o[k+m]=[err,kind()===k0&&k0.length>0,Object.keys(seen).length,k0]}return o""")
    return len(r) == 4 and all(v[0] == '' and v[1] and v[2] >= 4 for v in r.values()), r

@test('gone_clean')
async def t_gone_clean(pg):
    # 사라진 적과 장면 배우는 말풍선 그림과 뼈대 그림까지 지운다(전에는 다시 도전할 때마다 메모리에 남았다)
    r = await ev(pg, BIO + """start();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(2);G.cs=null;G.quiet=1;g.enemies.length=0;let sk=0,mp=0;const wrap=a=>{a.rig.sk={dispose(){sk++}};a.bub={isObject3D:true,parent:null,material:{map:{dispose(){mp++}},dispose(){}}}};for(let i=0;i<3;i++)wrap(g.monSpawn('run',10+i,0,{still:1}));const a=[g.enemies.length];g.bioSet(3);a.push(sk,mp);sk=mp=0;const q=g.monSpawn('run',10,0,{still:1});g.enemies.length=0;wrap(q);g.bioA.push(q);g.bioSet(4);a.push(sk,mp,g.bioA.includes(q));return a""")
    return r == [3, 3, 3, 1, 1, False], r

@test('boss_resume')
async def t_boss_resume(pg):
    # 보스전 중에 꺼져도 보스 바로 앞에서 잇는다. 보스를 못 만난 저장과 다른 장의 기록은 장 처음부터 잇는다
    r = await ev(pg, """start();G.pick='d';const o=[],go=async L=>{g.PR.locD=Object.assign({route:2,w:5,bn:3,mx:5,rd:1,hall:1,cp:1,t:1},L);G.resume=true;g.newGame();await new Promise(r=>setTimeout(r,200));G.state='play';for(let i=0;i<30;i++){G.pause=false;G.note=0;P.hp=P.max=1e6;run(1)}return [G.bio,G.bs]};
      for(let b=2;b<=6;b++){const a=await go({bio:b}),x=P.x;G.cs=null;G.bq=[];g.bioBack(b);const k0=g.PR.locD.bk;for(let i=0;i<3000&&G.phase!=='bioBoss';i++){G.pause=false;G.note=0;P.hp=P.max=1e6;if(!G.cs)P.x+=.12;run(1)}const k1=g.PR.locD.bk,c=await go({bio:b,bk:k1}),y=P.x;o.push([a[0]===b,a[1]<2,k0===0,k1===b,c[0]===b,c[1]>=2,y>x+20]);const d=await go({bio:b===6?2:b+1,bk:b});o[o.length-1].push(d[1]<2)}
      return o""")
    return len(r) == 5 and all(all(v) for v in r), r

@test('fallen_clear')
async def t_fallen_clear(pg):
    # 쓰러진 큰 보스의 몸이 카메라 앞을 막으면 비쳐 보인다. 멀리 있으면 그대로다
    r = await ev(pg, BIO + """const o=[];for(const [k,c] of[['han',2],['chief',6],['amb',4]]){start();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.bioSet(c);G.cs=null;G.quiet=1;g.enemies.length=0;const e=g.monSpawn(k,55,0,{still:1});if(e.han){e.han.m='deck';e.han.g.position.y=0}e.hp=0;e.st='dead';e.stT=3;const see=x=>{P.x=x;P.z=0;P.y=0;e.x=55;e.z=0;G.cineOn=false;e.rig.root.visible=true;g.cam.position.x=x-5;g.cam.position.z=0;g.bigGhost();return !!e.gho};o.push([see(57),see(75)])}return o""")
    return r == [[True, False]] * 3, r

@test('note_key')
async def t_note_key(pg):
    # 능력치를 올리라는 쪽지가 떴을 때 B를 누르면 바로 능력치 창이 열린다. 다른 쪽지는 B로 닫히기만 한다
    r = await ev(pg, """start();const o=[];for(const op of[1,0]){document.getElementById('dlg').classList.remove('on');G.pause=false;G.note=0;g.enemies.forEach(e=>{e.hp=0;e.st='dead'});g.notice('쪽지','내용',op);const a=G.note;if(!op)G.noteS=performance.now()-1000;dispatchEvent(new KeyboardEvent('keydown',{code:'KeyB',cancelable:true}));o.push([a,G.note,!!G.pause])}return o""")
    return r == [[2, 0, True], [2, 0, False]], r

@test('corner_free')
async def t_corner_free(pg):
    # 벽에 붙은 차나 버스 뒤 구석에 밀려 들어간 괴물은 도로 쪽으로 빠져나온다(전에는 끼어서 서로 못 때렸다)
    r = await ev(pg, BIO + """const o={};start();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;for(const [c,z,zx,zz] of[[2,'bridge',96,5.2],[3,'lab',62,4.2],[4,'ruin',96,5.6],[5,'park',112,5.8],[6,'tower',70,6]]){g.bioSet(c);G.cs=null;G.quiet=1;const C=g.bioG[z].userData.cols;let bad=0,n=0;const e=g.monSpawn('run',10,0,{still:1});for(let x=2;x<zx-2;x+=.5)for(const s of[-1,1]){e.x=x;e.z=s*(zz-.02);for(let i=0;i<3;i++)g.collide(e,.3);n++;if(Math.abs(e.z)>zz-.2||C.some(q=>Math.hypot(q.x-e.x,q.z-e.z)<q.r+.2))bad++}o[z]=[bad,n]}return o""")
    return len(r) == 5 and all(v[0] == 0 and v[1] > 100 for v in r.values()), r

@test('act1_clue')
async def t_act1_clue(pg):
    # 1막에는 마스크 쓴 남자가 나오지 않는다(2막 버스에서 처음 만난다). 기침 단서는 남는다
    src = open(FILE, encoding='utf-8').read()
    r = await ev(pg, """start();G.quiet=0;const e=g.mkEnemy('zombie',P.x+3,P.z);e.awake=false;e.cd=99;let n=0;for(let i=0;i<1500&&!n;i++){P.hp=P.max;P.inv=9;G.pause=false;G.note=0;run(1);if(e.bub)n=1}return [n,G.mm===undefined]""")
    return r == [1, True] and '마스크 쓴 남자' not in src and '약 살 돈이 모자라서요' in src, r

@test('opening')
async def t_opening(pg, reload):
    # 새로 시작하면 달리는 열차 안: 쩍벌남, 통화남, 밀치기 아줌마들이 대사 뒤에 차례로 덤비고, 다 이기면 건대입구역에 내려 첫 웨이브가 나온다. 끝내기 전에는 저장되지 않는다
    r = await ev(pg, """const w=n=>new Promise(r=>setTimeout(r,n)),o={who:[],say:[],n0:0},live=()=>g.enemies.filter(e=>e.st!=='dead'),D=document.getElementById('dlg');g.PR.seen=['cs:ruinOut','plat:3'];G.pick='d';G.resume=1;g.newGame();G.resume=0;o.a=[G.zone,G.op,G.phase,!!G.cs,g.npcs.length,!!g.PR.locD];
      for(let k=1;k<4;k++){let l='';for(let i=0;i<1500&&G.cs;i++){run(1);const t=D.lastElementChild.textContent;if(t!==l){l=t;o.say.push(t)}}o.who.push(live().map(e=>e.look.name).sort().join());run(5);o.who.push(G.phase);live().forEach(e=>{e.hp=0;e.st='dead';e.stT=.05});run(8);G.pause=false;G.note=0;run(4);if(k<3){o.who.push(G.phase,G.op);const x=P.x;run(30);o.stay=G.phase==='opWalk';P.x=k===1?9.3:21.8;run(2)}}
      o.b=[G.phase,G.station,!!g.PR.locD];P.x=21;P.z=1.2;run(2);await w(600);run(5);o.c=[G.zone,G.wave,G.op|0,live().length>2,g.npcs.length>0,g.bioA.length,g.PR.locD&&g.PR.locD.w,!!G.quiet,D.classList.contains('on')];o.seen=g.PR.seen.join();return o""")
    pg2 = await reload()
    z = await ev(pg2, """G.pick='d';G.resume=1;g.newGame();G.resume=0;return [G.zone,G.op|0]""")
    ok = (r['seen'] == 'plat:1' and r['a'] == ['train', 1, 'opCine', True, 0, False] and r['who'] == ['쩍벌남', 'fight', 'opWalk', 2, '스피커폰 아저씨', 'fight', 'opWalk', 3, '밀치기 아줌마,밀치기 아줌마,자리 맡기 아줌마', 'fight']
          and r['stay'] and any('양심이 좁은' in x for x in r['say']) and any('가방도 요금' in x for x in r['say']) and r['b'] == ['open', '건대입구', False] and r['c'] == ['plat', 1, 0, True, True, 0, 1, False, True] and z == ['plat', 0])
    return ok, [r, z]

@test('opening_retry')
async def t_opening_retry(pg):
    # 열차 안에서 쓰러지면 그 빌런부터 다시, 꾹 누르면 장면이 넘어간다
    r = await ev(pg, """const o=[];G.pick='d';G.opS=2;G.resume=1;g.newGame();G.resume=0;o.push(G.op,G.phase,G.cs&&G.cs.dur);run(20);kd('KeyJ');run(60);ku('KeyJ');o.push(!!G.cs,g.enemies.map(e=>e.look.name).join(),G.phase);return o""")
    return r == [2, 'opCine', 7.8, False, '스피커폰 아저씨', 'fight'], r

@test('rival_talk')
async def t_rival_talk(pg):
    # 라이벌전 대사: 등장, 분노, 패배와 답. 자르반으로 할 때 상대 단소히어로의 이름과 "단소는"이 바뀌지 않는다
    r = await ev(pg, """const out=[];for(const c of['d','j']){start();g.setChar(c);G.quiet=0;g.DQ.length=0;const L=g.STL('rival'),e=g.mkEnemy('brawler',P.x+6,P.z,L);e.awake=true;e.intro=0;e.cd=99;e.ubT=99;e.bip=1;const o=[],D=document.getElementById('dlg'),see=n=>{for(let i=0;i<n;i++){P.hp=P.max;P.inv=9;G.pause=false;G.note=0;e.cd=99;run(1);const t=D.firstElementChild.textContent+': '+D.lastElementChild.textContent;if(D.classList.contains('on')&&o[o.length-1]!==t)o.push(t)}};see(560);e.hp=e.max*.2;see(260);e.hp=1;g.hitEnemy(e,{dmg:99999,sb:0},1);see(420);out.push(o.filter(t=>!/무전|방송/.test(t)))}return out""")
    d, j = r
    W = [['자르반: 멈추시오! 이 노선의 영웅은 나 하나로 족하오.', '단소히어로: 갑옷 입고 지하철 타는 양반이 누구더러 영웅이래.', '자르반: 어르신 대접은 여기까지요!', '자르반: 크윽… 허리만… 멀쩡했어도…', '단소히어로: 천천히 일어나시오. 급할 것 없소.'],
         ['단소히어로: 멈추시오! 이 노선의 영웅은 나 하나로 족하오.', '자르반: 단소 하나 들고 영웅이라? 내 검이 웃겠소.', '단소히어로: 이제 후렴이오. 꽉 잡으시오!', '단소히어로: 허허… 음 이탈이구먼.', '자르반: 다음엔 같은 편으로 봅시다.']]
    return all(w in x for x, ws in zip((d, j), W) for w in ws), r

@test('act3_monsters')
async def t_act3_mon(pg):
    # 3막 괴물 공격마다: 가만히 있으면 맞고, 정해진 방법으로 피하면 안 맞는다. 덩어리는 쓰러지면 둘로 갈라지고, 벽 타는 감염자는 매달려 있다 뛰어내린다
    r = await ev(pg, BIO + """g.bioSet(5);skip();G.phase='x';G.bmin=.4;G.bmax=110;const o={},Z=5;
      const mk=(k,d)=>{live().forEach(e=>{e.spl=1;kill(e)});run(30);for(const f of g.bioF)f.t=1e9;for(const e of g.eprojs)e.life=0;run(2);P.hp=P.max=1e6;P.x=60;P.z=0;P.y=0;P.vx=P.vz=P.vy=0;P.onG=true;P.inv=0;P.hurtT=0;P.vir=0;P.virT=0;P.slowT=0;P.ang=Math.PI/2;g.K.guard=false;const e=g.monSpawn(k,60+d,0,{still:1});e.hp=e.max=1e6;e.bip=0;e.said=1;e.cd=99;e.tkT=e.brT=99;e.smT=e.ubT=99;e.rT=0;G.hallBoss=e;return e};
      const go=(k,atk,d,how)=>{const e=mk(k,d);e.cd=0;let i=0;while(e.atkKind!==atk&&i++<5000){G.pause=false;P.inv=9;P.x=60;P.z=0;if(e.st==='cool'||e.st==='strike'||e.st==='down')e.st='walk';e.x=60+d;e.z=0;e.y=0;e.vy=0;e.cd=0;e.rT=atk==='mrush'?0:9;run(1)}if(e.atkKind!==atk)return 'none:'+e.atkKind;for(const f of g.bioF.slice(0,atk==='mthorn'?-5:-1))f.t=1e9;P.inv=9;run(1);P.inv=0;P.hp=1e6;P.x=60;P.z=0;P.hurtT=0;
        for(i=0;i<120;i++){e.cd=99;e.rT=99;if(how==='side'&&P.z<4.6&&(e.st!=='wind'||['mrush','mdash','mbeam','mroll'].includes(atk)))P.z+=.1;if(how==='back')P.x-=.13;if(how==='jump'){P.y=1.6;P.vy=0}run(1);if(P.hp<1e6)break}return P.hp<1e6};
      const T=[['wall','mclaw',1.2,'back'],['wall','mlunge',3,'side'],['lump','mslam',2.2,'back'],['lump','mrush',6,'side'],['monkey','mpounce',3,'side'],['monkey','mspit',6,'side'],['zebra','mrush',6,'side'],['croc','mbite',1.7,'back'],['croc','mlunge',3.4,'side'],['parrot','mdash',5,'side'],['fly','mspit',5,'side'],['elite','mdash',5,'side'],['tiger','mclaw',1.6,'back'],['tiger','mleap',5,'side'],['eleph','mthorn',6,'jump'],['eleph','mstomp',2.4,'back'],['amb','mstomp',3,'back'],['amb','mbeam',7,'side'],['clown','mroll',7,'side'],['clown','mclaw',1.6,'back']];
      for(const [k,a,d,h] of T)o[a+'_'+k]=[go(k,a,d,''),go(k,a,d,h)];
      {const e=mk('lump',4);e.hp=0;e.st='dead';e.stT=1;run(3);o.split=live().length}
      {const e=mk('wall',4);e.pch=1;e.py=4.2;e.pz=-5;run(20);const a=e.y>4;let t=0;for(let i=0;i<200;i++){run(1);if(e.y<.1&&e.pch<=0){t=1;break}}o.wall=[a,t]}
      {const e=mk('clown',5);e.hp=e.max*.45;run(3);o.p2=[!!e.p2,live().length>1]}
      return o""")
    ok = all(v == [True, False] for k, v in r.items() if '_' in k) and r['split'] == 2 and r['wall'] == [True, 1] and r['p2'] == [True, True]
    return ok, r

@test('bio_intro')
async def t_bio_intro(pg):
    r = await ev(pg, """start();G.wave=5;G.sv={w:5,c:0};G.bmax=9;g.bioSet(2);const free=G.bmax>50;G.cs=null;G.quiet=0;P.hp=P.max=9000;P.x=52;G.bs=2;G.phase='bioWalk';let n=0;while(!G.bint&&n++<300){G.pause=false;G.note=0;run(1)}
      const nm=document.getElementById('bnm').textContent,bar=document.getElementById('boss').hidden;g.bossIntroEnd();return [free,nm,bar,G.phase]""")
    return r == [True, '한강 괴물', True, 'bioBoss'], r


@test('bio_cop')
async def t_bio_cop(pg):
    # 감염된 기동대원: 앞에서 때리면 막히고, 3번째 공격이나 앞에서 네 번 때리면 방패가 깨진 뒤에는 맞고, 등 뒤는 처음부터 맞는다
    r = await ev(pg, """start();G.wave=5;G.sv={w:5,c:0};g.bioSet(3);G.cs=null;G.phase='x';g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(60);P.x=30;P.z=0;P.ang=Math.PI/2;
      const e=g.monSpawn('cop',31.2,0,{still:1});e.hp=e.max=1e5;const Q={dmg:10},f=(a,s)=>{e.ang=a;e.st='walk';e.dinvT=0;const h=e.hp;g.hitEnemy(e,Q,s);return h-e.hp};
      const front=f(-Math.PI/2,1),brk=f(-Math.PI/2,3),st=e.st,after=f(-Math.PI/2,1);e.gbT=0;const back=f(Math.PI/2,1);e.gbT=0;e.gbN=0;const many=[1,2,3,4].map(()=>{f(-Math.PI/2,1);return e.st});return [front,brk,st,after>0,back>0,many.join()]""")
    return r == [0, 0, 'stun', True, True, 'walk,walk,walk,stun'], r


@test('hero_name')
async def t_hero_name(pg):
    # 자르반으로 하면 대사창의 주인공 이름과 무기가 자르반 것으로 나온다
    r = await ev(pg, """start();G.pick='j';g.newGame();G.state='play';run(5);const d=document.getElementById('dlg'),o=[];g.bioSay('단소히어로','단소는 멀쩡하고.');o.push(d.firstElementChild.textContent,d.lastElementChild.textContent);
      G.pick='d';g.newGame();G.state='play';run(5);g.bioSay('단소히어로','단소는 멀쩡하고.');o.push(d.firstElementChild.textContent,d.lastElementChild.textContent);return o""")
    return r == ['자르반', '검은 멀쩡하고.', '단소히어로', '단소는 멀쩡하고.'], r


@test('bio_events')
async def t_bio_events(pg):
    # 버스 급정거: 괴물은 넘어지고, 막고 있으면 버티고, 가만히 있으면 밀린다. 병동 두 번째 무리만 정전되고 끝나면 밝아진다
    r = await ev(pg, """start();G.wave=5;G.sv={w:5,c:0};const o={};
      const brake=gd=>{g.bioSet(1);G.cs=null;G.seat=[];G.quiet=1;g.bioWave(1);let n=0;while(!(G.brk>0)&&n++<900){G.pause=false;G.note=0;P.hp=P.max=1e6;P.inv=9;P.hurtT=0;P.vir=0;g.K.guard=gd&&G.evW>0;run(1)}g.K.guard=false;const L=g.enemies.filter(e=>e.st!=='dead');return [G.brk>0,L.length>0&&L.every(e=>e.st==='down'),Math.abs(P.vx)>3]};
      o.guard=brake(true);o.stand=brake(false);
      const dark=i=>{g.bioSet(3);G.cs=null;P.x=21;g.bioWave(i);for(let k=0;k<120;k++){G.pause=false;G.note=0;P.hp=P.max=1e6;P.inv=9;run(1)}return +G.dark.toFixed(1)};
      o.d0=dark(0);o.d1=dark(1);G.phase='bioWalk';G.bs=1;P.x=22;run(240);o.after=+G.dark.toFixed(1);dark(1);g.bioSet(2);o.reset=G.dark;return o""")
    return r == dict(guard=[True, True, False], stand=[True, True, True], d0=0, d1=1, after=0, reset=0), r


@test('police_resume')
async def t_police_resume(pg):
    # 단계를 깨면 다음 단계가 저장되고, 단계 기록이 없는 예전 저장은 1단계부터, 어느 쪽도 무협고수는 나오지 않는다
    r = await ev(pg, """start();G.pick='d';const o=[],go=async L=>{g.PR.locD=Object.assign({route:2,w:5,bn:3,mx:5,rd:1,hall:1,cp:1,t:1},L);G.resume=true;g.newGame();await new Promise(r=>setTimeout(r,200));G.state='play';for(let i=0;i<900&&!(G.pc&&G.pc.on);i++){G.pause=false;G.note=0;P.hp=P.max=1e6;run(1)}return [G.zone,G.pc&&G.pc.w,g.enemies.some(e=>e.look.bk==='jb')]};
      o.push(await go({}));o.push(await go({pw:3}));G.pc.q=[];g.enemies.forEach(e=>{e.hp=0;e.st='dead';e.stT=.1});run(10);o.push([G.pc.on,g.PR.locD.pw,g.PR.locD.cp]);o.push((await go({pw:99}))[1]);G.resume=false;g.newGame();o.push([G.zone,!!G.pc]);return o""")
    return r == [['seoul', 1, False], ['seoul', 3, False], [False, 4, 1], 5, ['plat', False]], r


@test('police_aid')
async def t_police_aid(pg):
    # 초보: 같은 경찰 단계에서 질 때마다 경찰 체력 -15%(최대 -60%), 단계를 깨면 처음으로. 고수는 그대로
    r = await ev(pg, """const o={};for(const m of['e','h']){const h=[];const one=()=>{G.mode=m;start();G.mode=m;G.wave=5;G.hallCleared=true;G.sv={w:5,c:0};g.enterSeoul();G.midT=1e9;g.pcStart(1);const f=()=>g.enemies.find(e=>e.sheriff&&e.tier<4&&!e.elite&&e.st!=='dead');for(let i=0;i<900&&!f();i++){G.pause=false;G.note=0;P.hp=P.max;run(1)}return f()};
      for(let i=0;i<8;i++){const e=one();h.push(e.max);P.shield=0;P.inv=0;P.guard=false;P.hp=1;g.hurtPlayer(e,99999);if(!P.dead)return 'alive'}
      one();G.pc.q=[];g.enemies.forEach(e=>{e.hp=0;e.st='dead';e.stT=.1});run(10);h.push(one().max);o[m]=h}return o""")
    if not isinstance(r, dict): return False, r
    e = [round(v / r['e'][0], 2) for v in r['e']]
    return e == [1, .85, .7, .55, .4, .4, .4, .4, 1] and len(set(r['h'])) == 1, [e, r['h']]


@test('boss_climb')
async def t_boss_climb(pg):
    # 무협고수 뒤로 버스 기사, 한강 괴물, 0번 환자, 구급차 괴물, 관람차 삐에로, 거대 병원장 순서로 체력과 가장 아픈 한 방이 계속 커진다. 경찰은 단계마다 새 경찰이 앞 경찰보다 세고, 한 명씩은 무협고수보다 체력이 낮다
    r = await ev(pg, """const o={};const hit=(e,f)=>{P.max=P.hp=1e7;P.S.def=0;P.st.def=0;P.shield=0;P.inv=0;P.guard=false;P.y=0;P.x=e.x;P.z=e.z+.5;P.dead=false;const h=P.hp;f();return Math.round(h-P.hp)};
      for(const m of['e','h']){start();G.mode=m;G.wave=5;G.bn=3;const a=o[m]={hp:[],big:[],cop:[],dm:[]};const jb=g.mkEnemy('brawler',10,0,g.LOOKS.find(l=>l.bk==='jb'));a.hp.push(jb.max);a.big.push(Math.round(32*jb.dm));
        for(const [k,c,p] of[['driver',1,1],['han',2,1],['zero',3,1.1],['amb',4,1.1],['clown',5,1.1],['chief',6,1]]){G.bio=c;const e=g.monSpawn(k,10,0,{still:1});a.hp.push(e.max);a.big.push(Math.round(g.bigHit(k)*e.dm*p));if(k==='zero'){e.dm*=p;a.ub=hit(e,()=>g.ubBlast(e))>0}}
        G.bio=0;g.enemies.length=0;for(const [w,t] of[[1,1],[2,2],[3,4],[4,3],[5,5],[5,5.5]]){g.pcStart(w);G.pc.w=w;const e=g.pcSpawn(t);a.cop.push(e.max);a.dm.push(e.dm)}}return o""")
    up = lambda v: all(y > x for x, y in zip(v, v[1:]))
    return all(up(r[m]['hp']) and up(r[m]['big']) and up(r[m]['cop']) and up(r[m]['dm']) and max(r[m]['cop']) < r[m]['hp'][0] and r[m]['ub'] for m in 'eh'), r


@test('police_drink')
async def t_police_drink(pg):
    # 경찰 단계를 깨도 체력은 저절로 차지 않고, 체력 음료 1개만 나온다
    r = await ev(pg, """start();G.wave=5;G.sv={w:5,c:0};G.hallCleared=true;g.enterSeoul();G.midT=1e9;g.pcStart(1);const L=()=>g.enemies.filter(e=>e.st!=='dead');for(let i=0;i<900&&!L().some(e=>e.sheriff);i++)run(1);
      G.pc.q=[];g.enemies.length=0;P.max=1000;P.hp=300;P.x=30;const n=g.items.filter(q=>q.type==='drink').length+P.bag.filter(q=>q==='drink').length;for(let i=0;i<5&&G.pc.on;i++)run(1);return [G.pc.on,Math.round(P.hp),g.items.filter(q=>q.type==='drink').length+P.bag.filter(q=>q==='drink').length-n]""")
    return r == [False, 300, 1], r


@test('bio_hop')
async def t_bio_hop(pg):
    # 다리에 멈춘 버스 속으로는 들어갈 수 없고, 오래 못 다가온 괴물은 옆으로 뛰어넘어 온다. 가까이 있거나 공격 중이면 그대로 둔다
    r = await ev(pg, """start();G.wave=5;G.sv={w:5,c:0};g.bioSet(2);G.cs=null;G.quiet=1;const o=[];P.hp=P.max=1e6;
      const e=g.monSpawn('walk',9,0);e.awake=true;P.x=30;P.z=0;G.phase='x';G.bmax=75;for(let i=0;i<60*8.5;i++){G.pause=false;G.note=0;e.st='walk';e.x=9;e.z=0;P.x=30;P.z=0;g.bioTick(1/60);if(e.x!==9)break}
      o.push(+Math.abs(e.x-30).toFixed(1)<=3.2,e.y>1);
      const inside=(x,z)=>g.bioG.bridge.userData.cols.some(c=>Math.hypot(c.x-x,c.z-z)<c.r+.3);o.push(inside(1.3,-3.9),inside(5.2,-3.6),inside(5.6,-1.5));return o""")
    return r == [True, True, True, True, False], r


@test('train_dir')
async def t_train_dir(pg):
    # 이전 역 쪽 문 앞에 서서 "다음 역으로"를 골라도 다음 역으로 간다. 고르지 않고 문으로 걸어가면 이전 역으로 간다
    r = await ev(pg, """const o=[];for(const pick of['go','back']){start();G.wave=3;G.mxW=3;G.sv={w:3,c:0};g.setZone('plat');g.enemies.forEach(e=>{e.hp=0;e.st='dead';e.stT=0});G.phase='fight';P.x=12;P.z=4.4;
      for(let i=0;i<3000&&!G.trc;i++){P.x=12;P.z=4.4;P.hp=P.max;G.note=0;if(!G.trc)G.pause=false;run(1);if(i%30===0)await new Promise(r=>setTimeout(r,25))}
      const a=!!G.trc,z=G.zone;await new Promise(r=>setTimeout(r,450));window.dispatchEvent(new KeyboardEvent('keydown',{code:pick==='go'?'Enter':'Digit2'}));for(let i=0;i<900&&!G.trans;i++)run(1);o.push([a,z,G.dir]);await new Promise(r=>setTimeout(r,600))}return o""")
    return r == [[True, 'plat', 1], [True, 'plat', -1]], r


@test('boss_aid')
async def t_boss_aid(pg):
    # 초보: 같은 보스에게 질 때마다 다음 도전에서 보스 체력이 20%씩, 세 번 뒤에는 5%씩(최대 75%) 줄고, 고수는 그대로다
    r = await ev(pg, """const o={};for(const m of['e','h']){o[m]=[];for(let i=0;i<9;i++){G.mode=m;start();G.mode=m;G.wave=5;G.sv={w:5,c:0};g.bioSet(3);G.cs=null;G.quiet=1;G.pause=false;G.note=0;g.bioWave(3);const b=G.hallBoss;o[m].push(b.max);P.inv=0;P.hp=1;G.bint=null;G.pause=false;for(let k=0;k<20&&!P.dead;k++){P.inv=0;P.shield=0;P.hp=1;g.hurtPlayer(b,9999)}if(!P.dead)return 'alive'}}return o""")
    if not isinstance(r, dict): return False, r  # 쓰러뜨리지 못함
    e = [round(v / r['e'][0], 2) for v in r['e']]
    return e == [1, .8, .6, .4, .35, .3, .25, .25, .25] and len(set(r['h'])) == 1, [e, r['h']]


@test('bio_boss')
async def t_bio_boss(pg):
    # 한강 괴물: 빨간 줄 밖은 안전, 쓸기는 점프로 넘기, 난간 앞에서 때릴 수 있음. 버스 기사: 급정거는 막기로 버티면 기사가 휘청, 핸들은 점프
    r = await ev(pg, BIO + """const o={};g.bioSet(2);skip();G.phase='x';G.bmin=46;G.bmax=73.6;const h=g.monSpawn('han',60,-4.75,{still:1});h.bip=0;h.said=1;h.tkT=99;G.hallBoss=h;run(120);
      const set=(x,z)=>{P.hp=P.max=1e6;P.inv=0;P.hurtT=0;P.x=x;P.z=z;P.y=0;P.vx=P.vz=P.vy=0;P.onG=true;h.han.m='rail';h.han.cd=99;h.x=60;h.han.sd=-1};
      set(58,1);g.hanSlam(h,58,1);run(80);o.slam=P.hp<1e6;run(80);set(58,1);g.hanSlam(h,61,1);run(80);o.slamSafe=P.hp===1e6;run(80);
      set(56,1);g.hanSweep(h,1);run(200);o.sweep=P.hp<1e6;set(56,1);g.hanSweep(h,1);for(let i=0;i<200;i++){P.y=1.2;P.vy=0;run(1)}o.sweepJump=P.hp===1e6;
      set(60,-4.2);P.ang=Math.PI;run(2);P.ang=Math.PI;const hp=h.hp;for(let i=0;i<60;i++){P.ang=Math.PI;h.x=P.x;if(i%15===0)tap('KeyJ');else run(1)}o.reach=h.hp<hp;h.hp=1;g.hitEnemy(h,{dmg:99,aoe:1,nb:1},1);for(let i=0;i<300;i++){G.pause=false;run(1)}o.hanGone=!g.enemies.includes(h);
      g.bioSet(1);for(const a of g.bioA)a.sit=1;G.cs=null;G.phase='x';G.bmin=.4;G.bmax=15.4;const mk=()=>{g.enemies.forEach(kill);run(20);const e=g.monSpawn('driver',11,0,{still:1});e.bip=0;e.said=1;e.tkT=99;e.cd=99;e.brT=99;e.hp=e.max=1e6;P.hp=P.max=1e6;P.inv=0;P.hurtT=0;P.x=6;P.z=0;P.y=0;P.vx=P.vz=0;P.onG=true;P.ang=Math.PI/2;return e};
      const act=(k,t,f)=>{const e=mk();e.st='wind';e.stT=t;e.atkKind=k;e.lk=-Math.PI/2;for(let i=0;i<150;i++){G.pause=false;e.cd=99;f&&f(e,i);run(1);if(e.st==='stun')o.stun=1}g.K.guard=false;return P.hp<1e6};
      o.brake=act('mbrake',.6);o.brakeGuard=act('mbrake',.6,()=>{g.K.guard=true;P.guard=true});o.wheel=act('mwheel',.4);o.wheelJump=act('mwheel',.4,()=>{P.y=1;P.vy=0});return o""")
    ok = r == {'slam': True, 'slamSafe': True, 'sweep': True, 'sweepJump': True, 'reach': True, 'hanGone': True, 'brake': True, 'brakeGuard': False, 'stun': 1, 'wheel': True, 'wheelJump': False}
    return ok, r

@test('noto_decay')
async def t_noto(pg):
    # 악명 감소: 시민을 때린 뒤 3초가 지나면 초당 1.5, 빌런 처치는 (시민을 괴롭히던 빌런도) 5
    r = await ev(pg, """start();unlockGuard();G.noto=80;G.notoCool=0;run(120);const o=[+(80-G.noto).toFixed(1)];
      for(const h of [0,1]){const e=g.mkBoss(idx(l=>!l.boss&&!l.mid&&!l.sheriff&&l.kind==='brawler'),21,0);e.hp=1;e.awake=true;e.cd=99;face(e);if(h){e.harass=g.npcs[0]||{}}P.ki=100;G.noto=80;G.notoCool=9;for(let i=0;i<90&&e.st!=='dead';i++){e.cd=99;if(i%15===0)tap('KeyJ');else run(1)}o.push(e.st,+(80-G.noto).toFixed(1))}return o""")
    return r == [3, 'dead', 5, 'dead', 5], r

@test('cop_skills')
async def t_cop_skills(pg):
    # 경찰 기술: 포위(앞뒤 동시), 방패 벽(가드 가능), 호각(4초 가속 후 원래 속도), 레이저 빔(가드 불가·옆/점프 회피·쓸기)
    r = await ev(pg, """start();g.enterSeoul();G.midT=1e9;const o={};const mk=(t,x,z)=>{const e=g.mkBoss(idx(l=>l.tier===t),x,z);e.awake=true;e.hp=e.max=1e6;e.cd=0;return e};
      const base=()=>{g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(120);g.eprojs.length=0;G.noto=1000;G.tier=5;G.notoCool=1e9;G.reT=1e9;G.wallT=0;P.hp=P.max=1e6;P.x=28;P.z=0;P.y=0;P.vx=P.vz=0;P.inv=0;P.hurtT=0;P.ang=Math.PI/2;g.K.guard=false};
      const till=(f,n=900)=>{for(let i=0;i<n;i++){if(f())return true;P.hp=1e6;P.inv=9;P.x=28;P.z=0;run(1)}return false};
      base();const a=mk(1,30,0),b=mk(1,31,1);o.sur=till(()=>{a.cd=Math.max(a.cd,.02);return a.st==='wind'&&b.st==='wind'&&a.stT===b.stT});o.surSides=(a.x-P.x)*(b.x-P.x)+(a.z-P.z)*(b.z-P.z)<0;
      for(const guard of[0,1]){base();const c=mk(2,33,1),d=mk(2,33.5,-1);let hit=0;o['wall'+guard]=till(()=>c.atkKind==='wall'&&c.st==='strike'&&d.atkKind==='wall');P.inv=0;P.hp=1e6;g.K.guard=!!guard;P.guardT=1;for(let i=0;i<60;i++){run(1);if(c.st!=='strike'&&d.st!=='strike')break}o['wallHit'+guard]=P.hp<1e6;g.K.guard=false}
      base();const w=mk(3,33,0),q=mk(2,34,-1);q.cd=99;const v0=q.spd;o.whis=till(()=>q.hurT>0);o.fast=+(q.spd/v0).toFixed(2);till(()=>!(q.hurT>0));o.back=+(q.spd/v0).toFixed(2);
      const beam=(m)=>{base();const e=mk(5,33,0);if(m==='sweep')e.hp=e.max*.4;e.bmT=0;if(!till(()=>e.atkKind==='beam'))return 'none';let i=0;while(e.st==='wind'&&i++<200){P.inv=9;if(m==='side'&&e.stT<.35)P.z=2;run(1)}
        P.inv=0;P.hp=1e6;if(m==='guard'){g.K.guard=true;P.guardT=1}let mn=1e6;for(i=0;i<80&&e.st==='strike';i++){P.x=28;P.z=m==='side'?2:0;if(m==='jump'){P.y=1.2;P.vy=0}run(1);mn=Math.min(mn,P.hp)}g.K.guard=false;P.y=0;return [mn<1e6,e.st]};
      for(const m of['hit','guard','side','jump','sweep'])o['beam_'+m]=beam(m);return o""")
    ok = (r['sur'] and r['surSides'] and r['wall0'] and r['wall1'] and r['wallHit0'] and not r['wallHit1'] and r['whis'] and r['fast'] == 1.3 and r['back'] == 1
          and r['beam_hit'] == [True, 'cool'] and r['beam_guard'] == [True, 'cool'] and r['beam_side'][0] is False and r['beam_jump'][0] is False and r['beam_sweep'][0] is True)
    return ok, r

@test('cop_elite')
async def t_cop_elite(pg):
    # 테이저(가드 불가·짧은 스턴·옆으로 회피), 지원 포격 3발(계속 움직이면 회피), 혼자 하는 방패 돌격, 정예(마지막 등장·더 단단함), 동시에 최대 4명
    r = await ev(pg, """start();g.enterSeoul();G.midT=1e9;const o={};
      const mk=(t,x)=>{g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(120);G.noto=1000;G.tier=5;G.notoCool=1e9;G.reT=1e9;G.wallT=1e9;G.tzT=1e9;P.hp=P.max=1e6;P.x=28;P.z=0;P.y=0;P.vx=P.vz=0;P.inv=0;P.hurtT=0;P.stunT=0;P.stImm=0;P.ang=Math.PI/2;g.K.guard=false;const e=g.mkBoss(idx(l=>l.tier===t),x,0);e.awake=true;e.hp=e.max=1e6;e.cd=0;e.clT=e.whT=1e9;return e};
      const tz=m=>{const e=mk(1,32);G.tzT=0;e.tzT=0;let i=0;while(e.atkKind!=='taser'&&i++<300){P.inv=9;P.x=e.x-4;P.z=e.z;run(1)}if(e.atkKind!=='taser')return 'none';P.inv=0;P.hp=1e6;if(m==='guard'){g.K.guard=true;P.guardT=1}let st=0;for(i=0;i<80&&(e.st==='wind'||e.st==='strike');i++){if(m==='side'&&e.st==='wind'&&e.stT<.3)P.z=e.z+1.6;run(1);st=Math.max(st,P.stunT||0)}g.K.guard=false;return [P.hp<1e6,+st.toFixed(1)]};
      for(const m of['hit','guard','side'])o['tz_'+m]=tz(m);
      const call=mv=>{const e=mk(3,34);e.clT=0;let i=0;while(e.atkKind!=='call'&&i++<300){P.inv=9;run(1)}if(e.atkKind!=='call')return 'none';let hits=0,h=P.hp;for(i=0;i<200;i++){e.cd=99;e.x=36;P.inv=0;if(mv){P.x-=.09;P.vx=-5.4}run(1);if(P.hp<h){hits++;h=P.hp}}return hits};o.call=call(0);o.callMove=call(1);
      {const e=mk(2,32);G.wallT=0;let i=0;while(e.atkKind!=='wall'&&i++<300){P.inv=9;P.x=e.x-4;P.z=e.z;run(1)}o.solo=e.atkKind;P.inv=0;P.hp=1e6;for(i=0;i<130;i++)run(1);o.soloHit=P.hp<1e6}
      g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(120);G.pc=null;g.pcStart();o.el=[];o.max=0;for(let w=1;w<=5;w++){for(let i=0;i<600&&!(G.pc.on&&G.pc.w===w);i++)run(1);let el=0,seen=new Set();for(let i=0;i<4000&&G.pc&&G.pc.on;i++){P.hp=P.max;run(1);const L=g.enemies.filter(e=>e.st!=='dead');o.max=Math.max(o.max,L.length);L.forEach(e=>{if(e.elite&&!seen.has(e)){seen.add(e);el++}});if(i%40===39)L.forEach(e=>{e.hp=0;e.st='dead';e.stT=.1})}o.el.push(el)}return o""")
    ok = (r['tz_hit'] == [True, 0.8] and r['tz_guard'] == [True, 0.8] and r['tz_side'] == [False, 0] and r['call'] >= 1 and r['callMove'] == 0
          and r['solo'] == 'wall' and r['soloHit'] and r['el'] == [1, 1, 1, 1, 1] and r['max'] <= 4)
    return ok, r

@test('joystick')
async def t_joy(pg):
    # 조이스틱: 원 밖을 눌러도 그 자리에서 시작, 55%만 밀어도 최고 속도, 멀리 끌면 중심이 따라옴, 떼면 멈춤, 스틱을 돌리면 지금 화면 방향으로
    r = await ev(pg, """start();document.getElementById('touch').classList.add('on');document.getElementById('ov').hidden=true;const z=document.getElementById('joyz'),jb=document.getElementById('joy'),q=jb.getBoundingClientRect(),R=q.width/2,cx=q.left+R,cy=q.top+R,o={R:R>20};
      const ev=(t,x,y)=>z.dispatchEvent(new PointerEvent(t,{pointerId:7,clientX:x,clientY:y,bubbles:true}));const v=()=>+Math.hypot(g.joy.x,g.joy.y).toFixed(2);
      ev('pointerdown',cx,cy);o.rest=v();ev('pointermove',cx+R*.55,cy);o.full=v();ev('pointermove',cx+R*.3,cy);o.part=v();ev('pointermove',cx+R*3,cy);ev('pointermove',cx+R*1.7,cy);o.flip=g.joy.x<0;ev('pointerup',cx,cy);o.up=v();
      ev('pointerdown',cx+R*1.4,cy-R*.5);o.off=v();ev('pointermove',cx+R*1.4,cy-R*1.3);o.offUp=[+g.joy.x.toFixed(1),+g.joy.y.toFixed(1)];ev('pointercancel',0,0);o.cancel=v();
      for(const e of g.enemies){e.hp=1e6;e.x=55;e.z=4;e.awake=false;e.wakeR=.01}P.x=15;P.z=0;P.inv=99;g.camYaw=P.ang=0;run(2);g.joy.x=1;run(90);g.joy.x=.7;g.joy.y=.7;run(2);g.joy.x=0;g.joy.y=1;run(2);const a=Math.atan2(P.vx,P.vz)-g.camYaw;o.diff=Math.abs(Math.round(Math.atan2(Math.sin(a),Math.cos(a))*57.3));g.joy.x=g.joy.y=0;return o""")
    ok = (r['R'] and r['rest'] == 0 and r['full'] == 1 and 0.3 < r['part'] < 0.6 and r['flip'] and r['up'] == 0 and r['off'] == 0 and r['offUp'] == [0, 1] and r['cancel'] == 0 and r['diff'] <= 12)
    return ok, r

@test('lady_down')
async def t_lady_down(pg):
    # 풍선껌녀는 쓰러지면 끝난다: 체포 장면 없이 정신 차리는 말만 하고, 바로 계단으로 올라가 대합실에 간다
    r = await ev(pg, """start();G.quiet=0;G.wave=4;P.hp=P.max=1e6;const e=g.mkEnemy('brawler',P.x+1,P.z,g.STL('lady'));e.awake=true;e.intro=0;e.bip=1;e.said=1;e.hp=1;const D=document.getElementById('dlg'),o=[];g.hitEnemy(e,{dmg:999,sb:0},1);let i=0;const see=()=>{const t=D.lastElementChild.textContent;if(D.classList.contains('on')&&!o.includes(t))o.push(t)};while(G.phase!=='upStairs'&&i++<1500){G.pause=false;G.note=0;run(1);see()}for(i=0;i<500;i++){G.pause=false;G.note=0;run(1);see()}
      const n=g.enemies.filter(q=>q.npc||q.sheriff).length,a=G.phase,b=G.sv.w;P.x=57;P.z=2.5;run(3);return [a,n,b,G.zone,G.phase,o]""")
    return r[:5] == ['upStairs', 0, 5, 'hall', 'hallApproach'] and any('낯가리는데' in x for x in r[5]) and any('딴사람' in x for x in r[5]), r

@test('thief_scene')
async def t_thief_scene(pg):
    # 공항도둑이 나오기 전에 상황이 있다: 캐리어를 잃어버린 승객 → 편의점 장면 → 싸움. 져서 다시 오면 장면 없이 바로 싸우고, 대합실을 떠나면 배우가 남지 않는다
    r = await ev(pg, """const D=document.getElementById('dlg'),go=()=>{const o=[];let cs=0;g.DQ.length=0;D.classList.remove('on');for(let i=0;i<300;i++)run(1);g.enterConcourse(false);G.trans=null;const see=()=>{const t=D.classList.contains('on')?D.lastElementChild.textContent:'';if(t&&!o.includes(t))o.push(t);if(G.cs)cs++};for(let i=0;i<420;i++){G.pause=false;G.note=0;P.inv=9;run(1);see()}g.enemies.forEach(e=>{e.hp=0;e.st='dead';e.stT=0});P.x=21;for(let i=0;i<60*22&&G.phase!=='hallBoss';i++){G.pause=false;G.note=0;P.inv=9;run(1);see()}return {o,cs,ph:G.phase,boss:g.enemies.filter(e=>e.boss).length,act:g.bioA.length}};
      start();g.PR.seen=[];G.wave=5;const a=go();G.cs=null;const b=go();const e=G.hallBoss;e.hp=0;e.st='dead';for(let i=0;i<700;i++){G.pause=false;G.note=0;run(1)}const ex=G.phase,H=G.hc,near=Math.hypot(H.own.x-H.bag.position.x,H.own.z-H.bag.position.z)<1||[H.own.x,H.own.z,H.own.anim];g.setZone('plat');return {a,b,ex,near,left:g.bioA.length,hc:!!G.hc}""")
    t = '|'.join(r['a']['o'])
    return (all(k in t for k in ('노란 캐리어', '계산하셔야죠', '기내용', '제 캐리어예요', '매입했냐')) and r['a']['cs'] > 600 and r['b']['cs'] == 0 and all(r[k]['ph'] == 'hallBoss' and r[k]['boss'] == 1 and r[k]['act'] == 2 for k in 'ab')
            and r['ex'] == 'hallExit' and r['near'] and r['left'] == 0 and not r['hc']), [r['ex'], r['near'], r['left'], r['hc'], [[r[k][x] for x in ('cs', 'ph', 'boss', 'act')] for k in 'ab'], t[-90:], r['b']['o']]

@test('talk_rule')
async def t_talk_rule(pg):
    # 방송은 안내만 하고 주인공을 부르지 않는다. 부탁은 눈앞에 서서 주인공을 보는 승객이 한다. 첫차에는 마스크 쓴 청년이 없다
    import re
    src = open(FILE, encoding='utf-8').read(); pa = re.findall(r"\bPA,'([^']*)'", src); tr = src[src.index('function firstTrain'):src.index('function firstTrain') + 5000]
    r = await ev(pg, """start();G.quiet=0;const w=n=>new Promise(r=>setTimeout(r,n)),o=[];for(const z of['train','plat','train']){G.pause=false;G.note=0;g.DQ.length=0;g.goZone(z);await w(600);run(2);const n=g.npcs.map(q=>[Math.hypot(q.x-P.x,q.z-P.z),Math.cos(q.ang-Math.atan2(P.x-q.x,P.z-q.z))]).filter(q=>q[0]<2.6&&q[1]>.9).length;o.push([G.zone,n>0,(G.ms[0]||{}).giver||''])}return o""")
    return ('무전)' not in src and '(방송)' not in src and len(pa) >= 3 and not any(k in x for x in pa for k in ('단소히어로', '어르신', '부탁')) and '마스크' not in tr
            and [q[0] for q in r] == ['train', 'plat', 'train'] and all(q[1] for q in r if q[2] == '승객')), [pa, r]

@test('heavy_skills')
async def t_heavy(pg):
    # 장갑차 3연속 포격·물대포(밀림, 막으면 덜, 옆이면 안 맞음), 로봇 로켓 펀치(갈 때·올 때, 막기 가능, 옆 회피)와 왕복 빔(두 번 점프)
    r = await ev(pg, """start();g.enterSeoul();G.midT=1e9;const o={};
      const mk=(t,d,k)=>{g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(150);G.noto=1000;G.tier=5;G.notoCool=1e9;G.reT=1e9;P.hp=P.max=1e6;P.x=28;P.z=0;P.y=0;P.vx=P.vz=P.vy=0;P.onG=true;P.inv=0;P.hurtT=0;P.stunT=0;P.ang=Math.PI/2;g.K.guard=false;const e=g.mkBoss(idx(l=>l.tier===t),28+d,0);e.awake=true;e.hp=e.max=1e6;e.cd=0;e.tcd=0;e.wcT=e.svT=e.rkT=e.bmT=1e9;e[k]=0;e.ang=-Math.PI/2;return e};
      const water=m=>{const e=mk(4,6,'wcT');let i=0;while(e.ta!=='water'&&i++<200)run(1);if(e.ta!=='water')return 'none';if(m==='guard'){g.K.guard=true;P.guardT=1}while(e.ta==='water'){if(m==='side'&&e.tT<1.65)P.z=3.2;e.wcT=1e9;run(1)}g.K.guard=false;return [P.hp<1e6,+(28-P.x).toFixed(1)]};
      o.w=water();o.wG=water('guard');o.wS=water('side');
      const salvo=mv=>{const e=mk(4,9,'svT');let i=0;while(e.ta!=='salvo'&&i++<200)run(1);if(e.ta!=='salvo')return 'none';let h=P.hp,n=0;for(i=0;i<220;i++){e.wcT=e.svT=1e9;if(!e.ta)e.tcd=9;P.inv=0;if(mv){P.x-=.09;P.vx=-5.4}run(1);if(P.hp<h){n++;h=P.hp}}return n};o.s=salvo(0);o.sM=salvo(1);
      const rk=m=>{const e=mk(5,5,'rkT');let i=0;while(e.atkKind!=='rocket'&&i++<300)run(1);if(e.atkKind!=='rocket')return 'none';P.x=e.x-5;P.z=e.z;P.hp=1e6;let n=0,h=P.hp;for(i=0;i<170;i++){e.cd=99;P.inv=0;P.hurtT=0;if(m==='guard'){g.K.guard=true;P.guardT=1;P.ang=Math.atan2(e.x-P.x,e.z-P.z)}if(m==='side'){if(e.st==='wind'&&e.stT<.3)P.z=e.z+2}else if(e.st==='strike'){P.x=e.x+Math.sin(e.ang)*5;P.z=e.z+Math.cos(e.ang)*5}run(1);if(P.hp<h){n++;h=P.hp}if(i>20&&e.st!=='wind'&&e.st!=='strike')break}g.K.guard=false;return [n,e.st]};
      o.r=rk();o.rG=rk('guard');o.rS=rk('side');
      const bm=m=>{const e=mk(5,5,'bmT');e.hp=e.max*.4;let i=0;while(e.atkKind!=='beam'&&i++<300)run(1);if(e.atkKind!=='beam')return 'none';while(e.st==='wind'){P.inv=9;P.x=e.x-5;P.z=e.z;run(1)}let n=0,h=P.hp=1e6;for(i=0;i<200&&e.st==='strike';i++){P.inv=0;P.hurtT=0;P.x=e.x-5;P.z=e.z;if(m){const a=Math.abs(Math.atan2(Math.sin(e.ang+Math.PI/2),Math.cos(e.ang+Math.PI/2)));P.y=a<.3?1.2:0;P.vy=0}run(1);if(P.hp<h){n++;h=P.hp}}P.y=0;return n};o.b=bm(0);o.bJ=bm(1);return o""")
    ok = (r['w'][0] and r['w'][1] > 2.5 and r['wG'][0] is False and r['wG'][1] < r['w'][1] * .65 and r['wS'][0] is False and r['s'] >= 2 and r['sM'] == 0
          and r['r'] == [2, 'cool'] and r['rG'][0] == 0 and r['rS'][0] == 0 and r['b'] == 2 and r['bJ'] == 0)
    return ok, r

@test('bio_bake')
async def t_bio_bake(pg):
    # 2막·3막 맵마다 구운 모델과 바닥 빛 그림이 있고, 게임이 그 이름으로 부르는지
    import json, struct
    root = os.path.dirname(os.path.abspath(FILE)); src = open(FILE, encoding='utf-8').read(); bad = []
    for z in ('bus', 'bridge', 'lab', 'ruin', 'park', 'tower'):
        f = os.path.join(root, 'models', 'bio-%s.glb' % z); d = open(f, 'rb').read(); j = json.loads(d[20:20 + struct.unpack('<I', d[12:16])[0]])
        if not (j['meshes'] and len(j['images']) == 1 and len(d) < 7e6 and os.path.exists(f[:-4] + '-floor.webp')): bad.append(z)
    return not bad and "models/bio-'+z+'.glb" in src and '&&bioKit(' not in src and 'bioKit(z);' in src, bad

@test('motion_smooth')
async def t_motion_smooth(pg):
    # 달리다 멈추면 몸이 앞으로 쏠렸다가 돌아오고, 서 있으면 흔들림이 가라앉는다
    r = await ev(pg, """const c={x:0,z:0,ang:0,anim:'run'};const st=(v,n)=>{let m=0;for(let i=0;i<n;i++){c.z+=v/60;const p={};g.inertia(c,p,1/60);m=Math.max(m,Math.abs(c.ine.f));if(!isFinite(p.add.spine[0]))return NaN}return m};const go=st(5,30);st(5,150);const mid=Math.abs(c.ine.f),stop=st(0,25);st(0,200);return [go,mid,stop,Math.abs(c.ine.f)].map(v=>+v.toFixed(3))""")
    return 0.02 < r[0] < .5 and r[1] < .01 and 0.02 < r[2] < .5 and r[3] < .01, r

@test('hud_ghost')
async def t_hud_ghost(pg):
    # 체력이 30% 아래면 체력 막대가 붉어지고, 카메라 앞을 막은 승객은 숨었다가 다시 나온다
    r = await ev(pg, BIO + """const L=()=>document.getElementById('hudL').classList.contains('low');const hurt=h=>{P.max=1e4;P.hp=h;P.inv=0;P.dead=false;G.cs=null;g.hurtPlayer({x:P.x+1,z:P.z,bang:{}},1,true)};hurt(2000);const a=L()&&P.hp<3000;hurt(9000);const b=L();
g.bioSet(1);G.cs=null;G.cineOn=0;const {x:cx,z:cz}=g.cam.position,n={x:cx+(P.x-cx)*.5,z:cz+(P.z-cz)*.5,rig:{root:{visible:true}}};g.bioA.push(n);g.bigGhost();const h=n.rig.root.visible;n.x+=9;n.z+=9;g.bigGhost();const v=n.rig.root.visible;g.bioA.pop();return [a,b,h,v]""")
    return r == [True, False, False, True], r

@test('mob_growth')
async def t_mob_growth(pg):
    # 일반 몹과 중간 보스는 주인공이 자란 만큼 강해지고, 보스는 체력은 그대로에 공격만 세진다. 그래도 그 장의 보스가 중간 보스보다 튼튼하다
    r = await ev(pg, BIO + """G.wave=5;g.bioSet(2);G.cs=null;const M=(lv,str,mx)=>{P.lv=lv;P.st.str=str;P.max=mx;g.enemies.length=0;return ['walk','brute','han'].map(k=>{const e=g.monSpawn(k,30,0,{still:1});return [e.max,e.dm]})};const a=M(20,30,500),b=M(50,120,1600);return {a,b}""")
    a, b = r['a'], r['b']
    return all(b[i][0] > a[i][0] * 1.5 and b[i][1] > a[i][1] * 1.4 for i in (0, 1)) and b[2][0] == a[2][0] and 1.2 < b[2][1] / a[2][1] <= 2.41 and b[1][0] < b[2][0], r

@test('hero_hole')
async def t_hero_hole(pg):
    # 큰 괴물이 주인공 앞을 막으면 주인공 둘레 구멍이 열렸다가 비키면 닫힌다
    r = await ev(pg, BIO + """G.wave=5;g.bioSet(4);G.cs=null;G.cineOn=false;g.enemies.length=0;const e=g.monSpawn('amb',55,0,{still:1});P.y=0;P.z=0;e.z=0;e.x=55;const see=x=>{P.x=x;g.cam.position.x=x-6;g.cam.position.z=0;g.bigGhost();return G.hole};return [see(57),see(80)]""")
    return r == [1, 0], r

@test('cmdr_reach')
async def t_cmdr_reach(pg):
    # 사령관이 커진 뒤에도, 몸에 밀려난 자리에서 휘두르면 맞는다
    r = await ev(pg, BIO + """G.wave=5;g.bioSet(10);G.cs=null;G.cineOn=false;g.enemies.length=0;const e=g.monSpawn('cmdr',30,0,{still:1});e.bip=0;G.bint=0;G.bmin=0;G.bmax=45;const out=[];for(const ph of[1,2]){P.x=26;P.z=0;for(let i=0;i<4;i++)g.cmdTick(e,.016);e.han.ph=ph;e.han.cd=9;e.st='walk';P.x=e.x-.5;P.z=e.z;for(let i=0;i<6;i++){e.han.cd=9;g.cmdTick(e,.016)}out.push(+(Math.hypot(P.x-e.x,P.z-e.z)-e.bw).toFixed(2))}return out""")
    return all(0 <= q <= .9 for q in r), r

@test('act4_look')
async def t_act4_look(pg):
    # 4막 맵마다 전용 색감이 있고, 함교와 자판기 그림 파일이 실제로 있고, 함교는 탱크가 깨졌다가 되돌아온다
    import re
    src = open(FILE, encoding='utf-8').read(); names = sorted(set(re.findall(r"kitTex\('([^']+)'", src))); root = os.path.join(os.path.dirname(os.path.abspath(FILE)), 'models')
    miss = [n for n in names if '+' not in n and not os.path.exists(os.path.join(root, n))]
    r = await ev(pg, BIO + """const k=['roof','hive','core','rail'].filter(z=>!g.FX.look[z]);G.wave=5;g.bioSet(10);G.cs=null;const U=g.bioG.core.userData.U,a=U.tl.visible;U.tl.visible=false;U.on=0;U.fall=1;U.chair.visible=false;g.coreReset();return [k.length,a,U.tl.visible,U.chair.visible,U.fall,U.con.length]""")
    return not miss and len(names) > 5 and r == [0, True, True, True, 0, 5], [miss, r]

@test('phone_text')
async def t_phone_text(pg):
    # 폰에서 안내 글이 기술 단추 자리까지 가지 않고, 콤보는 감염 수치 아래에 있다. 없는 기술 이름을 알려 주지 않는다
    src = open(FILE, encoding='utf-8').read()
    return '발차기(T)' not in src and '#banner{left:21.5%' in src and '#combo{top:52%}' in src, []

@test('load_cover')
async def t_load_cover(pg):
    # 새 그래픽을 받는 동안에는 장면을 가리고, 다 왔거나(또는 받을 것이 없으면) 가림이 풀린다
    src = open(FILE, encoding='utf-8').read()
    off = await pg.evaluate("()=>[document.getElementById('stage').classList.contains('ld'),getComputedStyle(document.getElementById('ovb')).display!=='none',getComputedStyle(document.getElementById('ldb')).display]")
    on = await pg.evaluate("()=>{const s=document.getElementById('stage');s.classList.add('ld');const r=[getComputedStyle(document.getElementById('ovb')).display,getComputedStyle(document.getElementById('ldb')).display];s.classList.remove('ld');return r}")
    return off == [False, True, 'none'] and on == ['none', 'flex'] and '<div id="stage" class="ld">' in src and 'if(LD.on||' in src and 's.onerror=ldEnd' in src, [off, on]

@test('settings')
async def t_settings(pg):
    # 설정: 저장 옆 단추로 열면 게임이 멈추고, 고른 값이 바로 바뀌며 저장된다. 시작 화면에서도 같은 창이 열린다
    a = await pg.evaluate("""()=>{const q=i=>document.getElementById(i),C=k=>q('stw').querySelector('[data-cf="'+k+'"]').click(),g=__g,o=[];
      q('cft').click();o.push(g.G.state,q('stw').hidden,!!q('stw').querySelector('[data-cf="reset:1"]'));dispatchEvent(new KeyboardEvent('keydown',{code:'KeyJ'}));o.push(g.G.state);dispatchEvent(new KeyboardEvent('keydown',{code:'Escape'}));o.push(q('stw').hidden);return o}""")
    b = await ev(pg, """start();G.cs=null;const q=i=>document.getElementById(i),C=k=>q('stw').querySelector('[data-cf="'+k+'"]').click(),o=[];q('cfb').click();o.push(G.pause,q('stw').hidden,!!q('stw').querySelector('[data-cf="reset:1"]'));
      C('spd:1');C('gfx:2');C('snd:0');C('snd:0');o.push(G.spdo,G.gfx,q('snd2').textContent,localStorage.getItem('danso3d-mute'),q('stw').querySelectorAll('.cfr button.on').length>=3);C('snd:1');q('cfb').click();o.push(G.pause,q('stw').hidden,G.tab);
      const s=q('svb').getBoundingClientRect(),c=q('cfb').getBoundingClientRect();o.push(c.left>=s.right-1&&c.left<s.right+3);return o""")
    return a == ['title', False, True, 'title', True] and b == [True, False, False, 1, 2, '소리 끔', '1', True, False, True, 'st', True], [a, b]

@test('inapp')
async def t_inapp(pg):
    # 인스타 같은 앱 안에서 열면 원래 브라우저로 여는 단추가 나오고, 보통 브라우저에서는 나오지 않는다
    off = await pg.evaluate("[__g.INAPP,document.getElementById('xb1').hidden,document.querySelector('#stage').classList.contains('turn')]")
    src = open(FILE, encoding='utf-8').read(); on = []
    for ua in ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Instagram 350.0', 'Mozilla/5.0 (Linux; Android 14; SM-S918N; wv) AppleWebKit/537.36 Chrome/130.0 Mobile Safari/537.36 Instagram 350.0'):
        c = await pg.context.browser.new_context(user_agent=ua, viewport={'width': 390, 'height': 700}, has_touch=True, is_mobile=True)
        await c.route('**/three.min.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body=STUB))
        await c.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(status=200, content_type='text/css', body=''))
        await c.route('http://t.local/**', lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body=src.replace('location.href="intent://"', 'window._i="intent://"')))
        q = await c.new_page(); await q.goto('http://t.local/a'); await q.wait_for_timeout(300)
        on.append(await q.evaluate("[__g.INAPP,document.getElementById('xb1').textContent,document.getElementById('xb1').getBoundingClientRect().width>=36,document.getElementById('iost').hidden,document.getElementById('stage').classList.contains('turn')]")); await c.close()
    return off == [False, True, False] and on == [[True, '사파리로 크게 보기', True, True, True], [True, '크롬으로 크게 보기', True, True, True]], [off, on]

@test('portrait_turn')
async def t_portrait(pg):
    # 폰을 세로로 들고 있어도 화면을 눕혀 그려 그대로 플레이된다: 크기, 멈추지 않기, 조이스틱 방향, 가로로 돌리면 원래대로
    src = open(FILE, encoding='utf-8').read()
    c = await pg.context.browser.new_context(viewport={'width': 390, 'height': 760}, has_touch=True, is_mobile=True)
    await c.route('**/three.min.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body=STUB))
    await c.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(status=200, content_type='text/css', body=''))
    await c.route('http://t.local/**', lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body=src))
    await c.add_init_script('delete Element.prototype.requestFullscreen'); q = await c.new_page(); await q.goto('http://t.local/a'); await q.wait_for_timeout(300)
    J = """()=>{const s=document.getElementById('stage'),b=s.getBoundingClientRect();return [s.classList.contains('turn'),s.clientWidth>s.clientHeight,Math.round(b.left),Math.round(b.top),Math.round(b.width),Math.round(b.height)]}"""
    a = await q.evaluate(J)
    b = await q.evaluate("""async()=>{const g=__g,z=document.getElementById('joyz'),e=(t,x,y)=>z.dispatchEvent(new PointerEvent(t,{bubbles:true,cancelable:true,pointerId:7,pointerType:'touch',clientX:x,clientY:y}));g.G.pick='d';g.newGame();const t0=g.G.t;await new Promise(r=>setTimeout(r,500));const r=document.getElementById('joy').getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,o=[g.G.t>t0];
      for(const d of[[0,60],[60,0]]){e('pointerdown',x,y);e('pointermove',x+d[0],y+d[1]);o.push(Math.round(g.joy.x),Math.round(g.joy.y));e('pointerup',x,y)}return o}""")
    await q.set_viewport_size({'width': 760, 'height': 390}); await q.wait_for_timeout(500); d = await q.evaluate(J); await c.close()
    # 세로 화면에서 아래로 밀면 눕힌 화면에서는 오른쪽, 오른쪽으로 밀면 위(앞)
    return a == [True, True, 0, 0, 390, 760] and b == [True, 1, 0, 0, 1] and d == [False, True, 0, 0, 760, 390], [a, b, d]

@test('skill_line')
async def t_skill_line(pg):
    # 스킬 노선도: 환승역은 하나만 고르고 토큰 2개로 바꾸며, 모두 되돌리면 토큰을 내고 포인트가 돌아온다
    r = await ev(pg, """start();P.mat.tok=6;P.lv=20;P.spt=4;P.sk={};G.tab='sk';g.openStats?0:0;G.pause=true;g.drawStats();const b=document.getElementById('stw'),C=q=>b.querySelector(q).click(),o=[b.querySelectorAll('[data-ss]').length,b.querySelectorAll('table').length];
      C('[data-ss=ax1]');C('[data-sk=ax1]');o.push(P.spt,P.sk.ax1);C('[data-ss=ax2]');C('[data-sk=ax2]');o.push(P.spt,!!P.sk.ax1,P.sk.ax2);C('[data-ss=s1]');C('[data-sk=s1]');C('[data-sk=s1]');o.push(P.spt,P.sk.s1);C('[data-sr]');o.push(P.sk.s1);C('[data-sr]');o.push(P.spt,Object.keys(P.sk).length);P.lv=1;g.drawStats();C('[data-ss=ay1]');o.push(b.querySelector('[data-sk=ay1]').disabled,P.mat.tok);G.pause=false;return o""")
    return r == [27, 0, 3, 1, 3, False, 1, 1, 2, 2, 4, 0, True, 0], r

@test('skill_respec_cost')
async def t_respec(pg):
    # 스킬 바꾸기와 되돌리기는 토큰이 모자라거나 싸우는 중이면 안 되고, 새로 배우기는 언제나 된다
    r = await ev(pg, """start();P.lv=20;P.spt=1;P.sk={ax1:1,a1:5};P.mat.tok=1;G.tab='sk';G.skS='ax2';G.pause=true;g.drawStats();const b=document.getElementById('stw'),q=s=>b.querySelector(s),two=()=>{for(let i=0;i<2;i++)q('[data-sr]').click()};
      const o=[q('[data-sk=ax2]').disabled,q('[data-sr]').disabled];g.skUp('ax2');o.push(!!P.sk.ax2,P.mat.tok);P.mat.tok=30;const e=boss('umb');e.x=P.x+3;g.drawStats();o.push(q('[data-sk=ax2]').disabled,q('[data-sr]').disabled);g.skUp('ax2');two();o.push(!!P.sk.ax2,P.sk.a1,P.mat.tok);
      g.skUp('s1');o.push(P.sk.s1,P.spt,P.mat.tok);e.hp=0;e.st='dead';g.drawStats();g.skUp('ax2');o.push(!!P.sk.ax1,P.sk.ax2,P.mat.tok);two();o.push(P.spt,P.mat.tok);G.pause=false;return o""")
    return r == [True, True, False, 1, True, True, False, 5, 30, 1, 0, 30, False, 1, 28, 7, 23], r

@test('skill_buttons')
async def t_skill_buttons(pg):
    # 기술 버튼 두 줄이 서로, 또 막기·점프·필살기·지도와 겹치지 않고 화면 가운데를 비운다
    out = []
    for w, h in ((844, 390), (667, 375), (932, 430)):
        await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(250)
        out.append(await ev(pg, """start();P.lv=20;P.sk={k1:1,k2:1,e1:1,s3:1,b1:1,m1:1};P.ki=100;run(12);const pad=document.getElementById('kiSkills').parentElement,ds=pad.style.display;pad.style.display='block';
          const q=['tGB','tES','tS','tWV','tRG','tMU','tG','tJ'].map(id=>{const r=document.getElementById(id).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,r.width/2]});let gap=99;for(let i=0;i<q.length;i++)for(let k=0;k<i;k++)gap=Math.min(gap,Math.hypot(q[i][0]-q[k][0],q[i][1]-q[k][1])-q[i][2]-q[k][2]);
          pad.style.display=ds;if(!(q[0][0]<q[3][0]&&q[1][0]<q[4][0]&&q[4][0]<q[2][0]))gap=-1;/* 기강 소요량 순서 */return [+gap.toFixed(1),+(Math.min(...q.slice(0,5).map(c=>c[0]-c[2]))/innerWidth).toFixed(2),+(q[0][2]*2).toFixed(0)]"""))
    return all(g > 1 and x > .6 and d >= 44 for g, x, d in out), out

@test('new_actives')
async def t_new_actives(pg):
    # 새 기술: 소리 화살과 검기는 줄 선 적을 모두 꿰뚫고, 신명과 기사의 맹세는 한동안 피해와 속도를 올렸다가 끝난다
    out = []
    for c in 'dj':
        out.append(await ev(pg, "const c='" + c + "';" + """start();if(c==='j'){G.pick='j';g.newGame();G.state='play';run(20);g.enemies.forEach(e=>{e.hp=0;e.st='dead'});run(100);G.phase='fight';G.arrFn=null}G.cs=null;P.lv=12;P.sk={e1:1,b1:1};P.x=20;P.z=0;P.ang=Math.PI/2;for(const q of g.props)q.x=999;
          const E=[4,7,10].map(d=>{const e=boss('umb');e.boss=false;e.x=20+d;e.z=0;e.st='stun';e.stT=9;return e}),o=[];P.inv=9;P.ki=200;const h=E.map(e=>e.hp);tap('KeyE');o.push(Math.round(P.ki)<=165);run(90);o.push(E.every((e,i)=>e.hp<h[i]),g.waves.length);
          Math.random=()=>.99;const hit=()=>{const e=E[0];e.st='stun';e.stT=9;e.hp=1500;g.hitEnemy(e,{dmg:100,aoe:1,nb:1},1);return 1500-e.hp};P.ki=100;const a=hit(),s=g.aspd();tap('KeyC');run(40);const d=hit();o.push(Math.round(d/a*100)/100,g.aspd()>s);P.sk.b1=5;o.push(Math.round(hit()/a*100)/100);P.sk.b1=1;run(60*11);o.push(Math.round(hit()/a*10)/10,Math.abs(g.aspd()-s)<1e-6);return o"""))
    good = lambda r: r[:3] == [True, True, 0] and abs(r[3]-1.21) < .02 and r[4] and abs(r[5]-1.37) < .02 and r[6:] == [1, True]
    return all(map(good, out)), out

@test('skill_effects')
async def t_skill_effects(pg):
    # 패시브: 오뚝이, 배수진, 반격 파동, 끝장내기와 기선 제압, 연속 대시, 숨 고르기, 만충
    r = await ev(pg, """start();G.cs=null;Math.random=()=>.99;P.lv=20;const o={},e=boss('umb');face(e);P.max=1000;const hurt=(h,d)=>{P.hp=h;P.inv=0;P.guard=false;P.dashT=0;P.dead=false;const a=P.hp;g.hurtPlayer(e,d);return a-P.hp};
      P.sk={};const base=hurt(300,100);P.sk={py2:1};o.back=Math.round(hurt(300,100)/base*100)/100;P.sk={py1:1};hurt(50,900);o.up=[P.hp,P.dead];
      const hit=k=>{e.st='walk';e.gdCd=1e9;e.max=2000;e.hp=k*2000;const h=e.hp;g.hitEnemy(e,{dmg:120,aoe:1,nb:1},1);return h-e.hp};P.sk={};const n=hit(.5),n2=hit(.2),n3=hit(.95);P.sk={ay1:1};o.fin=[hit(.5)===n,Math.round(hit(.2)/n2*20)/20];P.sk={ay2:1};o.first=[hit(.5)===n,Math.round(hit(.95)/n3*20)/20];
      P.sk={px1:1};const q=boss('flora');q.boss=false;q.hp=q.max=2000;q.x=P.x-1.5;q.z=0;P.guard=true;P.guardT=0;P.inv=0;P.dead=false;P.hurtT=0;P.ang=Math.PI/2;const qh=q.hp;g.hurtPlayer(e,10);o.wave=q.hp<qh;
      P.guard=false;P.hurtT=0;P.sk={};P.dashCd=0;P.dashT=0;P.inv=9;tap('ShiftLeft');run(16);const t=P.sinceDash;tap('ShiftLeft');o.one=P.sinceDash>t;run(60);P.sk={sy1:1};tap('ShiftLeft');run(16);tap('ShiftLeft');o.two=P.sinceDash<.05;run(90);
      P.sk={sx1:1};P.ki=0;q.hp=1;q.st='walk';g.hitEnemy(q,{dmg:50,aoe:1,nb:1,kiSkill:true},1);o.kill=Math.round(P.ki);return o""")
    return r == dict(back=.8, up=[1, False], fin=[True, 1.25], first=[True, 1.2], wave=True, one=True, two=True, kill=4), r

@test('note_waits')
async def t_note_waits(pg):
    # 안내 창(레벨업 등)은 이야기 장면을 가리지 않는다: 장면이 끝난 뒤에 뜬다
    r = await ev(pg, BIO + """const w=n=>new Promise(r=>setTimeout(r,n)),N=document.getElementById('note'),o=[];g.bioSet(2);G.note=0;G.pause=false;N.hidden=true;o.push(!!G.cs);g.notice('시험','장면 중',0,1);await w(900);run(5);o.push(!!G.cs,N.hidden,G.pause);skip();g.enemies.splice(0);g.bioSay('승객','말하는 중입니다');await w(1600);o.push(!!G.cs,N.hidden,G.pause);document.getElementById('dlg').classList.remove('on');await w(1600);o.push(N.hidden,G.pause);return o""")
    return r == [True, True, True, False, False, True, False, False, True], r

@test('item_pull')
async def t_item_pull(pg):
    # 떨어진 것은 1.7m 안에 오면 끌려와 주워지고, 멀면 그대로 있고, 이야기 장면 중에는 보이지 않는다
    r = await ev(pg, """start();G.cs=null;for(const e of g.enemies)e.st='dead';g.items.splice(0);P.bag.length=0;P.inv=99;P.x=20;P.z=0;P.vx=P.vz=0;g.dropItem('drink',21.4,0);g.dropItem('drink',24,0);const o=[g.items.length];run(100);o.push(P.bag.length,g.items.length,Math.abs(g.items[0].x-24)<.01,g.items[0].g.visible);return o""")
    return r == [2, 1, 1, True, True], r

@test('names')
async def t_names(pg):
    # 코드 검사: 선언하기 전에 쓰는 이름, 어디에도 없는 이름이 없어야 한다 (차를 반쯤 부술 때 나던 오류 같은 것)
    import subprocess, shutil
    if not shutil.which('node'): return True, 'node가 없어서 건너뜀'
    r = subprocess.run(['node', '--expose-internals', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lint.js'), FILE], capture_output=True, text=True, encoding='utf-8')
    return r.stdout.strip() == '찾은 것 0', (r.stdout + r.stderr)[-400:]

@test('car_hit')
async def t_car_hit(pg):
    # 거리의 차를 때리면 유리가 깨지고 끝내 부서진다. 오류가 나면 시험이 실패한다
    r = await ev(pg, """start();G.cs=null;g.bioSet(4);G.cs=null;G.phase='bioWalk';const q=g.props.find(p=>p.type==='car'&&!p.dead);if(!q)return ['차 없음',g.props.map(p=>p.type).slice(0,20)];
      const hp=q.hp;for(let i=0;i<40&&!q.dead;i++){for(const e of g.enemies)e.st='dead';P.x=q.x-q.r*.7-.6;P.z=q.z;P.ang=Math.PI/2;P.inv=9;P.hp=P.max;tap('KeyJ');run(30)}return [hp>1,q.gl===1,q.dead===true]""")
    return r == [True, True, True], r

async def main():
    html = open(FILE, encoding='utf-8').read()
    async with async_playwright() as p:
        kw = {'args': ['--no-sandbox']}
        if os.environ.get('CHROME'): kw['executable_path'] = os.environ['CHROME']
        b = await p.chromium.launch(**kw)
        fails = 0
        for name, fn in TESTS.items():
            if ONLY and name not in ONLY: continue
            ctx = await b.new_context(viewport={'width': 844, 'height': 390}); errs = []
            await ctx.route('**/three.min.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body=STUB))
            await ctx.route('**/fonts.googleapis.com/**', lambda r: r.fulfill(status=200, content_type='text/css', body=''))
            await ctx.route('http://t.local/**', lambda r: r.fulfill(status=200, content_type='text/html; charset=utf-8', body=html))
            async def page():
                pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.goto('http://t.local/a'); await pg.wait_for_timeout(300); return pg
            pg = await page()
            try:
                ok, info = await (fn(pg, page) if fn.__code__.co_argcount == 2 else fn(pg))
            except Exception as e:
                ok, info = False, 'EXC ' + str(e)[:300]
            if errs: ok = False; info = [info, 'page errors:', errs[:3]]
            fails += not ok
            print(('PASS ' if ok else 'FAIL ') + name, info)
            await ctx.close()
        await b.close()
    print('\n' + ('모두 통과' if not fails else f'{fails}개 실패'))
    sys.exit(1 if fails else 0)

asyncio.run(main())
