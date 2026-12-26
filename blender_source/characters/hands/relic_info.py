"""Content of hands_manifest.json: what scripts/player/player_hands.gd reads, plus notes for tuning."""
import math, numpy as np
NOTE = dict(bell_ring='second, softer strike at 0.80 s', seal_press='plate is flat against the door from 0.52 to 1.18 s', censer_swing='outer point of the first swing', lantern_lift='held high from 0.80 to 1.75 s',
            ledger_write='pen is in the hand from 0.47 to 3.27 s', door_push='palm meets the door', pickup='fingers close', use_generic='index finger meets the button or keyhole', lever_pull='lever fully down', ledger_open='right hand reaches the page')
def euler_yxz(R):
    """Godot Node3D.rotation_degrees (order YXZ) of a rotation matrix"""
    x = math.asin(np.clip(-R[1, 2], -1, 1)); y = math.atan2(R[0, 2], R[2, 2]); z = math.atan2(R[1, 0], R[1, 1]); return [round(math.degrees(a), 4) for a in (x, y, z)]
def att(h):
    T = h['T']; return dict(bone='attach_' + h['side'], position=[round(float(a), 5) for a in T[:3, 3]], rotation_degrees=euler_yxz(T[:3, :3]))
def manifest(TL, HOLDS, m2l, C):
    an = {}
    for n, a in TL.items():
        an[n] = dict(length=round((a['n'] - 1) / 30, 4), loop=a['loop'], hands={'r': 'right', 'l': 'left'}.get(a['hands'], 'both'), key_time=round(float(a['key'] or 0), 3))
        if n in NOTE: an[n]['note'] = NOTE[n]
    at = {h['relic']: att(h) for k, h in HOLDS.items() if h.get('relic')}; at['small_object'] = dict(att(HOLDS['inspect']), note='any object of about 5 cm centred on its origin, with inspect_hold')
    G = C @ HOLDS['document']['world'] @ np.linalg.inv(C); return dict(version=1, fps=30, space='Godot axes, metres; put hands.glb at the camera origin, camera looks along -Z', animations=an, attachments=at,
        document=dict(note='page of 21 x 28 cm for read_hold, placed relative to the camera (front = +Z)', position=[round(float(a), 5) for a in G[:3, 3]], rotation_degrees=euler_yxz(G[:3, :3])), materials=dict(hands='hands_albedo/normal/orm', hands_sleeve='hands_sleeve_albedo/normal/orm'))
