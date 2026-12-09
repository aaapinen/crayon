"""Source for the favicon: the Silt flower colours as soft, wandering diagonal bands.

Regenerate:
  python site/favicon/make-source.py          # writes src/diagonal.png in the current folder
  crayon src/diagonal.png out --mode scene --name favicon --seed 7 --sparse 4
then square-pad out/favicon.png and resize to 512, 180 and 32.
"""
import numpy as np, cv2
S=1000; rng=np.random.default_rng(3)
cols=['#209DAF','#5DDCAD','#F8D348','#FF6B6B','#FF23F4','#BBB5ED']
bgr=np.array([[int(c[5:7],16),int(c[3:5],16),int(c[1:3],16)] for c in cols],np.float32)
yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
# low-frequency warp so bands wander instead of running ruler-straight
warp=cv2.resize(rng.normal(0,1,(6,6)).astype(np.float32),(S,S),interpolation=cv2.INTER_CUBIC)
d=(xx+(S-yy))/(2*S)+warp*0.06
t=np.clip(d,0,1)*(len(cols)-1)
i0=np.floor(t).astype(int).clip(0,len(cols)-2); f=(t-i0)[...,None]
img=bgr[i0]*(1-f)+bgr[i0+1]*f            # soft blends, no hard band edges
rip=np.sin((xx+(S-yy))/14.0)*3          # faint diagonal grain for stroke direction
img=np.clip(img+rip[...,None],0,255)
img=cv2.GaussianBlur(img,(0,0),20)
cv2.imwrite('src/diagonal.png',img.astype(np.uint8))
