# 위치: SOXL_cloud/research/fx/tools — 실행: python research/fx/tools/fx01_load.py (repo 루트에서)
import os
HERE=os.path.dirname(os.path.abspath(__file__)); FX=os.path.dirname(HERE)
import pandas as pd, numpy as np, glob
import zipfile, io
fs=sorted(glob.glob(os.path.join(FX,"data","DAT_ASCII_USDJPY_M1_*.zip")))
parts=[]
for f in fs:
    z=zipfile.ZipFile(f); n=[x for x in z.namelist() if x.endswith(".csv")][0]
    parts.append(pd.read_csv(io.BytesIO(z.read(n)),sep=";",header=None,names=["ts","o","h","l","c","v"]))
df=pd.concat(parts)
df["t"]=pd.to_datetime(df.ts,format="%Y%m%d %H%M%S")+pd.Timedelta(hours=5)
df=df.drop_duplicates("t").sort_values("t")
df["t"]=df.t.dt.tz_localize("UTC")
ny=df.t.dt.tz_convert("America/New_York")
bk=ny.dt.tz_localize(None)+pd.Timedelta(hours=7)   # 브로커 시각
df["bd"]=bk.dt.date; df["bm"]=bk.dt.hour*60+bk.dt.minute
df=df[(df.bm>=180)&(df.bm<1080)]
df[["t","o","h","l","c","bd","bm"]].to_pickle(os.path.join(FX,"u1.pkl")); print(len(df), df.t.min(), df.t.max())
