"""Source for the favicon: diagonal bands in the Silt flower colours.

Regenerate:
  python site/favicon/make-source.py          # writes src/diagonal.png in the current folder
  crayon src/diagonal.png out --mode scene --name favicon --seed 7 --sparse 4
then square-pad out/favicon.png and resize to 512, 180 and 32.
"""
import numpy as np, cv2
S=1000
cols=['#209DAF','#5DDCAD','#F8D348','#FF6B6B','#FF23F4','#BBB5ED']
bgr=[np.array([int(c[5:7],16),int(c[3:5],16),int(c[1:3],16)],np.float32) for c in cols]
yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
d=(xx+(S-yy))/(2*S)            # 0 bottom-left -> 1 top-right, bands run diagonally
idx=np.clip((d*len(cols)).astype(int),0,len(cols)-1)
img=np.zeros((S,S,3),np.float32)
for i,c in enumerate(bgr): img[idx==i]=c
# fine diagonal ripples so strokes follow the diagonal
rip=np.sin((xx+(S-yy))/14.0)*3
img=np.clip(img+rip[...,None],0,255)
cv2.imwrite('src/diagonal.png',img.astype(np.uint8))
