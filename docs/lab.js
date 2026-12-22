"use strict";
const $ = id => document.getElementById(id);
const gh = "https://github.com/armindocachada/working-with-pandas-series/";
const file = path => gh + (path.includes(".")?"blob":"tree") + "/main/" + encodeURI(path);
const run = path => "https://mybinder.org/v2/gh/armindocachada/working-with-pandas-series/main?urlpath=lab/tree/"+encodeURI(path);
const icon = path => '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+path+'"/></svg>';
const chapters = [
["00:36","The virtual tunnel","Smooth vs. blunt edge","M3 7c6-1 12-6 14-2s-2 5-4 3M2 12h18m-18 4c9 0 10 7 15 4 2-2 0-5-2-4","What happens if we cut the wing short?","Play the 12-second Blender replay or jump between profiles. The cyan and orange trails follow simulated air from opposite sides of the wing. Watch the space behind the flat edge. The fan and glass are scenery.","simulator","Solver & Blender add-on"],
["01:55","From a dot to a wing","Vertices, edges and faces","M12 2 22 7 12 12 2 7Zm-10 5v10l10 5 10-5V7M12 12v10","How do you build a wing from one point?","Step through a simplified view of the mesh. The Blender scripts use a 48-point outline and stretch it to a span of six Blender units. The wing in this drawing is a geometry example.","blender","Blender scripts"],
["04:35","Ice and spoilers","Four profiles, one probe","M12 2v20M4 7l16 10M4 17 20 7M9 4l3 3 3-3M9 20l3-3 3 3M3 10l4-1-1-4M18 19l-1-4 4-1","Can the same ridge change the result?","Choose a shape, then move through the 1,001 readings at the gold probe. Negative means air is moving locally upstream. The ridges are fixed shapes. Changing grid size lets you check how sensitive the result is to resolution.","ice","Experiment & CSV files"],
["11:15","Air or wing?","Inside the solver grid","M3 3h18v18H3ZM3 9h18M3 15h18M9 3v18M15 3v18","Where does the centre of the square fall?","Select a square or move the sliders. If the centre falls inside the outline, the solver marks that cell as solid. Try a square crossing the boundary. This enlarged grid uses fewer cells than the calculation.","simulator/wind_tunnel.py","See the mask code"],
["23:57","Inside the CSV","Missing values and retries","M3 4h18v16H3ZM3 9h18M3 14h18M10 9v11","Why are there more rows than tests?","The starter table below the filters contains 15 synthetic rows. The separate, larger study has 15,000 planned tests, 221 extra attempts and 92 duplicate exports. Rebuild it with follow_numbers.py. The forces come from a simplified model.","course/follow_numbers.py","Rebuild the dataset"],
["26:44","Follow the wake","Align two signals","M2 12h4l4-9 4 18 4-9h4","Did both probes see the swirl at once?","Shift the near signal to the right until the two curves line up. The chart compares vertical velocity divided by inlet speed in the blunt-wing 3D run. One sample is 0.1 chord travel times. Does the best shift change in the second half?","wake/Follow the wake.ipynb","Open the notebook"]
];
const viewer=$("viewer");
const key="wind-series-v1";
let done=[];
try{done=JSON.parse(localStorage.getItem(key)||"[]").filter(i=>Number.isInteger(i)&&i>=0&&i<6)}catch{}
let current=0;
function rail(){
 $("count").textContent=done.length+" / 6 complete";
 document.querySelector(".meter div").style.width=100*done.length/6+"%";
 $("chapters").innerHTML=chapters.map(([t,title,sub,s],i)=>'<button class="chapter '+(i===current?'selected ':'')+(done.includes(i)?'done':'')+'" aria-pressed="'+(i===current)+'">'+icon(s)+'<span><b>'+title+'</b><small>'+sub+'</small></span><time>'+(done.includes(i)?'✓ ':'')+t+'</time></button>').join("");
 [...$("chapters").children].forEach((b,i)=>b.onclick=()=>{show(i);$("chapters").children[i].focus({preventScroll:true})});
 $("chapters").scrollLeft=$("chapters").children[current].offsetLeft-$("chapters").children[0].offsetLeft;
 try{localStorage.setItem(key,JSON.stringify(done))}catch{}
}
function completeButton(){
 $("complete").textContent=done.includes(current)?"✓ Completed":"Mark complete";
 $("complete").setAttribute("aria-pressed",done.includes(current))
}
function show(i){
 current=i;rail();
 const [,,,,question,note,path,label]=chapters[i];
 $("details").innerHTML='<h3>'+question+'</h3><p>'+note+'</p><div class="links"><a class="cta" href="'+file(path)+'">'+label+' ↗</a>'+(i===5?'<a href="'+run(path)+'">Run online ↗</a>':'')+'<button id="complete"></button></div>';
 completeButton();
 $("complete").onclick=()=>{done=done.includes(i)?done.filter(j=>i!==j):[...done,i];rail();completeButton()};
 viewer.innerHTML='<div class="pane"><div class="eyebrow">'+chapters[i][2].toUpperCase()+'</div><div id="options" class="switch"></div><div id="visual"></div><div id="metric" class="metric" aria-live="polite"></div><div id="controls" class="controls"></div></div>';
 [video,mesh,ice,grid,table,wake][i]();
}
$("reset").onclick=()=>{done=[];rail();completeButton()};
function video(){
 viewer.innerHTML='<video id="film" muted playsinline preload="metadata" poster="assets/tunnel.jpg" src="assets/tunnel.mp4" aria-label="Silent Blender render comparing smooth and blunt trailing edges"></video><span class="tag" id="tag">3D REPLAY · SMOOTH</span><div class="ctrl"><button id="play"></button><input type="range" aria-label="Replay position in seconds" min="0" max="12" step=".04" value="0" id="seek"><span id="clock"></span><button id="expand" aria-label="Full screen">'+icon("M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6")+'</button></div>';
 const v=$("film");
 $("details").insertAdjacentHTML("afterbegin",'<div class="switch" style="margin:0 0 18px"><button id="smooth">Smooth edge</button><button id="blunt">Blunt edge</button><button id="speed">1× speed</button></div>');
 function update(){
  const s=v.currentTime<6;
  $("tag").textContent="3D REPLAY · "+(s?"SMOOTH":"BLUNT");
  $("smooth").setAttribute("aria-pressed",s);$("blunt").setAttribute("aria-pressed",!s);
  $("seek").value=v.currentTime;
  $("clock").textContent="0:"+String(Math.floor(v.currentTime)).padStart(2,"0")+" / 0:12";
  $("play").innerHTML=icon(v.paused?"M6 3 20 12 6 21Z":"M7 4v16M17 4v16");
  $("play").setAttribute("aria-label",v.paused?"Play":"Pause");
 }
 function toggle(){if(v.paused)v.play().catch(()=>v.controls=true);else v.pause()}
 $("speed").onclick=()=>{v.playbackRate=v.playbackRate===1?.5:1;$("speed").textContent=v.playbackRate+"× speed"};
 $("smooth").onclick=()=>{v.pause();v.currentTime=4.8};
 $("blunt").onclick=()=>{v.pause();v.currentTime=7.2};
 $("play").onclick=v.onclick=toggle;
 $("seek").oninput=e=>v.currentTime=+e.target.value;
 $("expand").onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else if(viewer.requestFullscreen)viewer.requestFullscreen();else v.webkitEnterFullscreen?.()};
 v.ontimeupdate=v.onplay=v.onpause=v.onseeked=update;update()
}
const svg=(height,body,label)=>'<svg role="img" aria-label="'+label+'" viewBox="0 0 760 '+height+'">'+body+'</svg>';
const line=(pts,color="#66dcff",width=3)=>'<polyline fill="none" stroke="'+color+'" stroke-width="'+width+'" points="'+pts.join(' ')+'"/>';
const dot=(x,y,r=6,c="#ffd35c")=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>';
const text=(x,y,s,c="#d3e7ff")=>'<text fill="'+c+'" x="'+x+'" y="'+y+'" font-size="19">'+s+'</text>';
function select(labels,start,cb){
 $("options").innerHTML=labels.map(x=>'<button>'+x+'</button>').join('');
 const btns=[...$("options").children];
 btns.forEach((b,i)=>b.onclick=()=>{btns.forEach((q,k)=>q.setAttribute('aria-pressed',k===i));cb(i)});btns[start].onclick()
}
const slider=(id,name,max,v)=>'<label for="'+id+'">'+name+'</label><input type="range" min="0" max="'+max+'" value="'+v+'" id="'+id+'">';
function mesh(){
 select(["Vertex","Edge","Face","Profile","Extrude"],0,i=>{
 let pts=[[80,174],[516,156],[326,243]].slice(0,i+1),body='';
 if(i>=3)pts=Array.from({length:48},(_,j)=>{const [x,y]=data.profile[Math.floor(j*data.profile.length/48)];return [67+430*x,194-440*y]});
 if(i===4){
 let back=pts.map(([x,y])=>[x+187,y-90]);
 body+=line([...back,back[0]]);
 pts.forEach((p,j)=>body+=line([p,back[j]],'#498fae',1.7))
 }
 if(i>=2)body+='<polygon fill="#1d4766" stroke="#67ddfa" stroke-width="3" points="'+pts.join(' ')+'"/>';
 if(i===1)body+=line(pts);
 pts.forEach(([x,y])=>body+=dot(x,y,i<3?8:3));
 $("visual").innerHTML=svg(286,body,"Mesh construction step "+(i+1));
 $("metric").textContent=["One point in space","Two connected vertices","A face enclosed by three edges","An outline sampled at 48 points","A second outline adds span"][i];
 $("controls").innerHTML='<pre>'+["bm.verts.new((-1.6, 0, 0))","bm.edges.new((a, b))","bm.faces.new((a, b, c))","bm.faces.new(outline)","bpy.ops.mesh.extrude_region_move()"][i]+'</pre>'
 })
}
function ice(){
 $("controls").innerHTML=slider("sample","Sample",1000,0)+'<select id="res" aria-label="Cells per chord"><option>128</option><option>96</option></select>';
 select(["Clean","Forward ridge","Aft ridge","Spoiler"],0,i=>{
 const s=data.ice[["clean","ridge","aft","spoiler"][i]];
 const path=s.path.map(([x,y])=>[(58+635*x).toFixed(2),(180-635*y).toFixed(2)]);
 function draw(){
 const u=s.u[$("res").value],k=+$("sample").value,avg=u.reduce((a,b)=>a+b)/u.length;
 const xp=58+635*.9,yp=180-635*.18;
 let b='<polygon points="'+path.join(" ")+'" fill="#91dffc33" stroke="#81deff" stroke-width="3"/>'+dot(xp,yp,8)+text(xp-38,yp-22,"Probe","#ffd35c");
 b+=line([[58,358],[693,358]],"#557084",1)+text(30,364,"0");
 b+=line(u.map((v,j)=>[58+.635*j,358-78*v]),"#63dffa",2)+dot(58+.635*k,358-78*u[k]);
 $("visual").innerHTML=svg(392,b,"Cross-section and horizontal air speed at the fixed probe");
 $("metric").textContent="Sample "+(k+1)+" of 1,001   ·   "+(100*u[k]).toFixed(1)+"% of inlet speed   ·   Mean "+(100*avg).toFixed(1)+"%";
 }
 $("sample").oninput=$("res").onchange=draw;draw()
 })
}
function grid(){
 const nx=20,ny=10;
 $("controls").innerHTML=slider('col','Column',19,6)+slider('row','Row',9,3);
 let cells='',solid=[];
 for(let j=0;j<ny;j++){
  let y=(4.5-j)/18,cross=[];
  data.profile.forEach(([a,b],k,p)=>{let [c,d]=p[(k+1)%p.length];if((b>y)!=(d>y))cross.push(a+(y-b)*(c-a)/(d-b))});
  for(let i=0;i<nx;i++){
   let yes=cross.filter(x=>x<=(i-.5)/18).length%2;
   solid.push(yes);
   cells+='<rect x="'+i*38+'" y="'+j*38+'" width="38" height="38" stroke="#294761" fill="'+(yes?'#20638a':'#0b1d32')+'"/>'+dot(i*38+19,j*38+19,3,yes?'#e6f7ff':'#46718a')
  }
 }
 cells+=line(data.profile.map(([x,y])=>[38+684*x,190-684*y]),'#def7ff',2);
 function draw(){
 let i=+$('col').value,j=+$('row').value;
 $('visual').innerHTML=svg(380,cells+'<rect x="'+(i*38+2)+'" y="'+(j*38+2)+'" width="34" height="34" fill="none" stroke="#ffd35c" stroke-width="4"/>'+dot(i*38+19,j*38+19,6),"Air and solid cells");
 $('metric').textContent='Column '+(i+1)+'  ·  Row '+(j+1)+'  ·  '+(solid[i+j*nx]?'WING  /  centre inside':'AIR  /  centre outside');
 }
 $('visual').onclick=e=>{
 const r=$('visual').querySelector('svg').getBoundingClientRect();
 $('col').value=Math.floor(nx*(e.clientX-r.left)/r.width);$('row').value=Math.floor(ny*(e.clientY-r.top)/r.height);draw()
 };
 $('col').oninput=$('row').oninput=draw;draw()
}
function table(){
 $('controls').innerHTML='<label><input type="checkbox" id="missing"> Only missing readings</label>';
 select(['All wings','Rectangular','Tapered','Elliptical'],0,i=>{
 function draw(){
 const rows=data.table.filter(r=>(!i||r.wing_design===['','Rectangular','Tapered','Elliptical'][i])&&(!$('missing').checked||!r.drag_n||!r.lift_n));
 $('visual').innerHTML='<div class="scroll"><table><thead><tr><th>Wing</th><th>Angle (°)</th><th>Speed (m/s)</th><th>Lift (N)</th><th>Drag (N)</th><th>Status</th></tr></thead><tbody>'+rows.map(r=>'<tr>'+Object.values(r).map(v=>v?'<td>'+v+'</td>':'<td class="warn">NaN</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 $('metric').textContent=rows.length+' of 15 rows  ·  '+rows.filter(r=>!r.drag_n).length+' missing drag reading(s)';
 }
 $('missing').onchange=draw;draw()
 })
}
function wake(){
 $('controls').innerHTML=slider('lag','Shift near signal',10,0)+'<button id="best">Find best shift</button>';
 select(['All samples','Second half'],0,i=>{
 const a=data.probes.slice(i?81:0),near=a.map(r=>+r.near),far=a.map(r=>+r.far);
 const sum=a=>a.reduce((x,y)=>x+y,0);
 const centre=a=>{let m=sum(a)/a.length;return a.map(x=>x-m)};
 const norm=x=>Math.sqrt(sum(x.map(v=>v*v)));
 const score=k=>{let x=centre(near.slice(0,a.length-k)),y=centre(far.slice(k));return sum(x.map((v,j)=>v*y[j]))/(norm(x)*norm(y))};
 const scores=Array.from({length:11},(_,k)=>score(k)),best=scores.indexOf(Math.max(...scores));
 function draw(){
 const k=+$('lag').value;
 let b=text(20,28,'Near probe + '+k+' rows','#67ddfa')+text(330,28,'Far probe','#ffd35c');
 for(let v of [-.3,0,.3])b+=line([[65,178-v*320],[730,178-v*320]],'#416386',1)+text(12,183-v*320,v.toFixed(1));
 const curve=(s,k,c)=>line(s.slice(0,a.length-k).map((v,j)=>[65+665*(j+k)/(a.length-1),178-v*320]),c);
 b+=curve(near,k,'#67ddfa')+curve(far,0,'#ffd35c')+text(64,338,(+a[0].time).toFixed(1))+text(289,338,'Chord travel times')+text(686,338,'48.0');
 $('visual').innerHTML=svg(356,b,"Two vertical velocity signals over simulation time");
 $('metric').textContent='Shift '+k+' rows · Correlation '+scores[k].toFixed(4)+(k===best?' · Best match in this range':'')
 }
 $('lag').oninput=draw;$('best').onclick=()=>{$('lag').value=best;draw()};draw()
 })
}
const questions=[
 ['Can we trust our data?','Read a CSV and check missing values','After runs.head(3), what is runs.shape?',['(3, 6)','(15, 6)','(6, 15)'],1,'The preview returns three rows. The original table still has 15 rows and six columns.'],
 ['Cleaning messy data','Duplicates, missing readings and units','Two identical rows share a run ID. What should we check first?',['Whether the export copied a row','Which wing won','The average angle'],0,'Compare the entire row and the run ID. A genuine second attempt should have its own ID.'],
 ['Finding what matters','Filter, sort and inspect runs','How can you keep only the runs at 20 m/s?',['runs.head(20)','runs.sort_values("airspeed_mps")','runs.loc[runs.airspeed_mps.eq(20)]'],2,'The Boolean condition selects matching rows after unit conversion.'],
 ['Creating new insights','Derive a ratio from two columns','Which reading breaks a lift-to-drag ratio?',['A speed of 20 m/s','Zero drag','An angle of zero degrees'],1,'Division by zero makes the ratio undefined. Flag the reading before calculating it.'],
 ['When averages lie','Compare groups and test sensitivity','What could distort a comparison of average drag?',['One design is missing a high-angle reading','The rows are sorted by name','The index starts at zero'],0,'Different coverage can make an average misleading. Compare the same test conditions.'],
 ['Combining datasets','Join two batches to a design table','Which join keeps every test, even without matching geometry?',['Inner join','Right join to the geometry table','Left join from the test table'],2,'A left join from tests preserves unmatched runs so you can inspect the gaps.']
];
function lesson(i){
 const [title,sub,q,opts,correct,why]=questions[i];
 const path="course/"+data.lessons[i];
 [...$('booklist').children].forEach((x,j)=>{x.classList.toggle('selected',i===j);x.setAttribute('aria-pressed',i===j)});
 $('exercise').innerHTML='<div class="eyebrow">QUICK CHECK &nbsp; / &nbsp; 0'+(i+1)+'</div><h3>'+q+'</h3>'+opts.map((o,n)=>'<button class="answer">'+String.fromCharCode(65+n)+' &nbsp; '+o+'</button>').join('')+'<p id="feedback" role="status"></p><div class="links"><a class="cta" href="'+file(path)+'">View notebook ↗</a><a href="'+run(path)+'">Run online ↗</a>'+(i?'':'<a href="'+file("course/01 - Solutions.ipynb")+'">Solutions ↗</a>')+'</div>';
 const buttons=document.querySelectorAll('.answer');
 buttons.forEach((b,k)=>b.onclick=()=>{buttons.forEach(x=>x.className='answer');b.classList.add(k===correct?'correct':'wrong');$('feedback').textContent=k===correct?'Correct. '+why:'Try again. '+sub+'.'})
}
$('booklist').innerHTML=questions.map(([title,sub],i)=>'<button class="lesson"><span class="step">0'+(i+1)+'</span><span><b>'+title+'</b><small>'+sub+'</small></span></button>').join('');
[...$('booklist').children].forEach((b,i)=>b.onclick=()=>{lesson(i);if(innerWidth<=1000)$('exercise').scrollIntoView({block:'nearest'})});
function section(){
 const books=$('notebooks').getBoundingClientRect().top < window.innerHeight*.5;
 document.querySelectorAll('nav a').forEach((a,i)=>a.classList.toggle('current',Boolean(i)===books))
}
lesson(0);show(0);section();
window.addEventListener('scroll',section,{passive:true});
