"""Read-only local batch processing for paired flight recordings."""
import argparse,subprocess,sys,os
from pathlib import Path
base=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('recordings',type=Path)
parser.add_argument('output',type=Path)
parser.add_argument('--forward-seconds',type=float,required=True,help='Time before the gimbal tilts down')
parser.add_argument('--multi',action='store_true',help='Extra rotations for the downward camera, offline only')
a=parser.parse_args()
if not 0<=a.forward_seconds<float('inf'):parser.error('Invalid gimbal time')
os.environ['PYTHONPATH']=os.pathsep.join(map(str,[base/'vendor',base.parent]))
os.environ['YOLO_OFFLINE']='true'
def run(script,*args):
 subprocess.run([sys.executable,str(base/script),*map(str,args)],check=True)
if a.output.exists():parser.error('Choose an unused output folder')
if not all((a.recordings/('flight_'+k+'.mp4')).is_file() for k in ['main','opt']):parser.error('Expected flight_main.mp4 and flight_opt.mp4')
from flight_record import validate_weights, audit
import json
validate_weights(base.parent)
record = audit(a.recordings)
a.output.mkdir(parents=True)
(a.output/'flight.json').write_text(json.dumps(record, indent=2))
valid=[]
for k in ['opt','main']:
 v=a.recordings/('flight_'+k+'.mp4')
 try:
  run('reconstruct.py',v,a.output/k)
  run('inspect_video.py',v,a.output/k,a.forward_seconds if k=='main' else 0,*(['--multi'] if a.multi and k=='opt' else []))
  valid.append(k)
 except subprocess.CalledProcessError:
  print('Failed camera:',k,file=sys.stderr)
if not valid:sys.exit('Neither recording could be processed')
if len(valid)==2:
 subprocess.run([sys.executable,str(base/'register.py'),str(a.output)],check=False)
run('build.py',a.output,a.output/'Replay',*valid)
if len(valid)!=2:sys.exit('Partial report only')
