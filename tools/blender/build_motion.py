"""동작 자료(Universal Animation Library 1·2, CC0)를 게임 뼈대의 회전값으로 옮겨 models/motion.json으로 저장한다.

실행: blender -b --factory-startup -P tools/blender/build_motion.py -- <UAL1.glb> <UAL2.glb> <출력폴더>
각 동작은 n프레임(초당 20), 뼈마다 쿼터니언을 정수(×127)로 줄여 base64로 담는다. h는 골반 높이 변화(m)다.
"""
import bpy, sys, os, json, base64, math
import numpy as np
from mathutils import Matrix, Quaternion, Vector
A = sys.argv[sys.argv.index('--') + 1:]
B = ['hips', 'spine', 'chest', 'neck', 'head', 'lArm', 'lFore', 'lHand', 'rArm', 'rFore', 'rHand', 'lThigh', 'lShin', 'lFoot', 'rThigh', 'rShin', 'rFoot']
PAR = dict(hips=None, spine='hips', chest='spine', neck='chest', head='neck', lArm='chest', lFore='lArm', lHand='lFore', rArm='chest', rFore='rArm', rHand='rFore', lThigh='hips', lShin='lThigh', lFoot='lShin', rThigh='hips', rShin='rThigh', rFoot='rShin')
M1 = dict(hips='DEF-hips', spine='DEF-spine.001', chest='DEF-spine.003', neck='DEF-neck', head='DEF-head', lArm='DEF-upper_arm.L', lFore='DEF-forearm.L', lHand='DEF-hand.L', lThigh='DEF-thigh.L', lShin='DEF-shin.L', lFoot='DEF-foot.L')
M2 = dict(hips='pelvis', spine='spine_01', chest='spine_03', neck='neck_01', head='Head', lArm='upperarm_l', lFore='lowerarm_l', lHand='hand_l', lThigh='thigh_l', lShin='calf_l', lFoot='foot_l')
for M in (M1, M2):
    for k in [k for k in M if k[0] == 'l']: M['r' + k[1:]] = M[k][:-1] + ('R' if M[k][-1] == 'L' else 'r')
WANT = [dict(idle='Idle_Loop', talk='Idle_Talking_Loop', walk='Walk_Loop', walkf='Walk_Formal_Loop', jog='Jog_Fwd_Loop', sprint='Sprint_Loop', jump='Jump_Start', air='Jump_Loop', land='Jump_Land', hitc='Hit_Chest', hith='Hit_Head', death='Death01', jab='Punch_Jab', cross='Punch_Cross', swidle='Sword_Idle', swatk='Sword_Attack', push='Push_Loop', roll='Roll', crouch='Crouch_Idle_Loop'),
        dict(phone='Idle_TalkingPhone_Loop', fold='Idle_FoldArms_Loop', knock='Hit_Knockback', hook='Melee_Hook', throw='OverhandThrow', shield='Idle_Shield_Loop', shieldhit='Shield_OneShot', block='Sword_Block', dash='Sword_Dash_RM', swa='Sword_Regular_A', swb='Sword_Regular_B', swc='Sword_Regular_C', zwalk='Zombie_Walk_Fwd_Loop', zidle='Zombie_Idle_Loop', zscr='Zombie_Scratch', chop='TreeChopping_Loop', carry='Walk_Carry_Loop', chest='Chest_Open')]
C = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))                       # Blender(z 위, -y 앞) -> 게임(y 위, z 앞)
out = {'b': B, 'fps': 20, 'c': {}}
for f, M, W in zip(A[:2], (M1, M2), WANT):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); S = bpy.context.scene; ad = arm.animation_data or arm.animation_data_create()
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    RW = arm.matrix_world.to_3x3().normalized()
    rest = {k: RW @ arm.data.bones[n].matrix_local.to_3x3().normalized() for k, n in M.items()}
    hd = {k: arm.matrix_world @ arm.data.bones[n].head_local for k, n in M.items()}
    # 게임의 쉬는 자세(팔다리가 곧게 아래)에서 자료의 기본 자세로 가는 회전
    AL = {}
    for k in B:
        c = {'lArm': 'lFore', 'lFore': 'lHand', 'rArm': 'rFore', 'rFore': 'rHand', 'lThigh': 'lShin', 'lShin': 'lFoot', 'rThigh': 'rShin', 'rShin': 'rFoot'}.get(k)
        if c: AL[k] = Vector((0, 0, -1)).rotation_difference(hd[c] - hd[k]).to_matrix()
        else: AL[k] = Matrix.Identity(3)
    for n in 'lr': AL[n + 'Hand'] = AL[n + 'Fore']
    leg = (hd['lThigh'] - hd['lShin']).length + (hd['lShin'] - hd['lFoot']).length; H0 = hd['hips'].z
    for key, an in W.items():
        act = bpy.data.actions.get(an) or next((a for a in bpy.data.actions if a.name.startswith(an)), None)
        if not act: print('MISS', an); continue
        ad.action = act
        try: ad.action_slot = act.slots[0]
        except Exception: pass
        a, b = act.frame_range; dur = (b - a) / S.render.fps; n = max(2, int(round(dur * 20)) + 1); Q = np.zeros((n, len(B), 4)); hh = []
        for i in range(n):
            fr = a + (b - a) * i / (n - 1); S.frame_set(int(fr), subframe=fr - int(fr)); W_ = {}
            for k in B: W_[k] = C @ (RW @ arm.pose.bones[M[k]].matrix.to_3x3().normalized() @ rest[k].inverted() @ AL[k]) @ C.inverted()
            for j, k in enumerate(B):
                L = W_[PAR[k]].inverted() @ W_[k] if PAR[k] else W_[k]; q = L.to_quaternion()
                if i and q.dot(Quaternion(Q[i - 1, j][[3, 0, 1, 2]])) < 0: q.negate()
                Q[i, j] = (q.x, q.y, q.z, q.w)
            hh.append(round(((arm.matrix_world @ arm.pose.bones[M['hips']].head).z - H0) * .8 / leg, 3))
        out['c'][key] = dict(n=n, d=round(dur, 3), h=hh, q=base64.b64encode(np.clip(np.round(Q * 127), -127, 127).astype(np.int8).tobytes()).decode()); print('CLIP', key, n, round(dur, 2), min(hh), max(hh))
p = os.path.join(A[2], 'motion.json'); json.dump(out, open(p, 'w'), separators=(',', ':')); print('SIZE', os.path.getsize(p))
