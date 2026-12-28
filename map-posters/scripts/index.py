import pyarrow.parquet as pq, pyarrow.fs as fs, pickle, sys, os, time
from concurrent.futures import ThreadPoolExecutor
D=os.environ['MAPDATA']
REL='2026-12-16.0'
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY'))
themes={'segment':'theme=transportation/type=segment','water':'theme=base/type=water','land_use':'theme=base/type=land_use','land':'theme=base/type=land','bathymetry':'theme=base/type=bathymetry','division_area':'theme=divisions/type=division_area','building':'theme=buildings/type=building','infrastructure':'theme=base/type=infrastructure'}
out={}
for k,p in themes.items():
    t=time.time()
    files=[f.path for f in s3.get_file_info(fs.FileSelector(f'overturemaps-us-west-2/release/{REL}/{p}/'))]
    def foot(path):
        for a in range(4):
            try:
                md=pq.ParquetFile(path,filesystem=s3).metadata; break
            except Exception as e: err=e
        else: raise err
        sch=[md.row_group(0).column(i).path_in_schema for i in range(md.num_columns)]
        ix={c:sch.index('bbox.'+c) for c in('xmin','xmax','ymin','ymax')}
        r=[]
        for g in range(md.num_row_groups):
            rg=md.row_group(g); s={c:rg.column(i).statistics for c,i in ix.items()}
            r.append((path,g,s['xmin'].min,s['ymin'].min,s['xmax'].max,s['ymax'].max,rg.num_rows))
        return r
    with ThreadPoolExecutor(24) as ex: out[k]=[x for r in ex.map(foot,files) for x in r]
    print(k,len(files),len(out[k]),round(time.time()-t,1),flush=True)
    pickle.dump(out,open(D+'/index.pkl','wb'))
