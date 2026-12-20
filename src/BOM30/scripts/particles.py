from inspect_src import *
def systems(d):
 p=80;out=[]
 for i in range(u(d,24)[0]):
  n=u(d,p+256)[0];assert n>=264
  out.append(d[p:p+n]);p+=n
 assert p==len(d)
 return out
def nums(d):
 return ' '.join('%x:%s'%(i,('%g'%v if .000001<abs(v)<1e13 else hex(k))) for i,(v,k) in enumerate(zip(np.frombuffer(d,'<f4'),np.frombuffer(d,'<u4'))) if k and k!=0x80000000)
def show(d):
 for i in range(0,len(d),64):
  print('%04x'%i,nums(d[i:i+64]))
if __name__=='__main__':
 a=systems(get(R,'4960')[0])[6];b=systems(get(R,'381d')[0])[21]
 show(b)
 print('armed');show(a)
