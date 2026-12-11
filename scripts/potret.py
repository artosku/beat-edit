"""Make the 9:16 version from a finished 16:9 render (turn 90 deg clockwise). Uses the Intel GPU encoder when it works.
    python potret.py landscape.mp4 potret.mp4"""
import subprocess,sys,time
def ok(e): return subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=1080x1920:d=0.2','-c:v',e,'-f','null','-'],capture_output=True).returncode==0
v=['-c:v','h264_qsv','-global_quality','19','-preset','medium'] if ok('h264_qsv') else ['-c:v','libx264','-preset','medium','-crf','18']
t=time.time()
subprocess.run(['ffmpeg','-y','-v','error','-i',sys.argv[1],'-vf','transpose=1,format=nv12',*v,'-c:a','copy','-movflags','+faststart',sys.argv[2]],check=True)
print(f'potret done with {v[1]} in {time.time()-t:.0f}s -> {sys.argv[2]}')
