"""Source for the favicon: Silt blue, Silt green and orange in a loose diagonal, inside an irregular blob.

The blob is the PNG's transparency, so crayon draws that shape instead of a rectangle.
Regenerate:
  python site/favicon/make-source.py          # writes src/diagonal.png in the current folder
  crayon src/diagonal.png out --mode scene --name favicon --seed 7 --sparse 8 --length 3 --width 4
then square-pad out/favicon.png and resize to 512, 180 and 32.
"""
import numpy as np, cv2
S=1000; rng=np.random.default_rng(1)
cols=['#209DAF','#5DDCAD','#FC9F5A']   # Silt blue, Silt green, the orange between Silt yellow and coral
bgr=np.array([[int(c[5:7],16),int(c[3:5],16),int(c[1:3],16)] for c in cols],np.float32)
yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
# colour: a loose diagonal, nudged by slow noise so it reads natural, not ruled
warp=cv2.resize(rng.normal(0,1,(4,4)).astype(np.float32),(S,S),interpolation=cv2.INTER_CUBIC)
# shape first: an irregular blob, not a rectangle
ang=np.arctan2(yy-S/2,xx-S/2); rad=np.hypot(xx-S/2,yy-S/2)/(S/2)
edge=0.7+sum(rng.normal(0,0.06/k)*np.cos(k*ang+rng.uniform(0,6.28)) for k in range(2,7))
inside=rad<edge
d=(xx+(S-yy))/(2*S)+warp*0.03
lo,hi=np.percentile(d[inside],[8,92]); d=np.clip((d-lo)/(hi-lo),0,1)   # all three colours land inside the blob
t=d*(len(cols)-1); i0=np.floor(t).astype(int).clip(0,len(cols)-2); f=(t-i0)[...,None]
img=cv2.GaussianBlur(bgr[i0]*(1-f)+bgr[i0+1]*f,(0,0),10)
alpha=inside.astype(np.float32)
alpha=cv2.GaussianBlur(alpha,(0,0),4)
cv2.imwrite('src/diagonal.png',np.dstack([img,alpha*255]).astype(np.uint8))
