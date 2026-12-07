import os, gzip, shutil, glob
here = os.getcwd()
base = os.path.join(here, "toss_data", "databento_1m")
for fp in glob.glob(os.path.join(base, "*", "*.csv.part")):
    os.remove(fp); print("찌꺼기 삭제", os.path.basename(fp))
for fp in sorted(glob.glob(os.path.join(base, "*", "*.csv")), key=os.path.getsize):
    gz = fp + ".gz"; src = os.path.getsize(fp)
    try:
        with open(fp, "rb") as f, gzip.open(gz + ".tmp", "wb", compresslevel=6) as g:
            shutil.copyfileobj(f, g, 1 << 20)
        n = 0
        with gzip.open(gz + ".tmp", "rb") as g:
            while True:
                b = g.read(1 << 20)
                if not b: break
                n += len(b)
        if n != src:
            os.remove(gz + ".tmp"); print("불일치, 원본 유지:", fp); continue
        os.replace(gz + ".tmp", gz); os.remove(fp)
        print(os.path.basename(fp), round(src/1e6), "MB ->", round(os.path.getsize(gz)/1e6), "MB")
    except OSError as e:
        if os.path.exists(gz + ".tmp"): os.remove(gz + ".tmp")
        print("실패(원본 유지):", fp, e)
print("끝. 남은 공간:", round(shutil.disk_usage(here).free / 1e9, 2), "GB")
