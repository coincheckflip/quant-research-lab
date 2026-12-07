# -*- coding: utf-8 -*-
"""research/eye/align_bases.py — 가설 파일들의 매매를 갭 방향/전일 방향 일치 여부로 나눠 두 해(old+full) 평균 R 비교 (진단, 판정 아님)
  python research/eye/align_bases.py y036_g14b_pb_touch06 y044_f16_touch06_cleanwick ...
"""
import importlib, statistics as st, sys
R='/home/user/soxl-research/research'
sys.path[:0]=[R+'/tests',R,R+'/eye']
import harness as H, eye_lib as E
bases=sys.argv[1:]
for name in bases:
    m=importlib.import_module(name)
    rows=[]
    for per in ('old','full'):
        by_day,days=H.data(per); da=H.all_days('SOXL')[1]
        tr,*_=m.run(by_day,days,da)
        for t in tr:
            ctx=E.DayCtx(by_day,da,t['date'])
            if not ctx.prev or not ctx.hist5: continue
            gap=ctx.b5[0]['o']/ctx.prev['c']-1; prev=ctx.hist5[-1]['c']/ctx.hist5[0]['o']-1
            rows.append((per,t['R'],t['side']*gap>=0,t['side']*prev>=0))
    def f(sel):
        x=[r[1] for r in sel]; return f'{len(x)}회 {st.mean(x):+.2f}R' if x else '0'
    print(name, '전체', f(rows))
    for lab,idx in (('갭',2),('전일',3)):
        print(f'   {lab} 일치 {f([r for r in rows if r[idx]])} (old {f([r for r in rows if r[idx] and r[0]=="old"])} / full {f([r for r in rows if r[idx] and r[0]=="full"])}) | 반대 {f([r for r in rows if not r[idx]])} (old {f([r for r in rows if not r[idx] and r[0]=="old"])} / full {f([r for r in rows if not r[idx] and r[0]=="full"])})')
