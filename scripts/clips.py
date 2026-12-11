"""Catalogue a folder of many raw clips (phone footage): one row of frames per clip, labelled with time of day, length, shape.
    python clips.py <folder> --out DIR [--frames 7] [--rows 12]"""
import argparse,glob,json,os,subprocess
from PIL import Image,ImageDraw
a=argparse.ArgumentParser();a.add_argument('folder');a.add_argument('--out',required=True);a.add_argument('--frames',type=int,default=7);a.add_argument('--rows',type=int,default=12);a=a.parse_args()
os.makedirs(a.out,exist_ok=True);F=a.frames;tw,th=256,144;items=[]
for f in sorted(glob.glob(os.path.join(a.folder,'*'))):
    if os.path.splitext(f)[1].lower() not in ('.mov','.mp4','.m4v'): continue
    j=json.loads(subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,color_transfer:stream_side_data=rotation:format=duration:format_tags','-of','json',f],capture_output=True,text=True,encoding='utf-8').stdout)
    s=j['streams'][0];rot=next((d.get('rotation',0) for d in s.get('side_data_list',[]) if 'rotation' in d),0);w,h=s['width'],s['height']
    if abs(int(rot))==90: w,h=h,w
    tg=j['format'].get('tags',{});when=tg.get('com.apple.quicktime.creationdate') or tg.get('creation_time','')
    items.append({'file':os.path.abspath(f),'name':os.path.basename(f),'dur':float(j['format']['duration']),'w':w,'h':h,'when':when,'transfer':s.get('color_transfer','')})
items.sort(key=lambda i:(i['when'],i['name']))
json.dump(items,open(os.path.join(a.out,'clips.json'),'w'),indent=1)
for p in range((len(items)+a.rows-1)//a.rows):
    S=Image.new('RGB',(F*tw,a.rows*th),(40,0,40))
    for r,it in enumerate(items[p*a.rows:(p+1)*a.rows]):
        for k in range(F):
            t=it['dur']*(k+0.5)/F
            raw=subprocess.run(['ffmpeg','-v','error','-ss',f'{t:.2f}','-i',it['file'],'-frames:v','1','-vf',f'scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:-1:-1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
            if len(raw)!=tw*th*3: continue
            im=Image.frombytes('RGB',(tw,th),raw);d=ImageDraw.Draw(im)
            lab=f"{it['name'][4:-4]} {it['when'][11:19]} {it['dur']:.1f}s" if k==0 else f'{t:.1f}'
            d.rectangle([0,0,8+6*len(lab),11],fill='black');d.text((3,0),lab,fill='yellow');S.paste(im,(k*tw,r*th))
    out=os.path.join(a.out,f'clips_{p+1:02d}.jpg');S.save(out,quality=84);print(out)
print(len(items),'clips,',round(sum(i['dur'] for i in items)),'s')
