"""Writes resources/placements.json: props, lights, anchors, patrol points and hiding places."""
import json, os, random, math
from pathlib import Path
random.seed(1911)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
props, lights, anchors, patrol, hides = [], [], {}, [], []
C = -8.0; S = -12.0

def P(a, x, y, z, r=0, **k): props.append(dict(a=a, p=[round(x,3), round(y,3), round(z,3)], r=r, **k))
def L(k, x, y, z, **kw): lights.append(dict(k=k, p=[x, y, z], **kw))
def A(n, x, y, z, yaw=0): anchors[n] = [x, y, z, yaw]

def marks(room,kind):
    path=Path(ROOT)/"blender_source/environment/markers"/(room+".json")
    return [m for m in json.loads(path.read_text())["markers"] if m["kind"]==kind]

def yaw(m):
    x,_,z=m.get("facing",[0,0,1])
    return round(math.degrees(math.atan2(x,z)),3)

def fixture(room,kind,index,k,model,mount=None,**kw):
    # The authored marker locates the fixture. Snap its contact axis to the GLB skin.
    m=marks(room,kind)[index-1]
    p=m["position"][:]
    f=m.get("facing",[0,-1,0])
    if mount is not None:
        p[max(range(3),key=lambda i:abs(f[i]))]=mount
    L(k,*p,model=model,r=yaw(m),**kw)
    return p

# ---- entrance --------------------------------------------------------------------------------
P("reception_desk", -4.0, 0, -1.2, 90, id="reception")
P("grandfather_clock", 5.1, 0, -5.15, 0, id="longcase")
P("coat_rack", 6.3, 0, 5.1, -120); P("umbrella_stand", -1.9, 0, 5.4)
P("armchair", 5.7, 0, 2.6, -80); P("side_table", 6.2, 0, 3.7, -90); P("armchair", 5.8, 0, 4.6, -110)
P("console_table", -6.6, 0, 3.4, 90); P("flower_stand", -6.4, .029, 5.2, 90)
P("painting_06", -6.943, 1.78, 3.4, 90); P("painting_01", -6.943, 2.1, -2.8, 90); P("painting_05", 6.943, 2.1, 3.6, -90)
P("urn_large", -2.6, 0, -5.0); P("urn_large", 2.6, 0, -5.0)
P("memorial_plaque", 4.65, 1.9, -5.943, 0)
P("mug", -3.8, 1.034, -2.2, 40); P("book_a", -3.8, 1.035, -0.4, 80)
fixture("entrance","chandelier",1,"chandelier","chandelier_large",mount=6.64,essential=True,e=.9)
for i in (1,2,3,4): fixture("entrance","light",i,"sconce","wall_sconce",mount=6 if i<=2 else -6)
A("start", 0, 0, 4.6, 0); A("crane", -1.6, 0, -0.9, 60); A("front_door", 0, 1.2, 5.9); A("clock", 5.1, 1.5, -4.96)
A("reception_top", -3.7, 1.035, -1.2, 90)

# ---- memorial hall ----------------------------------------------------------------------------
for i, z in enumerate([-15.5, -18.0, -20.5, -23.0, -25.5]):
    for x in (-3.1, 3.1):
        P("pew_bench", x + random.uniform(-.06, .06), 0, z, 180 + random.uniform(-2, 2))
for n,i in enumerate((1,3,2,4),1):
    key = f"hall_candle_{n}"
    x,y,z = fixture("hall","candle",i,"candles","candle_cluster",id=key,on=False)
    A(key,x,y+.12,z)
P("mourning_statue", 7.9, .45, -34.5, -30, id="statue"); P("angel_statue", -7.9, 0, -21.5, 80)
P("memorial_mechanism", -9.1, 0, -31.0, 90, id="mechanism")
P("mirror_wall", 9.95, 1.65, -18.0, -90, id="hall_mirror")
P("console_table", 9.6, 0, -23.2, -90); P("wreath_dead", 9.95, 1.65, -23.2, -90)
P("painting_02", -9.95, 1.78, -8.5, 90); P("painting_03", 9.98, 2.2, -14.0, -90); P("painting_04", -9.95, 2.2, -26.8, 90)
P("flower_stand", -8.9, .028, -8.0, 90); P("flower_stand", 8.9, .028, -8.0, -90)
P("prayer_kneeler", -1.49, 0, -34.2, 180); P("urn_large", -4.2, .45, -35.5); P("urn_large", 4.2, .45, -35.5)
P("armchair", -8.9, 0, -14.6, 110)
for i,e in enumerate((.55,.45),1): fixture("hall","chandelier",i,"chandelier","chandelier_large",mount=9.55,e=e)
for i in (1,4,7,10): fixture("hall","light",i,"sconce","wall_sconce",mount=-5.04 if i<=5 else 5.04)
L("moon", -9.5, 9.0, -29.5, yaw=-90, pitch=-48, angle=20, range=20, e=1.3); L("moon", 9.5, 9.0, -11.5, yaw=90, pitch=-48, angle=20, range=20, e=1.0)
A("mechanism", -8.78, 1.2, -31.0, 90); A("hall_mirror", 9.89, 1.6, -18.0, -90); A("hall_far", 0, 0, -34.8); A("statue", 7.9, 1.65, -34.15)

# ---- office -------------------------------------------------------------------------------------
P("office_desk", 11.7, 0, -0.4, -90, id="desk"); P("desk_chair", 12.6, 0, -0.3, -75)
P("computer_terminal", 11.7, .775, .05, -90, id="terminal"); P("telephone_rotary", 11.55, .775, -.95, -90, id="phone")
P("ledger_maintenance", 11.87, .775, -.4, -90, id="maint_ledger"); P("mug", 11.94, .775, -.96, 10)
P("security_monitor", 13.9, .856, 1.6, -90, id="monitors"); P("console_table", 13.9, 0, 1.6, -90)
P("radio_tube", 8.6, .685, 3.1, 180, id="radio"); P("side_table", 8.6, 0, 3.1, 180)
P("key_cabinet", 9.6, 1.65, -3.5, 0); P("storage_cabinet", 8.1, 0, -3.1, 0, id="cabinet"); P("filing_cabinet", 13.9, 0, -2.9, -90); P("filing_cabinet", 13.9, 0, -2.35, -90)
P("wall_clock", 7.4, 2.1, 2.1, 90, id="office_clock")
P("photo_frame_a", 13.9, .856, 1.12, -90); P("photo_frame_b", 13.9, .856, 2.08, -90, id="office_photo"); P("photo_frame_c", 8.1, 1.902, -3.1, 0)
P("intercom_box", 7.4, 1.45, 1.1, 90, id="intercom"); P("wastebasket", 11.0, 0, 1.4); P("space_heater", 10.2, 0, 3.0, 180)
P("coat_rack", 7.9, 0, -1.6, 60); P("book_row", 13.9, 1.342, -2.68, -90, s=.86)
L("lamp", 11.88, .775, -.71, model="desk_lamp", r=-90, id="desk_lamp", essential=True, range=5.5)
L("screen", 11.4, 1.105, .05); fixture("office","chandelier",1,"sconce","chandelier_small",mount=3.35,e=.6)
A("desk", 11.6, 0.95, -0.35, 90); A("desk_paper", 11.49, .777, -.44, 80); A("phone", 11.55, .9, -.95); A("drawer", 11.348, .635, .118)
A("office_photo", 13.85, 1.0, 2.08); A("intercom", 7.6, 1.45, 1.1); A("office_stand", 10.0, 0, 0.3, -90); A("cabinet", 8.1, 1.1, -2.8)

# ---- archive ---------------------------------------------------------------------------------------
for x in (-13.4, -15.9, -18.4):
    for z in (-22.9, -21.5): P("shelf_archive", x, 0, z, 90 if x != -15.9 else -90)
P("shelf_archive_empty", -20.9, 0, -22.9, 90)
P("table_reading", -13.6, 0, -15.9, 90, id="archive_table"); P("desk_chair", -13.5, 0, -17.4, 170)
P("card_catalog", -22.05, 0, -18.4, 90, id="catalog"); P("filing_cabinet", -22.05, 0, -16.6, 90); P("filing_cabinet", -22.05, 0, -16.05, 90)
P("ladder_library", -17.1, 0, -21.4, 90); P("archive_box", -18.8, 0, -15.0, 20); P("archive_box", -18.84, .268, -15.05, 5); P("archive_box", -19.6, 0, -14.8, -10)
P("ledger_register", -13.6, .777, -15.6, 170, id="register"); P("paper_stack", -13.3, .777, -16.5, 30); P("blueprint_roll", -13.9, .777, -16.5, 70)
P("tape_recorder", -13.9, .777, -15.0, 150, id="tape_recorder")
P("crate_wood", -11.3, 0, -23.3, 12)
for i,kw in [(4,dict(essential=True)),(2,dict(e=.55)),(1,dict(e=.4))]:
    fixture("archive","light",i,"cold","lamp_ceiling_archive",mount=3.83,**kw)
A("register", -13.6, 0.9, -15.6, 170); A("catalog", -21.8, 1.1, -18.4); A("files", -21.8, 1.0, -16.3); A("archive_table", -13.32, .777, -16.07, 160)
A("tape", -13.9, 0.85, -15.0); A("archive_back", -20.6, 0, -20.6); A("fallen_box", -17.1, 0.1, -16.6); A("archive_shelf_low", -20.86, .92, -22.9)

# ---- corridor -----------------------------------------------------------------------------------------
for i in range(7):
    fixture("corridor","light",i+1 if i%2 else i+8,"sconce","wall_sconce",id=f"corridor_{i+1}",e=.75,shadow=(i%3==0))
P("wheelchair_old", 11.28, 0, -35.4, 25, id="wheelchair"); P("side_table", 13.04, 0, -25.0, -90); P("photo_frame_c", 13.04, .685, -25.12, -90)
P("mirror_large", 11.8, 0, -49.95, 0, id="corridor_mirror", s=1.0)
A("corridor_end", 12, 0, -47.6); A("corridor_mid", 12, 0, -34); A("corridor_near", 12, 0, -24); A("corridor_start", 12, 0, -10); A("corridor_mirror", 11.8, 1.4, -49.72)
A("corridor_shelf", 13.04, .687, -24.91, -90)

# ---- mourning room ---------------------------------------------------------------------------------------
P("curtain_mourning", 19.22, 0, -18.5, -90, id="drape"); P("coffin_bier", 18.0, 0, -18.5, 90); P("bier_cloth", 18.0, 0, -18.5, 90)
P("prayer_kneeler", 16.6, 0, -18.5, 90); P("armchair", 14.8, 0, -21.2, 40); P("flower_stand", 19.4, .017, -15.6); P("candle_stand_iron", 19.3, 0, -21.4)
P("mirror_large", 14.85, 0, -15.85, 60, id="mourning_mirror"); P("console_table", 17.0, 0, -21.7, 0, id="mourning_table")
fixture("mourning","candle",1,"candles","candle_cluster",e=.7)
fixture("mourning","light",1,"sconce","wall_sconce",mount=-15.05,e=.6)
A("bell_table", 17.0, .856, -21.65, 0); A("mourning_mirror", 15.04, 1.4, -15.74); A("mourning_center", 15.8, 0, -18.5); A("mourning_wall", 17.6, 1.5, -21.97, 0)

# ---- maintenance --------------------------------------------------------------------------------------------
P("boiler_old", 19.1, 0, -29.2, -90); P("fuse_box", 17.3, 1.5, -34, 0, id="fuse_box"); P("toolbox", 14.6, 0, -33.3, 20)
P("crate_wood", 19.3, 0, -33.3, 8); P("crate_wood", 19.28, .514, -33.2, 25, s=0.8); P("bucket_mop", 14.5, 0, -28.5); P("oil_can", 18.0, 0.0, -33.6, id="oil_can_dressing")
P("pipe_valve", 20, 1.2, -32.8, -90, id="valve"); P("shelf_archive_empty", 16.15, 0, -28.6, 180)
fixture("maintenance","light",1,"cold","lamp_ceiling_archive",e=.7,essential=True)
# Secondary bounce from the boiler, the room has only one fixture.
L("sconce",19.5,1.35,-30.5,e=.5)
A("fuse_box", 17.3, 1.5, -33.8, 0); A("oil_can", 16.15, .92, -28.74, 180); A("valve", 19.54, 1.2, -32.8, -90); A("maint_shelf", 15.7, 1.28, -28.74, 180); A("maint_key", 19.28, .925, -33.2)

# ---- main stair ----------------------------------------------------------------------------------------------
for i in (1,3,5):
    for j in (i,i+5): fixture("stair_main","candle",j,"candle","candle_cluster",e=.8,shadow=j==i)

# ---- burial chamber --------------------------------------------------------------------------------------------
# Two iron coronas and four bracket lamps keep the nave readable; they fail with the power of the house.
for i, e in ((1, .8), (3, .6)): fixture("crypt","chandelier",i,"chandelier","chandelier_small",e=e,range=12.0)
for i in (2, 4, 5, 7): fixture("crypt","light",i,"sconce","wall_sconce",e=.8)
crypts = json.loads((Path(ROOT)/"resources/layout.json").read_text())["crypts"]
for k, c in crypts.items():
    if k == "comment": continue
    s = 1 if c["x"] < 0 else -1
    x,y,z = next(m["position"] for m in marks("crypt","tomb") if m["tomb"]==k)
    A("crypt_"+k,x,y+1.35,z,90*s)
    A("crypt_front_"+k,round(x+s,3),y,z,90*s)
for n,i in enumerate((1,16,8,23),1):
    key=f"crypt_candle_{n}"
    x,y,z=fixture("crypt","candle",i,"candles","candle_cluster",id=key,e=.8)
    A(key,x,y+.12,z)
for i in (4,13,11,20,26,30,36):
    fixture("crypt","candle",i,"candle","candle_cluster",e=.8,shadow=i>=25)
P("coffin_bier", 9.6, C, -75.8, 15); P("coffin_oak", 10.2, C, -90.6, 88); P("wreath_dead", 12.4, -7.98, -66.9, -40, rx=-90)
P("stone_rubble_pile", 11.8, -7.94, -91.8, 0); P("offering_bowl", -4.2, -8.017, -60.2); P("urn_large", -3.4, C, -54.4); P("urn_large", 3.4, C, -54.4)
P("bell_frame", 0, C, -88.6, 0, id="great_bell")
A("great_bell", 0, C + 1.2, -88.6); A("crypt_entry", 0, C, -54.6, 0); A("crypt_far", 0, C, -91.6); A("crypt_center", 0, C, -73.5); A("crypt_pillar", -6.1, C, -78.8); A("crypt_east", 11.5, C, -73.9)
A("crypt_north_wall", 0, C + 1.5, -93.0, 0); A("passage_mech", 15.9, C + 1.35, -75.6, -90); A("unnamed_mech", -15.9, C + 1.35, -75.8, 90); A("crypt_door_mech", 1.9, C + 1.2, -53.4, 180)
A("drain", -12.6, C + 0.05, -86.6)

# ---- unnamed chamber -------------------------------------------------------------------------------------------
L("grave", -23.6, C + 2.6, -77.2, id="unnamed_glow", on=False, e=0.8); fixture("unnamed","candle",3,"candle","candle_cluster",e=.7)
A("unnamed_tomb", -20.9, C + 1.0, -74.0); A("unnamed_stand", -18.0, C, -74.0, 90); A("unnamed_wall", -24.2, C + 1.5, -74.0, 90); A("unnamed_corner", -23.4, C, -71.0)

# ---- service stair and passage ------------------------------------------------------------------------------------
for i,h in [(2,.155),(3,-2.363)]:
    fixture("stair_service","light",i,"cold","lamp_ceiling_archive",mount=h,e=.45)
for i in (1,3): fixture("passage","light",i,"cold","lamp_ceiling_archive",mount=-5.2,ms=.6,e=.4)
P("crate_wood", 32.6, C, -54.2, 10); P("bucket_mop", 30.9, C, -57.4); P("crate_wood", 32.65, C, -61.95, 0, id="censer_crate"); P("archive_box", 24.0, C, -72.9, 14)
A("censer", 32.65, C + .514, -61.95, 0); A("passage_corner", 31.9, C, -73.9); A("passage_document", 24.0, C + .27, -72.9, 20); A("passage_end", 17.0, C + 1.35, -72.55, 180); A("passage_mid", 31.9, C, -65.2)

# ---- deep stair and sealed chamber ----------------------------------------------------------------------------------
L("grave", 0, S + 3.0, -100.6, e=0.6, id="deep_glow")
L("grave", 0, S + 5.5, -112.0, e=1.1, range=13.0, id="sealed_glow"); 
for i in range(7):
    key=f"seven_{i+1}"
    x,y,z=fixture("sealed","candle",(i+4)%7+1,"candle","candle_cluster",id=key,on=False,e=.9,shadow=(i%2==0))
    A(key,x,y+.15,z)
A("bier", 0, S + 1.0, -112.0); A("sealed_entry", 0, S, -103.6, 0); A("sealed_far", 0, S, -118.6); A("sealed_stand", 0, S, -109.6, 0)

# ---- patrol ------------------------------------------------------------------------------------------------------------
for x, y, z in [(0,0,-3.5),(5.0,0,1.0),(-5.6,0,1.8),(0,0,-10),(-7.8,0,-17.5),(7.8,0,-13.5),(7.8,0,-29.5),(-7.8,0,-28.5),(0,0,-29.8),
                (-12.0,0,-19.4),(-17.2,0,-17.2),(-21.0,0,-20.4),(12,0,-10.2),(12,0,-19.5),(12,0,-27),(12,0,-33.5),(12,0,-41),(12,0,-47.8),
                (15.6,0,-18.4),(16.2,0,-31.4),(0,C,-55.6),(-9,C,-58),(9,C,-58),(-13,C,-71),(13,C,-71),(0,C,-66),(0,C,-79.5),(-9,C,-80),(9,C,-80),(-12.8,C,-90),(8.4,C,-84.5),
                (-3.8,C,-91),(31.9,C,-49.6),(31.9,C,-64),(31.9,C,-73.6),(22,C,-73.9),(-18.0,C,-76.6),(0,S,-103.4),(-6,S,-110),(6,S,-110)]:
    patrol.append([x, y, z])
for name,i in [("corridor",1),("mourning",1),("archive",1),("hall",2),("crypt",2),("crypt",1),("passage",1)]:
    m=marks(name,"hide")[i-1]
    hides.append(dict(p=[20.55,.3,-18.0] if name=='mourning' else m['position'],yaw=yaw(m)+180))

out = dict(props=props, lights=lights, anchors=anchors, patrol=patrol, hides=hides)
(Path(ROOT)/"resources/placements.json").write_text(json.dumps(out, indent=1))
print(len(props), "props", len(lights), "lights", len(anchors), "anchors")
