#!/bin/bash
# Full rebuild of the hand mesh and skin textures.  usage: build_all.sh <workdir>
W=$1; H="$(cd "$(dirname "$0")" && pwd -W)"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; TX="$H/../../../assets/textures/characters"; set -e; cd "$H"
python skeleton_json.py; python hand_sdf.py $W/g.npz 0.6
"$B" -b --factory-startup --python retopo.py -- $W/g.npz $W/low.npz ${2:-5600}
python analyze.py $W/low.npz $W/low2.npz $W/g.npz; python nails.py $W/nails.npz
"$B" -b --factory-startup --python uvmap.py -- $W/low2.npz $W/nails.npz $W/uv.npz
cp $W/uv.npz "$H/hand_mesh.npz"
python bake_geo.py $W/uv.npz $W/geo.npz ${3:-2048} $W/g.npz; python bake_skin.py $W/geo.npz $W/uv.npz $TX $W/g.npz
