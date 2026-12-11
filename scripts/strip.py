import sys,subprocess
from PIL import Image,ImageDraw
src,out,fps=sys.argv[1],sys.argv[2],float(sys.argv[3])
W,H,C=240,135,8
tiles=[]
for r in sys.argv[4:]:
    a,b=map(float,r.split('-'))
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',src,'-vf',f'fps={fps}:round=up,scale={W}:{H}','-an','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout
    row=[]
    for i in range(len(raw)//(W*H*3)):
        im=Image.frombytes('RGB',(W,H),raw[i*W*H*3:(i+1)*W*H*3]);d=ImageDraw.Draw(im);d.rectangle([0,0,48,11],fill='black');d.text((2,0),f'{a+i/fps:.2f}',fill='yellow');row.append(im)
    while len(row)%C: row.append(Image.new('RGB',(W,H),(90,0,90)))
    tiles+=row
S=Image.new('RGB',(W*C,H*(len(tiles)//C)))
for i,t in enumerate(tiles):S.paste(t,((i%C)*W,(i//C)*H))
S.save(out,quality=88)
