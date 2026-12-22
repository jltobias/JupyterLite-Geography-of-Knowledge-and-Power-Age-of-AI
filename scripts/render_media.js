// Offline artwork for the atlas. Natural Earth 1:110m land and CC0 Maki paths.
const canvas = document.createElement("canvas");
const c = canvas.getContext("2d", { alpha:false });
const navy = "#102d3d", sea = "#16495a", ink = "#112e40", green = "#056762";
const gold = "#f0b560", coral = "#b3422b", paper = "#faf6e9", mint = "#a9d2bc";
let current, paths, coast;
function setup(icons, land) {
  paths = Object.fromEntries(Object.entries(icons).map(([name,d])=>[name,new Path2D(d)]));
  coast = new Path2D();
  for (const {geometry:g} of land.features) {
    for (const poly of g.type === "Polygon" ? [g.coordinates] : g.coordinates) {
      for (const ring of poly) {
        coast.moveTo(ring[0][0], -ring[0][1]);
        for (const [x,y] of ring) coast.lineTo(x,-y);
        coast.closePath();
      }
    }
  }
}
function prepare(s) {
  current=s;
  if (!s.rows.every(r=>paths[r.icon])) throw Error("Missing symbol for "+s.id);
  if (s.examples.length) {
    // Fit the comparison to the same viewing centers as the individual cases.
    const mean = key => s.examples.reduce((sum,p)=>sum+p[key],0)/s.examples.length;
    s.lon=mean("lon");
    s.lat=mean("lat");
    s.extent=Math.max(...s.examples.map(p=>Math.hypot(p.lon-s.lon,p.lat-s.lat)));
  }
}
function rect(x,y,w,h,color) {
  c.fillStyle=color;
  c.fillRect(x,y,w,h);
}
function circle(x,y,r,fill,stroke,width=1) {
  c.beginPath();
  c.arc(x,y,r,0,Math.PI*2);
  if (fill) { c.fillStyle=fill; c.fill(); }
  if (stroke) { c.lineWidth=width; c.strokeStyle=stroke; c.stroke(); }
}
function icon(name,x,y,r,color) {
  c.save();
  c.translate(x-r,y-r);
  c.scale(2*r/15,2*r/15);
  c.fillStyle=color;
  c.fill(paths[name],"evenodd");
  c.restore();
}
function text(value,x,y,size,color,wide,lines=1,face="bold Arial",align="left") {
  let parts;
  do {
    c.font=face.replace(" ", " "+size+"px ");
    parts=[""];
    for (const word of value.split(" ")) {
      const phrase=(parts.at(-1)+" "+word).trim();
      if (parts.at(-1) && c.measureText(phrase).width>wide) parts.push(word);
      else parts[parts.length-1]=phrase;
    }
    if (parts.length<=lines && parts.every(line=>c.measureText(line).width<=wide)) break;
    size--;
  } while (size>10);
  c.fillStyle=color;
  c.textAlign=align;
  c.textBaseline="top";
  parts.forEach((p,i)=>c.fillText(p,x,y+Math.round(size*1.23)*i));
}
function map(x,y,r,t,part) {
  const s = current;
  circle(x,y,r,sea);
  c.save();
  c.clip();
  c.translate(x,y);
  const scale = s.examples.length ? .76*r/s.extent : (0.85 + t*2.1)*r/120;
  c.scale(scale,scale);
  c.translate(-s.lon,s.lat);
  for (const dx of [-360,0,360]) {
    c.save();
    c.translate(dx,0);
    c.fillStyle=mint;
    c.fill(coast,"evenodd");
    c.lineWidth=0.65/scale;
    c.strokeStyle="#f8edd4";
    c.stroke(coast);
    c.restore();
  }
  for (let i=-540;i<=540;i+=15) rect(i,-90,0.7/scale,180,"#54959b88");
  for (let j=-90;j<=90;j+=15) rect(-540,j,1080,0.7/scale,"#54959b88");
  c.restore();
  circle(x,y,r,null,"#c5dec7",1.5);
  circle(x,y,r+8,null,"#558089");
  for (let i=0;i<72;i++) {
    c.save();
    c.translate(x,y);
    c.rotate(i*Math.PI/36);
    rect(-.7,r+4,1.4,i%9===0?12:4,i%9===0?gold:"#628b90");
    c.restore();
  }
  if (s.examples.length) {
    for (const [i,p] of s.examples.entries()) {
      const px=x+(p.lon-s.lon)*scale, py=y-(p.lat-s.lat)*scale;
      const focus=i===part, size=focus?16:12;
      if (focus) circle(px,py,22+(1-t)*12,null,coral,2);
      circle(px,py,size,focus || !s.examples[part] ? coral : navy,paper,2);
      text(String(i+1),px,py-size*.65,size*1.2,paper,size*2,1,"bold Arial","center");
    }
  } else {
    circle(x,y,14+(1-t)*40,null,coral,2);
    circle(x,y,8,coral,paper,3);
  }
}
function start(w,h) {
  canvas.width=w;
  canvas.height=h;
  rect(0,0,w,h,paper);
}
function imageData() { return canvas.toDataURL().split(",")[1]; }
function plate() {
  const s=current;
  start(1440,900);
  rect(0,0,1440,254,navy);
  rect(0,254,1440,6,gold);
  map(1250,127,98,1);
  text(s.date.toUpperCase()+"   /   "+s.place.toUpperCase(),66,46,25,gold,1030);
  text(s.title,64,97,53,paper,1030,2,"normal Georgia");
  rect(64,380,1310,3,"#9ab9ae");
  for (const [i,row] of s.rows.entries()) {
    const x = 64 + i*450;
    circle(x+68,380,75,paper);
    circle(x+68,380,64,i===1?coral:green);
    icon(row.icon,x+68,380,35,paper);
    rect(x+333,333,66,46,paper);
    text("0"+(i+1),x+348,334,28,green,55);
    text(row.label,x,494,36,ink,410,1,"bold Georgia");
    text(row.value,x,559,30,ink,403,4,"normal Arial");
  }
  rect(65,748,1310,2,"#9ab9ae");
  text(s.type==="Scenario"?"IMAGINED CASE":"EVIDENCE LIMIT",65,788,21,coral,217);
  text(s.refs.join("  ·  "),65,830,21,green,217);
  text(s.limit,310,781,29,ink,1060,s.credit ? 2 : 3,"italic Georgia");
  if (s.credit) text(s.credit,65,867,18,green,1310,1,"normal Arial");
  return imageData();
}
function frame(part,t) {
  const s=current;
  const done=1-Math.pow(1-t,3);
  rect(0,0,960,540,paper);
  rect(0,0,410,540,navy);
  rect(410,0,5,540,gold);
  text(s.date.toUpperCase(),205,33,19,gold,354,1,"bold Arial","center");
  map(205,245,148,s.examples.length || part===0 ? done : 1,part);
  text(s.place,205,444,23,paper,370,2,"normal Georgia","center");
  const row=s.rows[part];
  const last = part === 3;
  const tone = last ? coral : green;
  text(s.type==="Scenario"?"IMAGINED SCENARIO":s.title,454,28,19,tone,469,2);
  for (let i=0;i<4;i++) rect(454+117*i,73,104,5,i<=part?tone:"#ccd8cd");
  c.save();
  c.globalAlpha=part===0 ? 1 : 0.25+0.75*done;
  const delta=part===0 ? 0 : (1-done)*26;
  circle(506+delta,171,48,tone);
  icon(last?"information":row.icon,506+delta,171,26,paper);
  text(last?"Evidence limit":row.label,579+delta,148,34,tone,338,1,"bold Georgia");
  text(last?s.limit:row.value,452,251+delta,36,ink,467,5,"normal Georgia");
  c.restore();
  text(s.refs.join("   /   "),454,486,17,green,420);
  if (s.credit) {
    rect(0,509,960,31,navy);
    text(s.credit,480,517,15,paper,932,1,"normal Arial","center");
  }
  return imageData();
}
function sequence(part,n) {
  start(960,540);
  return Array.from({length:n},(_,i)=>frame(part,i/(n-1)));
}
