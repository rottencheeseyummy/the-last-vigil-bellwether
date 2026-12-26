# Audio credits

Every sound in `assets/audio/` is **original procedural synthesis** made for THE LAST VIGIL.
It was computed by the Python programs in `scripts/tools/gen_audio/` (numpy and scipy) and encoded to
Ogg Vorbis with ffmpeg / libvorbis.

- No recordings, sample libraries, impulse responses, downloads or third-party music were used.
- There are no voice actors and no voice cloning. The "voices" are a formant synthesiser speaking random
  syllables; they carry no words in any language. The game's dialogue is conveyed by subtitles.
- Room reverberation inside the files comes from computed impulse responses (image sources plus shaped noise).
- The music, including the seven-note tolling motif, was composed for this game as code in `gen_music.py`.
- The generators and the score were written by an AI system (Claude, by Anthropic). They were checked by
  numerical analysis and spectrograms, **not by listening**.

Published techniques used: modal synthesis, digital waveguide bowed strings with a friction curve, source-filter
speech synthesis, Poisson granular textures, Minnaert bubble resonance, N-wave thunder superposition,
ITU-R BS.1770 loudness measurement.

## Rebuilding

    cd scripts/tools/gen_audio
    python build.py                      # everything, two processes (roughly half an hour, mostly music)
    python build.py --only door_ step_   # a subset, matched by name
    python write_credits.py              # this file
    python verify.py                     # numerical checks
    python audit_names.py                # names used by the game against the files

Each file is seeded by its own path, so results are repeatable and files can be rebuilt one at a time.
`assets/audio/index.json` lists path, duration, loop flag, category and loudness for every file.


## ambience

| File | Generator | Length | Loop | How it is made |
|---|---|---|---|---|
| `amb_archive.ogg` | `gen_ambience.py` / `amb_archive` | 76.0 s | yes | Duct rumble, 60 Hz mains harmonics, paper and shelf settling |
| `amb_clock_tick.ogg` | `gen_ambience.py` / `amb_clock_tick` | 60.0 s | yes | Longcase clock: anchor escapement impacts in a wooden case, 60 beats a minute |
| `amb_corridor.ogg` | `gen_ambience.py` / `amb_corridor` | 80.0 s | yes | Tube-resonant air (comb of a 3 m wide passage), faint far door movement |
| `amb_crypt.ogg` | `gen_ambience.py` / `amb_crypt` | 90.0 s | yes | Low stone modes, damp air, water drops through a modelled vault |
| `amb_drip.ogg` | `gen_ambience.py` / `amb_drip` | 46.0 s | yes | Bubble-resonance water drops into a shallow pool, stone vault reflections |
| `amb_drone_high.ogg` | `gen_ambience.py` / `amb_drone_high` | 60.0 s | yes | Threat layer: sul ponticello violin cluster, bowed bell edges, glass |
| `amb_drone_low.ogg` | `gen_ambience.py` / `amb_drone_low` | 60.0 s | yes | Threat layer: bowed double basses a quarter-tone apart, sub beating, iron groan |
| `amb_electrical_hum.ogg` | `gen_ambience.py` / `amb_electrical_hum` | 40.0 s | yes | Transformer: magnetostriction harmonics of 120 Hz, loose lamination buzz |
| `amb_entrance.ogg` | `gen_ambience.py` / `amb_entrance` | 72.0 s | yes | Shaped air, rain filtered through doors, door-gap wind resonance, loose glass |
| `amb_fire_small.ogg` | `gen_ambience.py` / `amb_fire_small` | 44.0 s | yes | Turbulent flame flutter, wick hiss, Poisson crackle with resin snaps |
| `amb_hall.ogg` | `gen_ambience.py` / `amb_hall` | 90.0 s | yes | Large-room mode noise, slow air, far crystal lustres, timber settling |
| `amb_office.ogg` | `gen_ambience.py` / `amb_office` | 68.0 s | yes | Small-room tone, rain on a window pane, steam radiator ticks and hiss |
| `amb_rain_exterior.ogg` | `gen_ambience.py` / `amb_rain_exterior` | 84.0 s | yes | Granular rain (hiss, near drops, puddle bubbles), gutter, downspout, gusts in bare trees |
| `amb_rain_muffled.ogg` | `gen_ambience.py` / `amb_rain_muffled` | 76.0 s | yes | The same rain model heard through slate, timber and plaster |
| `amb_sealed.ogg` | `gen_ambience.py` / `amb_sealed` | 84.0 s | yes | Pressurised near-silence: beating sub partials, breathing air column, bowed stone tone |
| `amb_stairs.ogg` | `gen_ambience.py` / `amb_stairs` | 78.0 s | yes | Vertical shaft resonance: organ-pipe wind modes, drips, settling iron |
| `amb_voices_distant.ogg` | `gen_ambience.py` / `amb_voices_distant` | 75.0 s | yes | Eight formant-synthesised murmurers and one keening voice behind stone |
| `oneshot_creak_1.ogg` | `gen_ambience.py` / `oneshot_creak` | 2.6 s |  | Stick-slip friction exciting timber modes, heard in a large house |
| `oneshot_creak_2.ogg` | `gen_ambience.py` / `oneshot_creak` | 2.4 s |  | Stick-slip friction exciting timber modes, heard in a large house |
| `oneshot_creak_3.ogg` | `gen_ambience.py` / `oneshot_creak` | 2.9 s |  | Stick-slip friction exciting timber modes, heard in a large house |
| `oneshot_creak_4.ogg` | `gen_ambience.py` / `oneshot_creak` | 3.3 s |  | Stick-slip friction exciting timber modes, heard in a large house |
| `oneshot_creak_5.ogg` | `gen_ambience.py` / `oneshot_creak` | 3.1 s |  | Stick-slip friction exciting timber modes, heard in a large house |
| `oneshot_creak_6.ogg` | `gen_ambience.py` / `oneshot_creak` | 2.2 s |  | Stick-slip friction exciting timber modes, heard in a large house |
| `oneshot_metal_distant_1.ogg` | `gen_ambience.py` / `oneshot_metal_distant` | 8.0 s |  | Large iron parts moved far away: modal impact, slide and long vault tail |
| `oneshot_metal_distant_2.ogg` | `gen_ambience.py` / `oneshot_metal_distant` | 7.5 s |  | Large iron parts moved far away: modal impact, slide and long vault tail |
| `oneshot_metal_distant_3.ogg` | `gen_ambience.py` / `oneshot_metal_distant` | 7.8 s |  | Large iron parts moved far away: modal impact, slide and long vault tail |
| `oneshot_metal_distant_4.ogg` | `gen_ambience.py` / `oneshot_metal_distant` | 7.3 s |  | Large iron parts moved far away: modal impact, slide and long vault tail |
| `oneshot_pipe_1.ogg` | `gen_ambience.py` / `oneshot_pipe` | 1.5 s |  | Water hammer and thermal ticks in long iron pipe (bar modes, dispersed echoes) |
| `oneshot_pipe_2.ogg` | `gen_ambience.py` / `oneshot_pipe` | 2.1 s |  | Water hammer and thermal ticks in long iron pipe (bar modes, dispersed echoes) |
| `oneshot_pipe_3.ogg` | `gen_ambience.py` / `oneshot_pipe` | 1.8 s |  | Water hammer and thermal ticks in long iron pipe (bar modes, dispersed echoes) |
| `oneshot_pipe_4.ogg` | `gen_ambience.py` / `oneshot_pipe` | 2.4 s |  | Water hammer and thermal ticks in long iron pipe (bar modes, dispersed echoes) |
| `oneshot_settle_1.ogg` | `gen_ambience.py` / `oneshot_settle` | 3.4 s |  | Building settling: deep beam release with dust and grit falling |
| `oneshot_settle_2.ogg` | `gen_ambience.py` / `oneshot_settle` | 3.8 s |  | Building settling: deep beam release with dust and grit falling |
| `oneshot_settle_3.ogg` | `gen_ambience.py` / `oneshot_settle` | 3.4 s |  | Building settling: deep beam release with dust and grit falling |
| `oneshot_thunder_1.ogg` | `gen_ambience.py` / `oneshot_thunder` | 8.9 s |  | N-wave superposition from a random-walk lightning channel, terrain echoes |
| `oneshot_thunder_2.ogg` | `gen_ambience.py` / `oneshot_thunder` | 7.1 s |  | N-wave superposition from a random-walk lightning channel, terrain echoes |
| `oneshot_thunder_3.ogg` | `gen_ambience.py` / `oneshot_thunder` | 6.5 s |  | N-wave superposition from a random-walk lightning channel, terrain echoes |
| `oneshot_whisper_1.ogg` | `gen_ambience.py` / `oneshot_whisper` | 3.9 s |  | Unvoiced formant speech, no words, close then lost in the room |
| `oneshot_whisper_2.ogg` | `gen_ambience.py` / `oneshot_whisper` | 4.7 s |  | Unvoiced formant speech, no words, close then lost in the room |
| `oneshot_whisper_3.ogg` | `gen_ambience.py` / `oneshot_whisper` | 3.6 s |  | Unvoiced formant speech, no words, close then lost in the room |
| `oneshot_whisper_4.ogg` | `gen_ambience.py` / `oneshot_whisper` | 5.2 s |  | Unvoiced formant speech, no words, close then lost in the room |
| `oneshot_wind_gap_1.ogg` | `gen_ambience.py` / `oneshot_wind_gap` | 4.0 s |  | Edge-tone whistle through a gap, pitch tracking gust speed |
| `oneshot_wind_gap_2.ogg` | `gen_ambience.py` / `oneshot_wind_gap` | 5.3 s |  | Edge-tone whistle through a gap, pitch tracking gust speed |
| `oneshot_wind_gap_3.ogg` | `gen_ambience.py` / `oneshot_wind_gap` | 3.2 s |  | Edge-tone whistle through a gap, pitch tracking gust speed |

## footsteps

| File | Generator | Length | Loop | How it is made |
|---|---|---|---|---|
| `ceiling_step_1.ogg` | `gen_footsteps.py` / `ceiling_step` | 1.1 s |  | Weight on joists overhead: low plate modes, lath rattle, falling dust, plaster low-pass |
| `ceiling_step_2.ogg` | `gen_footsteps.py` / `ceiling_step` | 1.2 s |  | Weight on joists overhead: low plate modes, lath rattle, falling dust, plaster low-pass |
| `ceiling_step_3.ogg` | `gen_footsteps.py` / `ceiling_step` | 1.0 s |  | Weight on joists overhead: low plate modes, lath rattle, falling dust, plaster low-pass |
| `ceiling_step_4.ogg` | `gen_footsteps.py` / `ceiling_step` | 1.2 s |  | Weight on joists overhead: low plate modes, lath rattle, falling dust, plaster low-pass |
| `crouch_cloth_1.ogg` | `gen_footsteps.py` / `crouch_cloth` | 0.5 s |  | Fibre-slip fabric rustle, leather creak |
| `crouch_cloth_2.ogg` | `gen_footsteps.py` / `crouch_cloth` | 0.7 s |  | Fibre-slip fabric rustle, leather creak |
| `ghost_step_1.ogg` | `gen_footsteps.py` / `ghost_step` | 1.1 s |  | Soaked cloth dragged over stone (granular fibre slip + bubbles), dry joint click |
| `ghost_step_2.ogg` | `gen_footsteps.py` / `ghost_step` | 1.0 s |  | Soaked cloth dragged over stone (granular fibre slip + bubbles), dry joint click |
| `ghost_step_3.ogg` | `gen_footsteps.py` / `ghost_step` | 1.0 s |  | Soaked cloth dragged over stone (granular fibre slip + bubbles), dry joint click |
| `ghost_step_4.ogg` | `gen_footsteps.py` / `ghost_step` | 0.9 s |  | Soaked cloth dragged over stone (granular fibre slip + bubbles), dry joint click |
| `ghost_step_5.ogg` | `gen_footsteps.py` / `ghost_step` | 1.2 s |  | Soaked cloth dragged over stone (granular fibre slip + bubbles), dry joint click |
| `ghost_step_6.ogg` | `gen_footsteps.py` / `ghost_step` | 1.1 s |  | Soaked cloth dragged over stone (granular fibre slip + bubbles), dry joint click |
| `land_soft.ogg` | `gen_footsteps.py` / `land_soft` | 0.5 s |  | Two-foot landing: body mass thump, cloth, knees |
| `step_carpet_1.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on carpet: contact pulse into short plate modes, sole noise, grit |
| `step_carpet_2.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on carpet: contact pulse into short plate modes, sole noise, grit |
| `step_carpet_3.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on carpet: contact pulse into short plate modes, sole noise, grit |
| `step_carpet_4.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on carpet: contact pulse into short plate modes, sole noise, grit |
| `step_carpet_5.ogg` | `gen_footsteps.py` / `f` | 0.2 s |  | Heel/roll/toe impacts on carpet: contact pulse into short plate modes, sole noise, grit |
| `step_carpet_6.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on carpet: contact pulse into short plate modes, sole noise, grit |
| `step_damp_1.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on damp: contact pulse into short plate modes, sole noise, grit |
| `step_damp_2.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on damp: contact pulse into short plate modes, sole noise, grit |
| `step_damp_3.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on damp: contact pulse into short plate modes, sole noise, grit |
| `step_damp_4.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on damp: contact pulse into short plate modes, sole noise, grit |
| `step_damp_5.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on damp: contact pulse into short plate modes, sole noise, grit |
| `step_damp_6.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on damp: contact pulse into short plate modes, sole noise, grit |
| `step_marble_1.ogg` | `gen_footsteps.py` / `f` | 0.2 s |  | Heel/roll/toe impacts on marble: contact pulse into short plate modes, sole noise, grit |
| `step_marble_2.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on marble: contact pulse into short plate modes, sole noise, grit |
| `step_marble_3.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on marble: contact pulse into short plate modes, sole noise, grit |
| `step_marble_4.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on marble: contact pulse into short plate modes, sole noise, grit |
| `step_marble_5.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on marble: contact pulse into short plate modes, sole noise, grit |
| `step_marble_6.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on marble: contact pulse into short plate modes, sole noise, grit |
| `step_stone_1.ogg` | `gen_footsteps.py` / `f` | 0.2 s |  | Heel/roll/toe impacts on stone: contact pulse into short plate modes, sole noise, grit |
| `step_stone_2.ogg` | `gen_footsteps.py` / `f` | 0.2 s |  | Heel/roll/toe impacts on stone: contact pulse into short plate modes, sole noise, grit |
| `step_stone_3.ogg` | `gen_footsteps.py` / `f` | 0.2 s |  | Heel/roll/toe impacts on stone: contact pulse into short plate modes, sole noise, grit |
| `step_stone_4.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on stone: contact pulse into short plate modes, sole noise, grit |
| `step_stone_5.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on stone: contact pulse into short plate modes, sole noise, grit |
| `step_stone_6.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on stone: contact pulse into short plate modes, sole noise, grit |
| `step_tile_1.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on tile: contact pulse into short plate modes, sole noise, grit |
| `step_tile_2.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on tile: contact pulse into short plate modes, sole noise, grit |
| `step_tile_3.ogg` | `gen_footsteps.py` / `f` | 0.2 s |  | Heel/roll/toe impacts on tile: contact pulse into short plate modes, sole noise, grit |
| `step_tile_4.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on tile: contact pulse into short plate modes, sole noise, grit |
| `step_tile_5.ogg` | `gen_footsteps.py` / `f` | 0.2 s |  | Heel/roll/toe impacts on tile: contact pulse into short plate modes, sole noise, grit |
| `step_tile_6.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on tile: contact pulse into short plate modes, sole noise, grit |
| `step_wood_1.ogg` | `gen_footsteps.py` / `f` | 0.2 s |  | Heel/roll/toe impacts on wood: contact pulse into short plate modes, sole noise, grit |
| `step_wood_2.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on wood: contact pulse into short plate modes, sole noise, grit |
| `step_wood_3.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on wood: contact pulse into short plate modes, sole noise, grit |
| `step_wood_4.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on wood: contact pulse into short plate modes, sole noise, grit |
| `step_wood_5.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on wood: contact pulse into short plate modes, sole noise, grit |
| `step_wood_6.ogg` | `gen_footsteps.py` / `f` | 0.3 s |  | Heel/roll/toe impacts on wood: contact pulse into short plate modes, sole noise, grit |

## ghost

| File | Generator | Length | Loop | How it is made |
|---|---|---|---|---|
| `bearer_presence.ogg` | `gen_ghost.py` / `bearer_presence` | 28.0 s | yes | A great weight standing still: slow bass-body creaks, chest air, rope strain |
| `bearer_step_1.ogg` | `gen_ghost.py` / `bearer_step` | 3.2 s |  | Coffin-bearer's tread: floor-shaking mass, stone answer, load creaking after it |
| `bearer_step_2.ogg` | `gen_ghost.py` / `bearer_step` | 3.2 s |  | Coffin-bearer's tread: floor-shaking mass, stone answer, load creaking after it |
| `bearer_step_3.ogg` | `gen_ghost.py` / `bearer_step` | 3.2 s |  | Coffin-bearer's tread: floor-shaking mass, stone answer, load creaking after it |
| `ghost_appear.ogg` | `gen_ghost.py` / `ghost_appear` | 4.8 s |  | Air drawn out of the room, then a soft low arrival and one breath |
| `ghost_breath_far.ogg` | `gen_ghost.py` / `ghost_breath_far` | 32.0 s | yes | Long veiled breaths, far down a passage; exhale longer than lungs allow |
| `ghost_breath_near.ogg` | `gen_ghost.py` / `ghost_breath_near` | 27.0 s | yes | Close wet breath behind a veil: throat flutter, lip and tongue ticks, dry fold clicks |
| `ghost_cloth_1.ogg` | `gen_ghost.py` / `ghost_cloth` | 1.0 s |  | Heavy wet mourning cloth: granular fibre slip with clinging bubbles |
| `ghost_cloth_2.ogg` | `gen_ghost.py` / `ghost_cloth` | 1.5 s |  | Heavy wet mourning cloth: granular fibre slip with clinging bubbles |
| `ghost_cloth_3.ogg` | `gen_ghost.py` / `ghost_cloth` | 0.7 s |  | Heavy wet mourning cloth: granular fibre slip with clinging bubbles |
| `ghost_cloth_4.ogg` | `gen_ghost.py` / `ghost_cloth` | 1.9 s |  | Heavy wet mourning cloth: granular fibre slip with clinging bubbles |
| `ghost_disappear.ogg` | `gen_ghost.py` / `ghost_disappear` | 4.3 s |  | Cloth collapsing with nothing inside, exhale thinning into the room |
| `ghost_disrupted.ogg` | `gen_ghost.py` / `ghost_disrupted` | 4.4 s |  | The bell strikes her: voice torn between two pitches, stuttering folds, metal ring |
| `ghost_hunt_start.ogg` | `gen_ghost.py` / `ghost_hunt_start` | 5.5 s |  | A held breath, seven joints straightening, then an open-throated low cry with sub impact |
| `ghost_joint_1.ogg` | `gen_ghost.py` / `ghost_joint` | 0.5 s |  | Joint cavitation cracks in a run, dry tendon creak |
| `ghost_joint_2.ogg` | `gen_ghost.py` / `ghost_joint` | 0.6 s |  | Joint cavitation cracks in a run, dry tendon creak |
| `ghost_joint_3.ogg` | `gen_ghost.py` / `ghost_joint` | 0.9 s |  | Joint cavitation cracks in a run, dry tendon creak |
| `ghost_presence.ogg` | `gen_ghost.py` / `ghost_presence` | 30.0 s | yes | Room pressure bending: beating sub, reversed breaths, faint inharmonic bell friction |
| `ghost_reverse_swell.ogg` | `gen_ghost.py` / `ghost_reverse_swell` | 3.4 s |  | Reversed vault tail of a bell and a voice, rising to silence |
| `ghost_throat_1.ogg` | `gen_ghost.py` / `ghost_throat` | 1.7 s |  | Vocal-fold fry: sparse irregular closures ringing a slack vocal tract |
| `ghost_throat_2.ogg` | `gen_ghost.py` / `ghost_throat` | 2.5 s |  | Vocal-fold fry: sparse irregular closures ringing a slack vocal tract |
| `ghost_throat_3.ogg` | `gen_ghost.py` / `ghost_throat` | 1.3 s |  | Vocal-fold fry: sparse irregular closures ringing a slack vocal tract |
| `ghost_throat_4.ogg` | `gen_ghost.py` / `ghost_throat` | 3.1 s |  | Vocal-fold fry: sparse irregular closures ringing a slack vocal tract |
| `ghost_vocal_1.ogg` | `gen_ghost.py` / `ghost_vocal` | 4.0 s |  | Formant-synthesised female voice failing: moan, cracked call, sub-harmonic collapse; no words |
| `ghost_vocal_2.ogg` | `gen_ghost.py` / `ghost_vocal` | 4.1 s |  | Formant-synthesised female voice failing: moan, cracked call, sub-harmonic collapse; no words |
| `ghost_vocal_3.ogg` | `gen_ghost.py` / `ghost_vocal` | 5.3 s |  | Formant-synthesised female voice failing: moan, cracked call, sub-harmonic collapse; no words |
| `ghost_vocal_4.ogg` | `gen_ghost.py` / `ghost_vocal` | 3.5 s |  | Formant-synthesised female voice failing: moan, cracked call, sub-harmonic collapse; no words |
| `ghost_vocal_5.ogg` | `gen_ghost.py` / `ghost_vocal` | 5.7 s |  | Formant-synthesised female voice failing: moan, cracked call, sub-harmonic collapse; no words |
| `ghost_weep_far.ogg` | `gen_ghost.py` / `ghost_weep_far` | 40.0 s | yes | Broken voiced exhalations with shuddering inhales, heard through stone |
| `ghost_weep_near.ogg` | `gen_ghost.py` / `ghost_weep_near` | 34.0 s | yes | The same weeping at arm's length: breath noise, sniffs, throat |
| `heartbeat.ogg` | `gen_ghost.py` / `heartbeat` | 12.6 s | yes | S1/S2 valve closures as damped chest modes, 76 bpm with slight variability |
| `player_breath_calm.ogg` | `gen_ghost.py` / `player_breath_calm` | 30.0 s | yes | Nasal breathing at rest, 14 a minute |
| `player_breath_scared.ogg` | `gen_ghost.py` / `player_breath_scared` | 24.0 s | yes | Fast shaking mouth breathing, traces of voice, a swallow |
| `player_gasp.ogg` | `gen_ghost.py` / `player_gasp` | 1.6 s |  | Sharp ingressive breath with a voiced catch |

## interactions

| File | Generator | Length | Loop | How it is made |
|---|---|---|---|---|
| `bell_distant.ogg` | `gen_relics.py` / `bell_distant` | 15.0 s |  | Funeral bell (strike note D3) heard through earth and stone: low-pass, long vault tail, no direct sound |
| `bell_reversed.ogg` | `gen_relics.py` / `bell_reversed` | 4.8 s |  | The Vigil Bell run backwards into its own strike, cut dead |
| `bell_ring_1.ogg` | `gen_relics.py` / `bell_ring` | 12.4 s |  | Vigil Bell: 16 beating partial pairs (hum, prime, minor tierce, quint, nominal...), clapper noise; same bell, three strikes |
| `bell_ring_2.ogg` | `gen_relics.py` / `bell_ring` | 12.5 s |  | Vigil Bell: 16 beating partial pairs (hum, prime, minor tierce, quint, nominal...), clapper noise; same bell, three strikes |
| `bell_ring_3.ogg` | `gen_relics.py` / `bell_ring` | 12.3 s |  | Vigil Bell: 16 beating partial pairs (hum, prime, minor tierce, quint, nominal...), clapper noise; same bell, three strikes |
| `book_close.ogg` | `gen_interactions.py` / `book_close` | 0.4 s |  | Leaves compress, air is pushed out, boards clap |
| `book_open.ogg` | `gen_interactions.py` / `book_open` | 0.8 s |  | Board cover creak, spine, leaves settling |
| `candle_light.ogg` | `gen_interactions.py` / `candle_light` | 1.0 s |  | Wick catching: soft puff, flutter, two wax spits |
| `candle_out.ogg` | `gen_interactions.py` / `candle_out` | 1.0 s |  | Breath of air, flame collapse, wick sizzle |
| `censer_burn.ogg` | `gen_relics.py` / `censer_burn` | 24.0 s | yes | Resin on charcoal: fine sizzle, soft pops, bubbling gum, breath of draught |
| `censer_reveal.ogg` | `gen_relics.py` / `censer_reveal` | 5.4 s |  | Smoke taking a shape: reversed resonances of the censer lid opening into a breathy vowel |
| `censer_swing.ogg` | `gen_relics.py` / `censer_swing` | 2.8 s |  | Chain links, pot swinging through air, lid tick at each end of the arc |
| `chair_scrape.ogg` | `gen_interactions.py` / `chair_scrape` | 1.3 s |  | Wooden legs on a hard floor: stick-slip near 90 Hz in the seat frame |
| `coffin_lid.ogg` | `gen_interactions.py` / `coffin_lid` | 5.6 s |  | Swollen lid: nails letting go, long hinge groan, hollow box thud |
| `crank_gears.ogg` | `gen_interactions.py` / `crank_gears` | 2.8 s |  | Hand crank: pawl on ratchet, meshing teeth, frame resonance |
| `door_heavy_close.ogg` | `gen_interactions.py` / `door_heavy_close` | 2.0 s |  | Heavy oak leaf: air compression, boom of frame and floor, iron latch, tail |
| `door_heavy_open.ogg` | `gen_interactions.py` / `door_heavy_open` | 3.3 s |  | Oak double door: bolt lift, deep slow hinge groan, leaf mass moving |
| `door_iron_close.ogg` | `gen_interactions.py` / `door_iron_close` | 3.4 s |  | Iron gate slam: bar modes, frame thud, bolt, long ring |
| `door_iron_open.ogg` | `gen_interactions.py` / `door_iron_open` | 4.5 s |  | Iron gate: bolt drawn, rusted hinge shriek (stick-slip into bar modes) |
| `door_locked.ogg` | `gen_interactions.py` / `door_locked` | 0.9 s |  | Handle turned twice against a dead lock, leaf knocks in the frame |
| `door_stone_slide.ogg` | `gen_interactions.py` / `door_stone_slide` | 7.3 s |  | Slate slab: asperity-impact friction, chatter, sub weight, grit, seat thud |
| `door_unlock.ogg` | `gen_interactions.py` / `door_unlock` | 0.9 s |  | Key bitting on levers, bolt throw |
| `door_wood_close.ogg` | `gen_interactions.py` / `door_wood_close` | 1.1 s |  | Air, short creak, leaf-to-frame slam in plate modes, latch, loose rattle |
| `door_wood_open.ogg` | `gen_interactions.py` / `door_wood_open` | 1.7 s |  | Handle, spring latch, hinge stick-slip creak, air movement |
| `drawer_open.ogg` | `gen_interactions.py` / `drawer_open` | 1.2 s |  | Wood-on-wood runner friction, contents shifting, stop |
| `flashlight_click.ogg` | `gen_interactions.py` / `flashlight_click` | 0.1 s |  | Slide switch: two spring contacts in a tin tube |
| `fuse_on.ogg` | `gen_interactions.py` / `fuse_on` | 1.5 s |  | Knife switch: spring, copper contact, arc spit, relay and hum onset |
| `glass_tap.ogg` | `gen_interactions.py` / `glass_tap` | 1.0 s |  | Fingernail on a pane, three times |
| `intercom_noise.ogg` | `gen_interactions.py` / `intercom_noise` | 16.0 s | yes | Open intercom: small-speaker resonance, rectifier hum, hiss, dropouts |
| `intercom_on.ogg` | `gen_interactions.py` / `intercom_on` | 1.0 s |  | Push-to-talk click, amplifier thump, short feedback whine |
| `item_pickup.ogg` | `gen_interactions.py` / `item_pickup` | 0.5 s |  | Cloth handling and a small object leaving a wooden top |
| `key_pickup.ogg` | `gen_interactions.py` / `key_pickup` | 0.8 s |  | Three keys and a ring: clustered high modes struck at random intervals |
| `knock_slow.ogg` | `gen_interactions.py` / `knock_slow` | 3.4 s |  | Three slow knuckle knocks, the last one softer |
| `lantern_light.ogg` | `gen_relics.py` / `lantern_light` | 1.5 s |  | Shutter, wick catching, glass chimney warming |
| `lantern_loop.ogg` | `gen_relics.py` / `lantern_loop` | 26.0 s | yes | Oil flame in a chimney: flutter through a glass-tube resonance, handle ticks |
| `lantern_reveal.ogg` | `gen_relics.py` / `lantern_reveal` | 6.0 s |  | Hidden writing catching light: glass harmonics swelling, dust falling, low bowed answer |
| `ledger_name.ogg` | `gen_relics.py` / `ledger_name` | 7.5 s |  | A name accepted: pen stroke, breath let go, D minor opening to its major third on bell and strings |
| `ledger_open.ogg` | `gen_relics.py` / `ledger_open` | 1.7 s |  | Large ledger: board and spine creak, heavy leaf, thud, room answering |
| `ledger_reject.ogg` | `gen_relics.py` / `ledger_reject` | 4.0 s |  | A name refused: page snapped, minor-second bell pair choked, ink-dry scratch, low thud |
| `lever.ogg` | `gen_interactions.py` / `lever` | 1.0 s |  | Iron lever: pivot groan, travel, detent clank |
| `light_break.ogg` | `gen_interactions.py` / `light_break` | 1.6 s |  | Bulb implosion: pressure pop, glass shards bouncing, filament zing |
| `light_buzz.ogg` | `gen_interactions.py` / `light_buzz` | 15.0 s | yes | Failing fluorescent ballast: 120 Hz clipped flux into a loose tin tray |
| `light_flicker.ogg` | `gen_interactions.py` / `light_flicker` | 1.7 s |  | Tube re-striking: starter ticks, glass ping, broken ballast bursts |
| `match_strike.ogg` | `gen_interactions.py` / `match_strike` | 1.7 s |  | Head friction (dense grit), ignition flare with roar, settling flame |
| `note_found.ogg` | `gen_interactions.py` / `note_found` | 4.5 s |  | Paper, then one low prepared-piano note with a bowed-bell shadow |
| `object_fall.ogg` | `gen_interactions.py` / `object_fall` | 1.7 s |  | Object dropped: first impact, shrinking bounces, roll and rest |
| `objective_done.ogg` | `gen_interactions.py` / `objective_done` | 5.0 s |  | Motif cell answered upward (F4, A4, D5) on muted piano and bell |
| `objective_new.ogg` | `gen_interactions.py` / `objective_new` | 4.5 s |  | First two motif notes (D5, A4) on muted piano and distant bell |
| `paper_pickup.ogg` | `gen_interactions.py` / `paper_pickup` | 0.6 s |  | Sheet lifted: buckling crackle and slide |
| `paper_turn_1.ogg` | `gen_interactions.py` / `paper_turn` | 0.6 s |  | Page turn: slide, flap of air, landing |
| `paper_turn_2.ogg` | `gen_interactions.py` / `paper_turn` | 0.7 s |  | Page turn: slide, flap of air, landing |
| `paper_turn_3.ogg` | `gen_interactions.py` / `paper_turn` | 0.6 s |  | Page turn: slide, flap of air, landing |
| `phone_hangup.ogg` | `gen_interactions.py` / `phone_hangup` | 0.7 s |  | Handset into cradle, bell shell sympathetic ring |
| `phone_pickup.ogg` | `gen_interactions.py` / `phone_pickup` | 0.9 s |  | Bakelite handset lifted, hook switch springs, line opens |
| `phone_ring.ogg` | `gen_interactions.py` / `phone_ring` | 6.0 s | yes | Two brass gongs struck by a 20 Hz clapper, resonating the housing; 2 s on, 4 s off |
| `phone_static.ogg` | `gen_interactions.py` / `phone_static` | 18.0 s | yes | Subscriber line: 300-3400 Hz noise, contact crackle, induction hum, crosstalk swells |
| `power_down.ogg` | `gen_interactions.py` / `power_down` | 4.7 s |  | Mains lost: contactor clack, transformer pitch sagging, lamps ticking as they cool |
| `power_up.ogg` | `gen_interactions.py` / `power_up` | 4.6 s |  | Contactor, inrush, transformer rising to 60 Hz hum, relays down the corridor |
| `radio_static.ogg` | `gen_interactions.py` / `radio_static` | 30.0 s | yes | AM receiver between stations: noise bursts, drifting heterodynes, sferics |
| `scratch_stone.ogg` | `gen_interactions.py` / `scratch_stone` | 3.6 s |  | Fingernails drawn down slate: four slightly offset stick-slip points |
| `seal_break.ogg` | `gen_relics.py` / `seal_break` | 3.9 s |  | Slab fracture: crack burst, splitting run, debris, a released bell partial |
| `seal_hold.ogg` | `gen_relics.py` / `seal_hold` | 12.0 s | yes | Strained stone and bronze: high-Q partials driven by friction noise over a sub pulse |
| `seal_press.ogg` | `gen_relics.py` / `seal_press` | 0.7 s |  | Brass matrix into warm wax: soft tack, squeeze, table contact |
| `stone_grind.ogg` | `gen_interactions.py` / `stone_grind` | 5.2 s |  | Stone turning on stone: friction chatter with sub weight |
| `tape_hiss.ogg` | `gen_interactions.py` / `tape_hiss` | 20.0 s | yes | Cassette: ferric hiss, capstan rumble, slow head-contact variation |
| `tape_play.ogg` | `gen_interactions.py` / `tape_play` | 1.3 s |  | Piano-key cassette switch, solenoid, motor run-up, hiss opening |
| `ui_back.ogg` | `gen_interactions.py` / `ui_back` | 0.1 s |  | The same latch, lower and softer |
| `ui_click.ogg` | `gen_interactions.py` / `ui_click` | 0.7 s |  | Small wooden latch with a trace of bell |
| `ui_hover.ogg` | `gen_interactions.py` / `ui_hover` | 0.1 s |  | Fingertip on card stock |
| `valve_turn.ogg` | `gen_interactions.py` / `valve_turn` | 2.8 s |  | Seized valve wheel: thread stick-slip, squeal, water starting in the pipe |
| `wheelchair_roll.ogg` | `gen_interactions.py` / `wheelchair_roll` | 4.5 s |  | Hard rubber on tile joints, spoke tick, dry axle squeak each turn |
| `write_pen.ogg` | `gen_interactions.py` / `write_pen` | 2.2 s |  | Steel nib on laid paper: letter-shaped strokes |

## jumpscares

| File | Generator | Length | Loop | How it is made |
|---|---|---|---|---|
| `scare_caught.ogg` | `gen_scares.py` / `scare_caught` | 2.3 s |  | 2.2 s, hit at 0.55 s: veil rush and inhale, joints, face-to-face cry with sub drop, muffled fold into black |
| `scare_corridor.ogg` | `gen_scares.py` / `scare_corridor` | 3.3 s |  | She crosses the corridor: far door slap, a run of cloth approaching in a third of a second, breath at the ear, then nothing |
| `scare_crypt.ogg` | `gen_scares.py` / `scare_crypt` | 4.8 s |  | Something under the floor: slab leaps, stone roar an octave below speech, chest-level pressure |
| `scare_final.ogg` | `gen_scares.py` / `scare_final` | 7.5 s |  | Every vigil at once: seven bell strikes collapse into one, choir of mourners tears open, sub drop, bare hum note |
| `scare_office.ogg` | `gen_scares.py` / `scare_office` | 3.1 s |  | The telephone screams: its own bell seized at full rate, receiver feedback, desk slam, a word cut off |
| `scare_reflection.ogg` | `gen_scares.py` / `scare_reflection` | 3.9 s |  | The glass knows first: a pane under strain, half a second of real silence, then a shatter-tone with an ingressive cry |
| `sting_deep_1.ogg` | `gen_scares.py` / `sting_deep` | 7.0 s |  | Weight arriving: (1) bass cluster and funeral bell, (2) stone and sub glide, (3) low prepared piano, breathy choir |
| `sting_deep_2.ogg` | `gen_scares.py` / `sting_deep` | 7.0 s |  | Weight arriving: (1) bass cluster and funeral bell, (2) stone and sub glide, (3) low prepared piano, breathy choir |
| `sting_deep_3.ogg` | `gen_scares.py` / `sting_deep` | 7.0 s |  | Weight arriving: (1) bass cluster and funeral bell, (2) stone and sub glide, (3) low prepared piano, breathy choir |
| `sting_soft_1.ogg` | `gen_scares.py` / `sting_soft` | 5.4 s |  | Quiet dread: (1) bowed glass over cello harmonics, (2) prepared piano and breath, (3) reversed bell into bowed minor second |
| `sting_soft_2.ogg` | `gen_scares.py` / `sting_soft` | 4.7 s |  | Quiet dread: (1) bowed glass over cello harmonics, (2) prepared piano and breath, (3) reversed bell into bowed minor second |
| `sting_soft_3.ogg` | `gen_scares.py` / `sting_soft` | 5.4 s |  | Quiet dread: (1) bowed glass over cello harmonics, (2) prepared piano and breath, (3) reversed bell into bowed minor second |

## music

| File | Generator | Length | Loop | How it is made |
|---|---|---|---|---|
| `mus_chase.ogg` | `gen_music.py` / `mus_chase` | 92.1 s | yes | 7/8 at 292 eighths a minute: spiccato basses, prepared piano, frame drums, string shrieks, motif in the bass |
| `mus_credits.ogg` | `gen_music.py` / `mus_credits` | 144.0 s | yes | Theme in full, 6/4 at 60 bpm: seven notes every time; piano, bell, strings, harmonium in rotation |
| `mus_encounter.ogg` | `gen_music.py` / `mus_encounter` | 112.0 s | yes | Face to face: choir of the dead in semitone clusters, reversed bells, slow bass drum, tremolo strings |
| `mus_ending_bad.ogg` | `gen_music.py` / `mus_ending_bad` | 70.0 s |  | 70 s: the motif cannot leave its sixth note; it tolls, sinks out of tune, and the room is closed |
| `mus_ending_good.ogg` | `gen_music.py` / `mus_ending_good` | 90.0 s |  | 90 s: the motif's seventh note finally sounds; D minor turns to major, strings, choir, bell at rest |
| `mus_ending_secret.ogg` | `gen_music.py` / `mus_ending_secret` | 100.0 s |  | 100 s: her birth name. The motif becomes a lullaby in 3/4 for humming voice, muted piano and strings, answered by its own mirror |
| `mus_menu.ogg` | `gen_music.py` / `mus_menu` | 120.0 s | yes | Main theme: Vigil Bell and prepared piano over low strings, 54 bpm 6/4; six of the motif's seven notes |
| `mus_night1.ogg` | `gen_music.py` / `mus_night1` | 128.0 s | yes | First night: muted piano fragments, solo cello, harmonium breath; space around every note |
| `mus_night2.ogg` | `gen_music.py` / `mus_night2` | 120.0 s | yes | Later nights: 5/4 rubber-muted piano figure, quarter-tone strings, the motif out of step with itself |
| `mus_opening.ogg` | `gen_music.py` / `mus_opening` | 75.0 s |  | 75 s for the opening film: rain-dark drone, harmonium, solo cello stating the theme, full strings, two bell notes and a cut to the unresolved tone |
| `mus_ritual.ogg` | `gen_music.py` / `mus_ritual` | 144.0 s | yes | A toll every six beats; each pass of the chant adds one note of the motif, never the seventh |
| `mus_stalk.ogg` | `gen_music.py` / `mus_stalk` | 125.2 s | yes | She is walking: dragging two-note bass at 46 bpm, cloth, joints, strings that lean in and stop |
| `mus_tension.ogg` | `gen_music.py` / `mus_tension` | 100.0 s | yes | No melody: breathing clusters, high bowed glass, low prepared strings at uneven intervals |

## voice

| File | Generator | Length | Loop | How it is made |
|---|---|---|---|---|
| `voice_crane_1.ogg` | `gen_voice.py` / `voice_crane` | 3.4 s |  | Mrs. Crane in the room: older woman's measured murmur, slight tremor, office reflections |
| `voice_crane_2.ogg` | `gen_voice.py` / `voice_crane` | 5.3 s |  | Mrs. Crane in the room: older woman's measured murmur, slight tremor, office reflections |
| `voice_crane_3.ogg` | `gen_voice.py` / `voice_crane` | 5.8 s |  | Mrs. Crane in the room: older woman's measured murmur, slight tremor, office reflections |
| `voice_crane_4.ogg` | `gen_voice.py` / `voice_crane` | 3.7 s |  | Mrs. Crane in the room: older woman's measured murmur, slight tremor, office reflections |
| `voice_crane_5.ogg` | `gen_voice.py` / `voice_crane` | 5.4 s |  | Mrs. Crane in the room: older woman's measured murmur, slight tremor, office reflections |
| `voice_intercom_1.ogg` | `gen_voice.py` / `voice_intercom` | 3.7 s |  | Murmur through a 1970s intercom: overdriven small speaker, hum, gated noise |
| `voice_intercom_2.ogg` | `gen_voice.py` / `voice_intercom` | 4.4 s |  | Murmur through a 1970s intercom: overdriven small speaker, hum, gated noise |
| `voice_intercom_3.ogg` | `gen_voice.py` / `voice_intercom` | 3.7 s |  | Murmur through a 1970s intercom: overdriven small speaker, hum, gated noise |
| `voice_intercom_4.ogg` | `gen_voice.py` / `voice_intercom` | 6.8 s |  | Murmur through a 1970s intercom: overdriven small speaker, hum, gated noise |
| `voice_phone_1.ogg` | `gen_voice.py` / `voice_phone` | 3.9 s |  | Formant murmur of a woman on a subscriber line: carbon mic, 300-3400 Hz, mu-law steps, line crackle |
| `voice_phone_2.ogg` | `gen_voice.py` / `voice_phone` | 4.1 s |  | Formant murmur of a woman on a subscriber line: carbon mic, 300-3400 Hz, mu-law steps, line crackle |
| `voice_phone_3.ogg` | `gen_voice.py` / `voice_phone` | 4.6 s |  | Formant murmur of a woman on a subscriber line: carbon mic, 300-3400 Hz, mu-law steps, line crackle |
| `voice_phone_4.ogg` | `gen_voice.py` / `voice_phone` | 7.2 s |  | Formant murmur of a woman on a subscriber line: carbon mic, 300-3400 Hz, mu-law steps, line crackle |
| `voice_phone_5.ogg` | `gen_voice.py` / `voice_phone` | 5.0 s |  | Formant murmur of a woman on a subscriber line: carbon mic, 300-3400 Hz, mu-law steps, line crackle |
| `voice_phone_6.ogg` | `gen_voice.py` / `voice_phone` | 4.6 s |  | Formant murmur of a woman on a subscriber line: carbon mic, 300-3400 Hz, mu-law steps, line crackle |
| `voice_tape_pruitt_1.ogg` | `gen_voice.py` / `voice_tape_pruitt` | 4.2 s |  | Walter Pruitt, tired: low creaky murmur, tremor, long pauses, on a worn cassette (wow, flutter, hiss, dropouts) |
| `voice_tape_pruitt_2.ogg` | `gen_voice.py` / `voice_tape_pruitt` | 4.7 s |  | Walter Pruitt, tired: low creaky murmur, tremor, long pauses, on a worn cassette (wow, flutter, hiss, dropouts) |
| `voice_tape_pruitt_3.ogg` | `gen_voice.py` / `voice_tape_pruitt` | 5.6 s |  | Walter Pruitt, tired: low creaky murmur, tremor, long pauses, on a worn cassette (wow, flutter, hiss, dropouts) |
| `voice_tape_pruitt_4.ogg` | `gen_voice.py` / `voice_tape_pruitt` | 6.6 s |  | Walter Pruitt, tired: low creaky murmur, tremor, long pauses, on a worn cassette (wow, flutter, hiss, dropouts) |
| `voice_tape_pruitt_5.ogg` | `gen_voice.py` / `voice_tape_pruitt` | 7.1 s |  | Walter Pruitt, tired: low creaky murmur, tremor, long pauses, on a worn cassette (wow, flutter, hiss, dropouts) |
| `voice_tape_pruitt_6.ogg` | `gen_voice.py` / `voice_tape_pruitt` | 6.6 s |  | Walter Pruitt, tired: low creaky murmur, tremor, long pauses, on a worn cassette (wow, flutter, hiss, dropouts) |
