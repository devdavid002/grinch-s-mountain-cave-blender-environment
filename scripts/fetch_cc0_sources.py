import json,urllib.request,sys,os,concurrent.futures as cf
out=sys.argv[1]
def j(u):
    return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'texture-fetch/1.0'}),timeout=60))
def one(n):
    try: f=j(f'https://api.polyhaven.com/files/{n}')
    except Exception as e: return n,str(e)
    r=[]
    for k,s in (('Diffuse','d'),('nor_gl','n'),('Rough','r')):
        try:
            u=f[k]['1k']['jpg']['url'];p=f'{out}/{n}_{s}.jpg'
            if not os.path.exists(p):
                open(p,'wb').write(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'texture-fetch/1.0'}),timeout=90).read())
        except Exception as e: r.append((k,repr(e)[:60]))
    return n,r
with cf.ThreadPoolExecutor(6) as ex:
    for x in ex.map(one,sys.argv[2:]): 
        if x[1]: print(x)
