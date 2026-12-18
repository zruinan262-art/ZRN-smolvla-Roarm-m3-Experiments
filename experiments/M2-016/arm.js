function arm(canvas){
 const gl=canvas.getContext("webgl",{antialias:true,preserveDrawingBuffer:true}),C=canvas
 let yaw=.29,pitch=.61,zoom=.88,drag
 const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
 const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0)
 let right,up,eye,unit
 function project(p){let a=sub(p,[.102,0,.13]);return [C.width/2+dot(a,right)*unit,C.height/2-dot(a,up)*unit]}
 let render
 if(gl){
 const pr=gl.createProgram()
 function shader(type,src){let s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));gl.attachShader(pr,s)}
 shader(gl.VERTEX_SHADER,'attribute vec3 p,n;uniform mat4 m;uniform vec3 R,U,E,col; varying vec3 c; void main(){vec3 w=(m*vec4(p,1.)).xyz-vec3(.102,0.,.13);gl_Position=vec4(dot(w,R),dot(w,U),-dot(w,E),1.);vec3 N=normalize(mat3(m)*n);float f=.6+.45*max(0.,dot(N,normalize(vec3(-.35,-.6,1.))))+.16*abs(dot(N,E));c=col*f;}')
 shader(gl.FRAGMENT_SHADER,'precision mediump float; varying vec3 c;void main(){gl_FragColor=vec4(c,1.);}')
 gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pr));gl.useProgram(pr)
 const loc=k=>gl.getUniformLocation(pr,k),uniform=(k,x)=>gl.uniform3fv(loc(k),x),I=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
 const buffers=scene.mesh.map((s,i)=>new Float32Array(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer))
 buffers.push(new Float32Array([-.045,-.42,0,.52,-.42,0,.52,.38,0,-.045,-.42,0,.52,.38,0,-.045,.38,0]))
 const meshes=buffers.map(a=>{
  let f=new Float32Array(a.length*2)
  for(let j=0;j<a.length;j+=9){
   const p=a.slice(j,j+3),n=cross(sub(a.slice(j+3,j+6),p),sub(a.slice(j+6,j+9),p))
   for(let k=0;k<3;k++){f.set(a.slice(j+3*k,j+3*k+3),j*2+k*6);f.set(n,j*2+k*6+3)}
  }
  const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,f,gl.STATIC_DRAW)
  return [b,a.length/3]
 })
 gl.enable(gl.DEPTH_TEST);gl.clearColor(.92,.95,.965,1)
 render=(v,layout)=>{
  gl.viewport(0,0,C.width,C.height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT)
  uniform("R",right.map(x=>x*unit*2/C.width));uniform("U",up.map(x=>x*unit*2/C.height));uniform("E",eye)
  meshes.forEach(([b,count],j)=>{
   gl.bindBuffer(gl.ARRAY_BUFFER,b)
   for(const [k,o] of [['p',0],['n',12]]){let a=gl.getAttribLocation(pr,k);gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,3,gl.FLOAT,false,24,o)}
   gl.uniformMatrix4fv(loc('m'),false,v.m[j]||I)
   const key=layout=='D'&&j>=7&&j<=9?[9,7,8][j-7]:j
   uniform('col',(scene.palette[key]||[211,189,147]).map(x=>x/255))
   gl.drawArrays(gl.TRIANGLES,0,count)
  })
 }
 }
 let state
 function show(v,path,color,layout){
  state=[v,path,color,layout]
  let {cos,sin}=Math
  right=[cos(yaw),sin(yaw),0];eye=[sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)];up=cross(eye,right);unit=C.width/zoom
  if(render)render(v,layout)
  const ov=C.nextElementSibling,g=ov.getContext('2d');g.clearRect(0,0,C.width,C.height)
  function line(pts,w,c){g.strokeStyle=c;g.lineWidth=w;g.beginPath();pts.forEach((p,i)=>i?g.lineTo(...project(p)):g.moveTo(...project(p)));g.stroke()}
  if(!render){
   const pts=v.m.map(m=>m.slice(12,15));line([...pts.slice(0,6),v.tcp],14,'#193f56')
   line([pts[6],v.tip],7,'#d77526')
   for(let [i,p] of [...(v.pos||scene.balls),...scene.baskets].entries()){
    let [x,y]=project(p);g.fillStyle=(layout==='D'?['blue','red','green']:['red','green','blue'])[i]||'#fff'
    if(i<3){g.beginPath();g.arc(x,y,.022*unit,0,7);g.fill()}else{g.strokeRect(x-35,y-24,70,48)}
   }
   g.fillStyle='#385566';g.fillText('WebGL 不可用 · FK 骨架',12,24)
  }
  line(path,4,color);let [x,y]=project(v.tcp);g.fillStyle=color;g.beginPath();g.arc(x,y,6,0,7);g.fill()
 }
 C.parentNode.onpointerdown=e=>{drag=[e.clientX,e.clientY,yaw,pitch];C.parentNode.setPointerCapture(e.pointerId)}
 C.parentNode.onpointermove=e=>{if(drag){yaw=drag[2]+(e.clientX-drag[0])/135;pitch=Math.max(.04,Math.min(1.54,drag[3]+(e.clientY-drag[1])/145));show(...state)}}
 C.parentNode.onlostpointercapture=()=>drag=null
 C.parentNode.onwheel=e=>{e.preventDefault();zoom=Math.min(1.5,Math.max(.38,zoom+e.deltaY*.0005));show(...state)}
 return show
}
