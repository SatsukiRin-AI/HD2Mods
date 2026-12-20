from pathlib import Path
import numpy as np,json

root=Path(__file__).resolve().parents[1]
def sample(uv,atlas):
    x,y=(uv*np.array([4096,-4096])).T
    return atlas[np.floor(y).astype(int)%4096,np.floor(x).astype(int)%4096,3]

def cutout(m,atlas,steps):

    assert m['color'] is None
    uv=m['uv'].astype(float)
    tris=m['faces']
    data=np.hstack((uv,m['position'],m['normal'],m['tangent']))
    samples=np.array([[i,j,4-i-j] for i in range(5) for j in range(5-i)])/4
    keep=[]
    tests=sample((samples@uv[tris]).reshape(-1,2),atlas).reshape(-1,len(samples))
    whole=tris[(tests>=128).all(1)]
    boundary=tris[(tests>=128).any(1)&(tests<128).any(1)]
    used=np.unique(boundary)
    ids=np.unique(m['bone'][used])
    skin=np.zeros((len(data),len(ids)))
    np.add.at(skin,(used[:,None],np.searchsorted(ids,m['bone'][used])),m['weight'][used])
    tri=np.hstack([data,skin])[boundary]
    for step in range(steps+1):
        s=sample((samples@tri[:,:,:2]).reshape(-1,2),atlas).reshape(len(tri),-1)
        keep.append(tri[(s>=128).all(1)])
        partial=tri[(s>=128).any(1)&(s<128).any(1)]
        if step==steps:break
        a,b,c=partial.transpose(1,0,2)
        d,e,f=(a+b)/2,(b+c)/2,(c+a)/2
        tri=np.concatenate([np.stack(t,axis=1) for t in ((a,d,f),(d,b,e),(f,e,c),(d,e,f))])
    # Clip the final edge cells at the alpha boundary, preserving winding.
    chunks=[]
    values=sample(partial[:,:,:2].reshape(-1,2),atlas).reshape(-1,3).astype(float)
    for pts,alphas in zip(partial,values):
        poly=[]
        for k in range(3):
            u,v=alphas[k-1],alphas[k]
            if (u>=128)!=(v>=128):
                poly.append(pts[k-1]+(pts[k]-pts[k-1])*((127.5-u)/(v-u)))
            if v>=128:poly.append(pts[k])
        for k in range(2,len(poly)):chunks.append([poly[0],poly[k-1],poly[k]])
    if chunks:keep.append(np.array(chunks))
    out=np.concatenate(keep)
    pts,idx=np.unique(out.reshape(-1,out.shape[-1]).round(7),axis=0,return_inverse=True)
    existing,old=np.unique(whole,return_inverse=True)
    m['faces']=np.vstack([old.reshape(-1,3),idx.reshape(-1,3)+len(existing)]).astype(np.int32)
    coords=np.vstack((data[existing],pts[:,:11]))
    m['uv'],m['position'],m['normal'],m['tangent']=np.split(coords,[2,5,8],axis=1)
    weights=pts[:,11:]
    top=np.argsort(-weights,axis=1)[:,:4]
    bw=np.take_along_axis(weights,top,axis=1)
    assert bw.sum(1).min()>.95
    bw/=bw.sum(1,keepdims=True)
    for k,v in [('bone',ids[top]),('weight',bw)]:
        m[k]=np.vstack([m[k][existing],np.pad(v,((0,0),(0,4-v.shape[1])))])

def apply_masks(mod3,part):
    if part not in ('body','wst'):return
    atlas=np.memmap(root/'build/BML.rgba',dtype=np.uint8,mode='r',shape=(4096,4096,4))
    report=[]
    for m in mod3.meshes:
        before=len(m['faces'])
        if part=='body' and m['material']=='VFX_Standard__2':
            cutout(m,atlas,4)
        elif part=='body' and m['material']=='VFX_Standard__4':
            cutout(m,atlas,3)
        elif part=='wst' and len(m['position'])>5000:
            cutout(m,atlas,2)
        elif part=='wst':
            f=m['faces']
            uv=m['uv'].astype(float)[f]
            samples=np.array([[1,1,1],[2,.5,.5],[.5,2,.5],[.5,.5,2]])/3
            alpha=sample((samples@uv).reshape(-1,2),atlas).reshape(-1,4)
            f=f[alpha.mean(1)>=128]
            used,fi=np.unique(f,return_inverse=True)
            m['faces']=fi.reshape(-1,3).astype(np.int32)
            for k in ('position','normal','tangent','uv','bone','weight','color'):
                if m[k] is not None:m[k]=m[k][used]
        report.append(dict(material=m['material'],before=before,after=len(m['faces']),vertices=len(m['position'])))
    (root/f'analysis/{part}_mask.json').write_text(json.dumps(report,indent=2))
