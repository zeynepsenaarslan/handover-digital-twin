import csv, json, math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

out=Path(__file__).resolve().parent
run=out.parent/'guarded-experiment-01'/'pilot-30s-guard-100'
def rows(name):
    with (run/name).open(newline='') as f:
        yield from csv.DictReader(f)
cells=list(rows('cells.csv')); buildings=list(rows('buildings.csv'))
frames={}; samples=[]
for r in rows('grid.csv'):
    t=int(r['time_ns']); imsi=int(r['imsi']); cell=int(r['measured_cell'])
    if cell==1:
        frames.setdefault(t,[]).append([imsi, float(r['x_m']),float(r['y_m']),float(r['z_m']),int(r['serving_cell'])])
    if imsi==21 and cell in (3,14) and 1600000000 <= t <= 3100000000 and r['has_report']=='1':
        samples.append({k:r[k] for k in ('time_ns','report_time_ns','age_ns','measured_cell','rsrp_dbm')})
assert len(cells)==21 and len(buildings)==4
assert all(len(f)==50 for f in frames.values())
assert next(x for x in frames[2340000000] if x[0]==21)[4]==3
assert next(x for x in frames[2380000000] if x[0]==21)[4]==14
with (out/'replay.json').open('w') as f: json.dump({'cells':cells,'buildings':buildings,'frames':frames},f,separators=(',',':'))
with (out/'rsrp_olcumleri.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=samples[0].keys());w.writeheader();w.writerows(samples)
selected=[r for r in rows('external-handover-events.csv') if r['decision_id']=='1']
decision=next(r for r in rows('guard-decisions.csv') if r['time_ns']=='2260000000' and r['imsi']=='21' and r['target_cell']=='14')
with (out/'olay.json').open('w') as f: json.dump({'decision':decision,'events':selected,'snapshot_before_ns':2340000000,'snapshot_after_ns':2380000000},f,indent=2)
cellpos={int(c['cell']):tuple(float(c[k]) for k in ('x_m','y_m','z_m')) for c in cells}
sitepos={}
for c in cells:
    sitepos.setdefault(int(c['site']),[]).append(tuple(float(c[k]) for k in ('x_m','y_m','z_m')))
sitepos={k:tuple(sum(x[i] for x in v)/len(v) for i in range(3)) for k,v in sitepos.items()}
def box(b):
    x,X,y,Y,z,Z=[float(b[k]) for k in ('xmin','xmax','ymin','ymax','zmin','zmax')]
    a=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    return [[a[i] for i in face] for face in ((0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
def snapshot(t,label):
    fig=plt.figure(figsize=(12,8));ax=fig.add_subplot(111,projection='3d')
    for b in buildings: ax.add_collection3d(Poly3DCollection(box(b),facecolor='#aab7c4',edgecolor='#6d7c8a',linewidth=.45,alpha=.55))
    for site,(x,y,z) in sitepos.items():
        ax.plot([x,x],[y,y],[0,z],color='#344b63',lw=1.5)
        ax.scatter([x],[y],[z],marker='^',s=62,color='#183b62',depthshade=False)
        ax.text(x,y,z+5,f'Saha {site}',fontsize=7,color='#183b62')
    for c in cells:
        x,y,z=(float(c[k]) for k in ('x_m','y_m','z_m')); bearing=float(c['bearing_rad']); n=int(c['cell'])
        color='#ed792b' if n==3 else '#008d80' if n==14 else '#8799aa'
        ax.plot([x,x+11*math.cos(bearing)],[y,y+11*math.sin(bearing)],[z,z],color=color,lw=2 if n in (3,14) else 1)
        if n in (3,14): ax.text(x+12*math.cos(bearing),y+12*math.sin(bearing),z+3,f'Hücre {n}',color=color,fontsize=10,weight='bold')
    frame=frames[t]; ax.scatter([u[1] for u in frame if u[0]!=21],[u[2] for u in frame if u[0]!=21],[u[3] for u in frame if u[0]!=21],s=14,color='#617b91',alpha=.72,depthshade=False)
    u=next(u for u in frame if u[0]==21);x,y,z=cellpos[u[4]]
    ax.scatter([u[1]],[u[2]],[u[3]],s=150,color='#c33255',edgecolors='white',linewidths=1.3,depthshade=False)
    ax.plot([u[1],x],[u[2],y],[u[3],z],color='#c33255',lw=2.8)
    ax.text(u[1],u[2],u[3]+8,'UE 21',color='#a32043',fontsize=10,weight='bold')
    ax.set(xlabel='X (m)',ylabel='Y (m)',zlabel='Yükseklik (m)',xlim=(-245,245),ylim=(-245,245),zlim=(0,45),title=f'{label}  |  t = {t/1e9:.2f} s  |  UE 21 hizmet hücresi: {u[4]}')
    ax.set_box_aspect((490,490,150));ax.view_init(elev=35,azim=-58)
    fig.text(.5,.025,'Üçgen: saha    Çizgiler: sektör yönü    Kırmızı çizgi: kayıtlı hizmet hücresi',ha='center',fontsize=10)
    fig.savefig(out/('handover_oncesi.png' if t==2340000000 else 'handover_sonrasi.png'),dpi=300,bbox_inches='tight');plt.close(fig)
snapshot(2340000000,'Handover öncesi');snapshot(2380000000,'Handover sonrası')
fig,ax=plt.subplots(figsize=(10,5.2))
for cell,color in [(3,'#183b62'),(14,'#ed792b')]:
    s=[r for r in samples if int(r['measured_cell'])==cell]
    ax.plot([int(r['report_time_ns'])/1e9 for r in s],[float(r['rsrp_dbm']) for r in s],color=color,lw=1.8,label=f'Hücre {cell}')
for t,label,color in [(2.26,'Karar','#5b5b5b'),(2.36,'Uygulama','#ac4462'),(2.363535713,'Tamamlanma','#008d80')]:
    ax.axvline(t,color=color,linestyle='--',linewidth=1.3,label=f'{label}  {t:.4f} s')
ax.set(xlabel='Ölçüm zamanı (s)',ylabel='PHY RSRP (dBm)',title='IMSI 21  |  Hücre 3 → 14')
ax.grid(alpha=.2);ax.legend(ncol=2,fontsize=8);fig.tight_layout()
for ext in ('png','svg'): fig.savefig(out/f'rsrp_zaman.{ext}',dpi=300)
plt.close(fig)
print('Frames:',len(frames),'UE per frame:',len(next(iter(frames.values()))),'samples:',len(samples))
