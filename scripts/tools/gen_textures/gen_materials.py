"""python gen_materials.py   writes resources/materials/<slot>.tres. All tuning of the materials lives in this table."""
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.environ.get("MAT_OUT", os.path.join(ROOT, "resources", "materials"))
MAT, ENV, CHR = ("res://assets/textures/%s/" % s for s in ("materials", "environment", "characters"))


class Raw(str):
    pass


def C(h, a=1.0):
    h = h.lstrip("#")
    return Raw("Color(%.4g, %.4g, %.4g, %.4g)" % (*[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], a))


def V2(x, y):
    return Raw("Vector2(%g, %g)" % (x, y))


def fmt(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def write(name, typ, props, tex, shader=None):
    ext, body = [], []
    n = 1
    if shader:
        ext.append('[ext_resource type="Shader" path="res://shaders/%s.gdshader" id="1"]' % shader)
        body += ["render_priority = %d" % props.pop("render_priority", 0), 'shader = ExtResource("1")']
        n = 2
    pre = "shader_parameter/" if shader else ""
    for k, p in tex.items():
        ext.append('[ext_resource type="Texture2D" path="%s" id="%d"]' % (p, n))
        body.append('%s%s = ExtResource("%d")' % (pre, k, n))
        n += 1
    body += ["%s%s = %s" % (pre, k, fmt(v)) for k, v in props.items()]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name + ".tres"), "w", newline="\n") as f:
        f.write('[gd_resource type="%s" load_steps=%d format=3]\n\n' % (typ, n) + "\n".join(ext) + "\n\n[resource]\n" + "\n".join(body) + "\n")


HEIGHT = {"stone_wall", "stone_floor", "concrete_damp", "slate_ancient", "marble_dark_floor", "plaster_aged", "tile_checker", "wood_floor", "timber_rot",
          "wallpaper_damask"}


def surf(name, shader="surface_master", detail=None, tex=None, **k):
    s = tex or name
    t = {"tex_albedo": MAT + s + "_albedo.png", "tex_normal": MAT + s + "_normal.png", "tex_orm": MAT + s + "_orm.png", "tex_macro": MAT + "_macro_noise.png"}
    if s in HEIGHT:
        t["tex_height"] = MAT + s + "_height.png"
    if detail:
        t["tex_detail_normal"] = MAT + "_detail_%s_normal.png" % detail[0]
        k["detail_scale"], k["detail_strength"] = detail[1], detail[2]
    write(name, "ShaderMaterial", k, t, shader)


ROWS = lambda n: dict(detile_mode=1, detile_cells=V2(1, n), detile_segments=True)
COLS = lambda n: dict(detile_mode=2, detile_cells=V2(n, 1))
BLEND = dict(detile_mode=4)
PROP = dict(macro_local=True, macro_scale=0.45)

# ---- architecture (world-space macro variation)
surf("stone_wall", "wet_stone", ("mineral", 9.0, .35), **ROWS(5), macro_albedo=.34, macro_roughness=.06, specular_level=.35, wear_color=C("#9c9480"), wear_strength=.5, wear_roughness=.85, dust_amount=.35,
     ao_light_affect=.45, drip_rate=.5)
surf("stone_floor", "wet_stone", ("mineral", 9.0, .22), **ROWS(3), macro_albedo=.30, macro_roughness=.09, specular_level=.42, wear_color=C("#8f8674"), wear_strength=.5, wear_roughness=.55, dust_amount=.28,
     puddle_amount=.25, ao_light_affect=.45)
surf("slate_ancient", "wet_stone", ("mineral", 11.0, .30), **ROWS(4), macro_albedo=.28, macro_roughness=.08, specular_level=.45, wear_color=C("#6e716e"), wear_strength=.5, wear_roughness=.6, dust_amount=.45,
     puddle_amount=.10, dust_color=C("#585349"), ao_light_affect=.45)
surf("concrete_damp", "wet_stone", ("mineral", 8.0, .28), **BLEND, stain_amount=.8, stain_color=C("#8b887b"), macro_albedo=.30, macro_roughness=.10, specular_level=.38, wear_color=C("#a19c90"), wear_strength=.5, wear_roughness=.9, dust_amount=.3,
     puddle_amount=.35, film_strength=.8)
surf("stone_carved", "surface_master", ("mineral", 10.0, .35), **BLEND, stain_amount=.35, stain_color=C("#8d8268"), macro_albedo=.30, macro_roughness=.05, specular_level=.34, wear_color=C("#b8ae99"), wear_strength=.5, wear_roughness=.8, dust_amount=.55)
surf("engraving_dark", "surface_master", ("mineral", 10.0, .3), macro_albedo=.1, specular_level=.3, wear_strength=.25, dust_amount=.3)
surf("marble_dark_floor", "surface_master", None, detile_mode=3, detile_flip=True, detile_cells=V2(2, 2), macro_albedo=.16, macro_roughness=.10, specular_level=.55, wear_color=C("#5c625b"), wear_roughness=.5,
     dust_amount=.18, dirt_strength=.6, puddle_amount=.0, porosity=.2, cell_tone_variation=.10, ao_light_affect=.2)
surf("marble_white", "aged_marble", None, macro_albedo=.30, macro_roughness=.07, specular_level=.5, wear_color=C("#bcb5a4"), wear_roughness=.6, dust_amount=.45, sss_strength=.12, polish_loss=.45,
     porosity=.35, tint=C("#e6e2d8"))
surf("tile_checker", "surface_master", None, detile_mode=3, detile_cells=V2(10, 10), detile_keep_parity=True, detile_flip=True, macro_albedo=.26, macro_roughness=.09, specular_level=.5, dust_amount=.22,
     wear_color=C("#8c7f69"), porosity=.3, cell_tone_variation=.06, tint=C("#e4ded2"))
surf("plaster_aged", "surface_master", ("mineral", 8.0, .18), **BLEND, stain_amount=.75, stain_color=C("#b89c72"), macro_albedo=.36, macro_roughness=.05, specular_level=.3, wear_color=C("#a99f8b"), wear_roughness=.9, dust_amount=.35, porosity=.8)
surf("wallpaper_damask", "surface_master", ("weave", 14.0, .06), detile_mode=2, detile_cells=V2(4, 1), detile_quantum=0.3333333, macro_albedo=.34, macro_roughness=.05, specular_level=.28,
     wear_color=C("#978a70"), wear_roughness=.9, dust_amount=.3)
surf("wood_floor", "surface_master", ("fibre", 6.0, .22), **COLS(16), detile_segments=True, macro_albedo=.30, macro_roughness=.08, specular_level=.42, dust_amount=0.17, wear_color=C("#8b7355"), wear_roughness=.65,
     cell_tone_variation=.08, ao_light_affect=.4)
surf("wood_panel", "surface_master", ("fibre", 6.0, .16), **COLS(4), macro_albedo=.22, macro_roughness=.07, specular_level=.5, dust_amount=0.25, wear_color=C("#6b4c33"), wear_roughness=.5,
     cell_tone_variation=.04)
surf("timber_rot", "surface_master", ("fibre", 6.0, .30), macro_albedo=.35, macro_roughness=.05, specular_level=.3, dust_amount=0.2, wear_color=C("#6e6350"), wear_roughness=.9, ao_light_affect=.5)
surf("carpet_runner", "fabric", None, uv_scale=2.0, macro_albedo=.34, macro_roughness=.0, sheen_color=C("#8a6a5a"), sheen_strength=.22, sheen_roughness=.5, wrap=.35, dust_amount=0.15,
     dirt_strength=.8, specular_level=.1, ao_light_affect=.4)

# ---- props (object-space macro variation)
surf("wood_oak", "surface_master", ("fibre", 6.0, .16), **COLS(8), **PROP, macro_albedo=.20, macro_roughness=.07, specular_level=.48, dust_amount=0.2, wear_color=C("#7d5a39"), wear_roughness=.55,
     tint=C("#d6cabb"), saturation=.86, cell_tone_variation=.03)
surf("brass_aged", "surface_master", ("fibre", 4.0, .05), uv_scale=4.0, **PROP, macro_albedo=.34, macro_roughness=.10, specular_level=.5, dust_amount=0.15, wear_color=C("#c8a463"), wear_roughness=.26,
     wear_metallic=1.0, wear_strength=.75, dirt_color=C("#1d150c"), tint=C("#cdbfa6"), saturation=.9)
surf("iron_black", "surface_master", ("mineral", 5.0, .10), uv_scale=4.0, **PROP, macro_albedo=.25, macro_roughness=.10, specular_level=.5, dust_amount=0.17, wear_color=C("#55514b"), wear_roughness=.42,
     wear_metallic=.95, wear_strength=.8, dirt_color=C("#3a2418"))
surf("iron_rust", "surface_master", ("mineral", 5.0, .30), uv_scale=4.0, **PROP, macro_albedo=.30, macro_roughness=.05, specular_level=.35, dust_amount=0.12, wear_color=C("#4c4540"), wear_roughness=.55,
     wear_metallic=.6, wear_strength=.55, dirt_color=C("#28150c"))
surf("gold_leaf", "surface_master", None, uv_scale=4.0, **PROP, macro_albedo=.34, macro_roughness=.09, specular_level=.5, dust_amount=0.25, wear_color=C("#6b3424"), wear_roughness=.7, wear_metallic=0.0,
     wear_strength=.65, dirt_color=C("#241a0d"), tint=C("#d2c4a8"), saturation=.88)
surf("metal_painted", "surface_master", None, uv_scale=4.0, **PROP, macro_albedo=.22, macro_roughness=.06, specular_level=.48, dust_amount=0.17, wear_color=C("#5b544b"), wear_roughness=.5, wear_metallic=.7,
     wear_strength=.7)
surf("velvet_black", "fabric", None, uv_scale=4.0, **PROP, macro_albedo=.20, macro_roughness=.0, sheen_color=C("#7d7682"), sheen_strength=.65, sheen_roughness=.28, wrap=.15, dust_amount=0.14,
     specular_level=.1, wear_strength=.35, wear_color=C("#3a3634"), wear_roughness=.95)
surf("book_cloth", "fabric", None, uv_scale=8.0, **PROP, macro_albedo=.28, sheen_color=C("#7a675a"), sheen_strength=.16, sheen_roughness=.5, wrap=.2, dust_amount=0.15, specular_level=.4,
     wear_color=C("#7d6b56"), wear_roughness=.9)
surf("rope", "fabric", None, uv_scale=8.0, **PROP, macro_albedo=.25, sheen_color=C("#8c7a5c"), sheen_strength=.12, sheen_roughness=.6, wrap=.25, dust_amount=0.1, specular_level=.1, ao_light_affect=.5)
surf("leather_old", "surface_master", None, uv_scale=4.0, **PROP, macro_albedo=.24, macro_roughness=.10, specular_level=.45, dust_amount=0.17, wear_color=C("#7a5539"), wear_roughness=.62, wear_strength=.65)
surf("paper_old", "surface_master", ("mineral", 3.0, .06), uv_scale=4.0, **PROP, macro_albedo=.25, macro_roughness=.02, specular_level=.25, dust_amount=0.06, wear_color=C("#94794c"), wear_roughness=.95,
     dirt_color=C("#3b2c18"), porosity=.9)
surf("wax", "aged_marble", None, uv_scale=8.0, **PROP, macro_albedo=.15, macro_roughness=.05, specular_level=.42, dust_amount=0.12, sss_strength=.45, sss_tint=C("#f2cf94"), polish_loss=.2,
     porosity=0.0, wear_strength=.2, wear_color=C("#d8c79c"), dirt_strength=.55)
surf("ceramic", "aged_marble", None, uv_scale=4.0, **PROP, macro_albedo=.14, macro_roughness=.03, specular_level=.55, dust_amount=0.17, sss_strength=.05, polish_loss=.1, porosity=.1,
     wear_color=C("#93806a"), wear_roughness=.8, wear_strength=.5, tint=C("#e6e2d8"))

# ---- glass and light
write("glass_clear", "StandardMaterial3D", dict(transparency=1, blend_mode=0, albedo_color=Raw("Color(0.75, 0.78, 0.74, 1)"), roughness=1.0, roughness_texture_channel=1, metallic_specular=.6,
      uv1_scale=Raw("Vector3(4, 4, 4)")), {"albedo_texture": MAT + "glass_clear_albedo.png", "roughness_texture": MAT + "glass_clear_orm.png"})
write("glass_frosted", "ShaderMaterial", dict(uv_scale=4.0), {"tex_albedo": MAT + "glass_frosted_albedo.png", "tex_normal": MAT + "glass_frosted_normal.png", "tex_orm": MAT + "glass_frosted_orm.png"}, "glass_frosted")
write("glass_stained", "ShaderMaterial", dict(transmission=1.0), {"tex_albedo_alpha": ENV + "glass_stained.png", "tex_normal": ENV + "glass_stained_normal.png", "tex_orm": ENV + "glass_stained_orm.png"}, "glass_stained")
write("bulb_warm", "StandardMaterial3D", dict(albedo_color=Raw("Color(0.9, 0.75, 0.5, 1)"), roughness=.25, emission_enabled=True, emission=Raw("Color(1, 0.62, 0.27, 1)"), emission_energy_multiplier=3.0), {})
write("flame", "ShaderMaterial", dict(energy=3.2, render_priority=2), {"tex_ramp": ENV + "candle_flame_ramp.png"}, "candle_flame")

# ---- unique pictures
for i in range(1, 7):
    p = ENV + "painting_%02d" % i
    write("painting_%02d" % i, "ORMMaterial3D", dict(normal_enabled=True, normal_scale=.8, metallic_specular=.45), {"albedo_texture": p + ".png", "orm_texture": p + "_orm.png", "normal_texture": p + "_normal.png"})
write("photo_old", "ORMMaterial3D", dict(normal_enabled=True, normal_scale=.8, metallic_specular=.5, cull_mode=2),
      {"albedo_texture": ENV + "photo_old.png", "orm_texture": ENV + "photo_old_orm.png", "normal_texture": ENV + "photo_old_normal.png"})
write("screen_crt", "ORMMaterial3D", dict(albedo_color=Raw("Color(0.05, 0.06, 0.055, 1)"), emission_enabled=True, emission=Raw("Color(0, 0, 0, 1)"), emission_energy_multiplier=1.3, emission_operator=0, metallic_specular=.6),
      {"emission_texture": ENV + "screen_crt.png", "orm_texture": ENV + "screen_crt_orm.png"})

# ---- characters (textures by the Ghost and the Relics & Hands agents)
det = {"tex_detail_normal": MAT + "_detail_mineral_normal.png"}
for s in ("face", "skin"):
    t = {"tex_" + k: CHR + "mourner_%s_%s.png" % (s, k) for k in ("albedo", "normal", "orm", "sss")}
    write("mourner_" + s, "ShaderMaterial", dict(sss_strength=.45, wax=.35), {**t, **det}, "ghost_skin")
write("mourner_dress", "ShaderMaterial", {}, {**{"tex_" + k: CHR + "mourner_dress_%s.png" % k for k in ("albedo", "normal", "orm")}, "tex_detail_normal": MAT + "_detail_weave_normal.png"}, "ghost_cloth")
write("mourner_veil", "ShaderMaterial", {}, {"tex_albedo_alpha": CHR + "mourner_veil_albedo_alpha.png", "tex_normal": CHR + "mourner_veil_normal.png"}, "veil")
write("mourner_hair", "ShaderMaterial", {}, {"tex_albedo_alpha": CHR + "mourner_hair_albedo_alpha.png", "tex_normal": CHR + "mourner_hair_normal.png"}, "ghost_hair")
write("mourner_eye", "ShaderMaterial", {}, {"tex_albedo": CHR + "mourner_eye_albedo.png"}, "ghost_eye")
write("mourner_teeth", "ShaderMaterial", dict(sss_strength=.25, specular_level=.5, roughness_scale=.38, wax=.2, tint=C("#d8d0bd"), distort_amount=0.0, detail_strength=.05),
      {"tex_albedo": CHR + "mourner_teeth_albedo.png", **det}, "ghost_skin")
write("hands", "ORMMaterial3D", dict(normal_enabled=True, normal_scale=1.0, metallic_specular=.42, subsurf_scatter_enabled=True, subsurf_scatter_strength=.28, subsurf_scatter_skin_mode=True),
      {"albedo_texture": CHR + "hands_albedo.png", "orm_texture": CHR + "hands_orm.png", "normal_texture": CHR + "hands_normal.png"})
write("hands_sleeve", "ShaderMaterial", dict(sheen_color=C("#6d675f"), sheen_strength=.25, sheen_roughness=.45, wrap=.2, macro_albedo=0.0, macro_roughness=0.0, dirt_strength=.5, detail_scale=10.0, detail_strength=.25,
      specular_level=.2), {**{"tex_" + k: CHR + "hands_sleeve_%s.png" % k for k in ("albedo", "normal", "orm")}, "tex_macro": MAT + "_macro_noise.png",
      "tex_detail_normal": MAT + "_detail_weave_normal.png"}, "fabric")
print(len(os.listdir(OUT)), "files in", OUT)
