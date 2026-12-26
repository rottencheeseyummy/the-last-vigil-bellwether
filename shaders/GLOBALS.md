# Global shader parameters

Register these before loading any material: a spatial shader that names an unregistered global does not compile.
The names and types are fixed, the defaults are what the shaders were tuned with.

| Name | Type | Default | Written by | Meaning |
|---|---|---|---|---|
| `reveal_position` | vec3 | (0, -1000, 0) | censer | centre of the censer smoke, world space |
| `reveal_radius` | float | 0.0 | censer | radius in metres, 0 = channel off |
| `reveal_strength` | float | 0.0 | censer | 0..1 |
| `reveal_light_position` | vec3 | (0, -1000, 0) | lantern | lantern flame, world space |
| `reveal_light_radius` | float | 0.0 | lantern | metres, 0 = channel off |
| `reveal_light_strength` | float | 0.0 | lantern | 0..1 |
| `moon_strength` | float | 0.6 | weather / night | light behind the stained glass, 0..3 |
| `moon_color` | color | (0.62, 0.74, 0.92, 1) | weather / night | |
| `lightning_strength` | float | 0.0 | weather | 0..6 during a flash; `reduce_flashing` scales it down in the shader |
| `reduce_flashing` | float | 0.0 | settings | 0 or 1 (fractions work): calms flames, lightning, grain, edge distortion |
| `global_wetness` | float | 0.0 | night events | 0..1, lower limit of wetness for every material of the surface family |

## Block for `project.godot`

```ini
[shader_globals]

reveal_position={
"type": "vec3",
"value": Vector3(0, -1000, 0)
}
reveal_radius={
"type": "float",
"value": 0.0
}
reveal_strength={
"type": "float",
"value": 0.0
}
reveal_light_position={
"type": "vec3",
"value": Vector3(0, -1000, 0)
}
reveal_light_radius={
"type": "float",
"value": 0.0
}
reveal_light_strength={
"type": "float",
"value": 0.0
}
moon_strength={
"type": "float",
"value": 0.6
}
moon_color={
"type": "color",
"value": Color(0.62, 0.74, 0.92, 1)
}
lightning_strength={
"type": "float",
"value": 0.0
}
reduce_flashing={
"type": "float",
"value": 0.0
}
global_wetness={
"type": "float",
"value": 0.0
}
```

At runtime: `RenderingServer.global_shader_parameter_set("lightning_strength", 4.0)`.

`dread`, `wave` and `reduce_flashing` of `screen_post.gdshader` are ordinary uniforms of that one material (set by `game_hud.gd`), not globals.
`dissolve` of the `ghost_*` and `veil` shaders is an ordinary uniform too: 0 = whole, 1 = gone.
