import json
from pathlib import Path
from plotly.offline import get_plotlyjs
p=Path(__file__).resolve().parent
data=(p/'replay.json').read_text()
script=r'''const d=DATA; const cells=d.cells.map(c=>({...c,cell:+c.cell,site:+c.site,x_m:+c.x_m,y_m:+c.y_m,z_m:+c.z_m,bearing_rad:+c.bearing_rad}));
const frames=d.frames, times=Object.keys(frames).map(Number).sort((a,b)=>a-b), bycell=Object.fromEntries(cells.map(c=>[c.cell,c]));
let traces=[];
for(const b of d.buildings){let x=+b.xmin,X=+b.xmax,y=+b.ymin,Y=+b.ymax,z=+b.zmin,Z=+b.zmax; traces.push({type:'mesh3d',x:[x,X,X,x,x,X,X,x],y:[y,y,Y,Y,y,y,Y,Y],z:[z,z,z,z,Z,Z,Z,Z],i:[0,0,4,4,0,0,1,1,2,2,3,3],j:[1,2,5,6,1,5,2,6,3,7,0,4],k:[2,3,6,7,5,4,6,5,7,6,4,7],color:'#9aaab9',opacity:.60,name:'Bina',hoverinfo:'skip',showlegend:false});}
let sx=[],sy=[],sz=[],st=[]; for(let site=0;site<7;site++){let a=cells.filter(c=>c.site===site);sx.push(a.reduce((v,c)=>v+c.x_m,0)/a.length);sy.push(a.reduce((v,c)=>v+c.y_m,0)/a.length);sz.push(10);st.push('Saha '+site);}
traces.push({type:'scatter3d',mode:'markers+text',x:sx,y:sy,z:sz,text:st,textposition:'top center',marker:{size:5,symbol:'diamond',color:'#183b62'},name:'Sahalar'});
for(const c of cells){let col=c.cell===3?'#ed792b':c.cell===14?'#008d80':'#8a9aab';traces.push({type:'scatter3d',mode:'lines',x:[c.x_m,c.x_m+12*Math.cos(c.bearing_rad)],y:[c.y_m,c.y_m+12*Math.sin(c.bearing_rad)],z:[c.z_m,c.z_m],line:{color:col,width:c.cell===3||c.cell===14?6:3},name:'Hücre '+c.cell,showlegend:false});}
const iUE=traces.length;traces.push({type:'scatter3d',mode:'markers',x:[],y:[],z:[],text:[],marker:{size:3,color:'#617b91'},name:'UE'});
const iSelected=traces.length;traces.push({type:'scatter3d',mode:'markers+text',x:[],y:[],z:[],text:['IMSI 21'],textposition:'top center',marker:{size:7,color:'#c33255'},name:'Seçili UE'});
const iLink=traces.length;traces.push({type:'scatter3d',mode:'lines',x:[],y:[],z:[],line:{color:'#c33255',width:6},name:'Kayıtlı serving bağlantısı'});
const layout={title:'Kayıtlı 30 saniyelik deneyin 3B yeniden oynatımı',scene:{xaxis:{title:'X (m)',range:[-245,245]},yaxis:{title:'Y (m)',range:[-245,245]},zaxis:{title:'Yükseklik (m)',range:[0,45]},aspectmode:'manual',aspectratio:{x:1,y:1,z:.3},camera:{eye:{x:1.4,y:-1.7,z:1.25}}},margin:{l:0,r:0,t:50,b:0},uirevision:'fixed'};
let idx=times.indexOf(2340000000),timer=null; const slider=document.getElementById('time'); slider.max=times.length-1;
function update(n){idx=Math.max(0,Math.min(times.length-1,n));let f=frames[times[idx]],u=f.find(a=>a[0]===21),c=bycell[u[4]],others=f.filter(a=>a[0]!==21);slider.value=idx;document.getElementById('label').textContent=`t = ${(times[idx]/1e9).toFixed(2)} s | IMSI 21 serving hücre: ${u[4]}`;
Plotly.restyle('plot',{x:[others.map(a=>a[1])],y:[others.map(a=>a[2])],z:[others.map(a=>a[3])],text:[others.map(a=>'IMSI '+a[0])]},[iUE]);
Plotly.restyle('plot',{x:[[u[1]]],y:[[u[2]]],z:[[u[3]]]},[iSelected]);
Plotly.restyle('plot',{x:[[u[1],c.x_m]],y:[[u[2],c.y_m]],z:[[u[3],c.z_m]]},[iLink]);}
Plotly.newPlot('plot',traces,layout,{responsive:true}).then(()=>update(idx));slider.oninput=()=>update(+slider.value);
document.getElementById('play').onclick=()=>{if(timer)return;timer=setInterval(()=>{if(idx>=times.length-1){clearInterval(timer);timer=null;}else update(idx+1)},20)};
document.getElementById('pause').onclick=()=>{clearInterval(timer);timer=null};
document.getElementById('before').onclick=()=>update(times.indexOf(2340000000));document.getElementById('after').onclick=()=>update(times.indexOf(2380000000));'''.replace('DATA',data,1)
html='<!doctype html><html lang="tr"><meta charset="utf-8"><title>3B deney tekrarı</title><style>body{font-family:Arial;margin:12px;color:#183b62}#plot{height:80vh}input{width:55%}button{margin:4px}</style><h2>GuardedTwin  |  Kayıtlı simülasyonun 3B tekrarı</h2><p>IMSI 21, hücre 3 → 14. Ölçüm örnekleri 20 ms aralıklıdır. Bu görünüm kayıtlı verilerin yeniden oynatımıdır.</p><button id="play">Oynat</button><button id="pause">Duraklat</button><button id="before">Öncesi</button><button id="after">Sonrası</button><input type="range" id="time" min="0" step="1"><span id="label"></span><div id="plot"></div><script>'+get_plotlyjs()+'</script><script>'+script+'</script></html>'
(p/'tekrar_3b.html').write_text(html)
print('HTML bytes',len(html.encode()))
