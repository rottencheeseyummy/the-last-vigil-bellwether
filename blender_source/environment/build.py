"""blender -b --factory-startup --python build.py -- <room id> [...]"""
import sys, os, importlib, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import envlib
for rid in sys.argv[sys.argv.index('--') + 1:]:
    t = time.time()
    if rid == 'doors': importlib.import_module('doors').build(); continue
    m = importlib.import_module('room_' + rid)
    R = m.build(); envlib.finish(R); print('DONE', rid, round(time.time() - t, 1), 's')
