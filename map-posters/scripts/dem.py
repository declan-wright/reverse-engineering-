import math,os,io,sys,numpy as np,requests
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
from places import P,bbox
D=os.environ['MAPDATA']
Z={k:v['z'] for k,v in P.items()}
ses=requests.Session()
def tile(a):
    z,x,y=a
    for i in range(5):
        try:
            r=ses.get(f'https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png',timeout=30); r.raise_for_status()
            return np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB')).astype(np.float32)
        except Exception as e: err=e
    raise err
def go(k):
    z=Z[k]; b=bbox(k,1.2); n=2**z
    X=lambda lo:(lo+180)/360*n
    Y=lambda la:(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n
    x0,x1=int(X(b[0])),int(X(b[2])); y0,y1=int(Y(b[3])),int(Y(b[1]))
    js=[(z,x,y) for y in range(y0,y1+1) for x in range(x0,x1+1)]
    with ThreadPoolExecutor(16) as ex: ts=list(ex.map(tile,js))
    A=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256),np.float32)
    for (z_,x,y),t in zip(js,ts): A[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=t[...,0]*256+t[...,1]+t[...,2]/256-32768
    np.savez(f'{D}/{k}.dem.npz',a=A,z=z,x0=x0,y0=y0)
    print(k,len(js),A.shape,round(float(A.min())),round(float(A.max())),flush=True)
for k in (sys.argv[1:] or P): go(k)
