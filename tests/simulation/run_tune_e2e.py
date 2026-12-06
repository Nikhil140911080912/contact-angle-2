"""Run the real GUI Tune + Capture against the simulated camera (needs a display, e.g. under xvfb-run).

usage: run_tune_e2e.py <scene.jpg> <extra blur sigma> <scene reference shutter us> [output dir]
See docs/QUALITY_TESTING.md.
"""
import sys, os, time, json, subprocess
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.dirname(os.path.dirname(HERE)))
os.environ['PATH']=HERE+':'+os.environ['PATH']
import tempfile
os.environ['XDG_CONFIG_HOME']=tempfile.mkdtemp()
scene=sys.argv[1]; blur=sys.argv[2]; ref_us=sys.argv[3]; OUT=sys.argv[4] if len(sys.argv)>4 else 'tune_e2e_out'
os.environ['SIM_SCENE']=scene; os.environ['SIM_BLUR']=blur; os.environ['SIM_REF_US']=ref_us
from gui import app, camera_controls as ccs
a=app.App(fullscreen=False); a.geometry("800x480+0+0"); a.update()
a.cam.model.index=0
b=a._backend(); assert b and b.key=='csi', b
a._reset_sliders()
a.tune_capture()
t0=time.time()
while time.time()-t0<120:
    a.update(); time.sleep(0.05)
    if not getattr(a,'_tuning',False) and time.time()-t0>1: break
a.update()
caps=sorted((a.session/'captures').glob('tuned*.jpg'))
print('shutter chosen', a.controls.shutter_us, 'gain', a.controls.gain, 'capture', caps[-1] if caps else None)
print('status:', a.status.get()[:160])
pass
print('CAPTURE', caps[-1] if caps else '')
a.destroy()
import shutil
if caps:
    os.makedirs(OUT,exist_ok=True)
    shutil.copy(caps[-1], f"{OUT}/{os.path.basename(scene).split('__')[0]}_ref{ref_us}_blur{blur}.jpg")
