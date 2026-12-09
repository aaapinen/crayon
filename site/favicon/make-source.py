"""Source for the favicon: the Silt flower colours as a soft, straight diagonal gradient.

Regenerate:
  python site/favicon/make-source.py          # writes src/diagonal.png in the current folder
  crayon src/diagonal.png out --mode scene --name favicon --seed 7 --sparse 8 --length 3 --width 4
then square-pad out/favicon.png and resize to 512, 180 and 32.
"""
import numpy as np, cv2
S=1000
cols=['#209DAF','#5DDCAD','#F8D348','#FF6B6B','#E5262E','#FF23F4','#BBB5ED']   # Silt flower colours plus a crayon red
bgr=np.array([[int(c[5:7],16),int(c[3:5],16),int(c[1:3],16)] for c in cols],np.float32)
yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
d=(xx+(S-yy))/(2*S)
t=np.clip(d,0,1)*(len(cols)-1)
i0=np.floor(t).astype(int).clip(0,len(cols)-2); f=(t-i0)[...,None]
img=bgr[i0]*(1-f)+bgr[i0+1]*f
img=cv2.GaussianBlur(img,(0,0),10.0)
cv2.imwrite('src/diagonal.png',img.astype(np.uint8))
