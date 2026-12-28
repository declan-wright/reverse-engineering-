import pyarrow.parquet as pq, pyarrow.fs as fs, pyarrow as pa, pyarrow.compute as pc, pickle, sys, os, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from places import P,bbox
D=os.environ['MAPDATA']; k=sys.argv[1]
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY'))
ix=pickle.load(open(D+'/index.pkl','rb'))
b=bbox(k)
cols={'segment':['subtype','class','names.primary','road_flags','rail_flags'],'water':['subtype','class','names.primary','is_salt','is_intermittent'],'land_use':['subtype','class','names.primary'],
'land':['subtype','class','names.primary'],'bathymetry':['depth'],'division_area':['subtype','class','names.primary','country','region','is_land'],'building':['subtype','class','height'],'infrastructure':['subtype','class','names.primary']}
t=time.time(); msg=[]
for th,c in cols.items():
    if th=='building' and not P[k]['bld']: continue
    out=f'{D}/{k}.{th}.parquet'
    if os.path.exists(out): continue
    g=defaultdict(list)
    for p,rg,x0,y0,x1,y1,n in ix[th]:
        if x1>=b[0] and x0<=b[2] and y1>=b[1] and y0<=b[3]: g[p].append(rg)
    jobs=[(p,r) for p,rs in g.items() for r in rs]
    def rd(j):
        for a in range(4):
            try:
                t=pq.ParquetFile(j[0],filesystem=s3).read_row_group(j[1],columns=['geometry','bbox','id']+c); break
            except Exception as e: err=e
        else: raise err
        bb=t['bbox']; f=lambda n:pc.struct_field(bb,n)
        m=pc.and_(pc.and_(pc.greater_equal(f('xmax'),b[0]),pc.less_equal(f('xmin'),b[2])),pc.and_(pc.greater_equal(f('ymax'),b[1]),pc.less_equal(f('ymin'),b[3])))
        t=t.filter(m)
        if 'names' in t.column_names:
            n=pc.struct_field(t['names'],'primary'); t=t.drop_columns(['names']).append_column('name',n)
        return t.drop_columns(['bbox'])
    with ThreadPoolExecutor(16) as ex: ts=list(ex.map(rd,jobs))
    if ts:
        T=pa.concat_tables(ts,promote_options='permissive'); pq.write_table(T,out,compression='zstd'); msg.append(f'{th}:{len(jobs)}rg/{T.num_rows}')
print(k,round(time.time()-t),' '.join(msg),flush=True)
