"""One command to start a project: copy inputs, analyse the song, scan source video(s) and the style reference.
    python prep.py --dir WORKDIR --video a.mp4 [--video b.mp4] --music song.mp3 [--ref result.mp4] [--len 20]"""
import argparse,os,shutil,subprocess,sys
HERE=os.path.dirname(os.path.abspath(__file__))
a=argparse.ArgumentParser();a.add_argument('--dir',required=True);a.add_argument('--video',action='append',required=True);a.add_argument('--music',required=True);a.add_argument('--ref');a.add_argument('--len',default='20');a=a.parse_args()
src=os.path.join(a.dir,'src');an=os.path.join(a.dir,'an');os.makedirs(src,exist_ok=True);os.makedirs(an,exist_ok=True)
def put(p,name):
    d=os.path.join(src,name+os.path.splitext(p)[1].lower())
    if not os.path.exists(d): shutil.copy2(p,d)
    return d
def run(*x): subprocess.run([sys.executable,*x],check=True)
vids=[put(v,'video' if i==0 else f'video{i+1}') for i,v in enumerate(a.video)]
mus=put(a.music,'music')
print('=== SONG',flush=True);run(os.path.join(HERE,'song.py'),mus,'--out',an,'--len',a.len)
for v in vids:
    n=os.path.splitext(os.path.basename(v))[0];print('=== SOURCE',v,flush=True);run(os.path.join(HERE,'scan.py'),v,'--out',an,'--name',n)
if a.ref:
    r=put(a.ref,'ref');print('=== STYLE REFERENCE (style only, never its beat)',flush=True);run(os.path.join(HERE,'scan.py'),r,'--out',an,'--name','ref','--every','0.5')
