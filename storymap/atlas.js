// The introduction compares three stops. Each dated stop has one viewing center.
import {initTabs, showPanel, selectedTab} from "./panels.js";
const $ = id => document.getElementById(id);
const canvas = document.querySelector("canvas");
const ctx = canvas.getContext("2d");
const rad = Math.PI / 180;
const wrap = x => ((x + 180) % 360 + 360) % 360 - 180;
const clamp = x => Math.max(-89, Math.min(89, x));
let stops, route, active, points, grid, globe = true, lon, lat, frame;
let withdrawal;

async function readJSON(path) {
  const result = await fetch(path);
  if (!result.ok) throw new Error("Cannot load " + path);
  return result.json();
}

// Paint land and the graticule once, then sample this texture for both views.
function texture(land) {
  const t = document.createElement("canvas");
  t.width = 3600;
  t.height = 1800;
  const c = t.getContext("2d");
  c.fillStyle = "#235867";
  c.fillRect(0, 0, t.width, t.height);
  c.fillStyle = "#c9d7bd";
  for (const {geometry} of land.features) {
    const polys = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
    for (const rings of polys) {
      c.beginPath();
      for (const ring of rings) {
        c.moveTo((ring[0][0] + 180) * 10, (90 - ring[0][1]) * 10);
        for (const [x, y] of ring) c.lineTo((x + 180) * 10, (90 - y) * 10);
        c.closePath();
      }
      c.fill("evenodd");
    }
  }
  c.fillStyle = "#75a7a65e";
  for (let x = 0; x < t.width; x += 150) c.fillRect(x, 0, 2, t.height);
  for (let y = 0; y < t.height; y += 150) c.fillRect(0, y, t.width, 2);
  return c.getImageData(0, 0, t.width, t.height).data;
}

function draw() {
  frame = null;
  if (!active || $("maps").hidden) return;
  const density = Math.min(devicePixelRatio, 1.6);
  const w = canvas.width = Math.round(canvas.clientWidth * density);
  const h = canvas.height = Math.round(canvas.clientHeight * density);
  const cx = w / 2, cy = h / 2 - 4 * density;
  const r = Math.min(w * .45, (h - 154 * density) / 2);
  const scale = active.examples ? Math.min(w / 170, (h - 155 * density) / 105)
    : Math.min(w / 90, (h - 155 * density) / 55);
  const sin = Math.sin(lat * rad), cos = Math.cos(lat * rad);
  const pixels = ctx.createImageData(w, h);
  const buf = pixels.data;
  // Invert an orthographic or plate carrée projection. Pixels outside the
  // sphere stay transparent. Shade with the visible surface normal.
  for (let j = 0; j < h; j++) {
    const y = (cy - j) / r;
    if (globe && Math.abs(y) > 1) continue;
    for (let i = 0; i < w; i++) {
      let north, east, light = 1;
      if (globe) {
        const x = (i - cx) / r, zz = 1 - x*x - y*y;
        if (zz < 0) continue;
        const z = Math.sqrt(zz);
        north = Math.asin(Math.max(-1, Math.min(1, y*cos + z*sin))) / rad;
        east = lon + Math.atan2(x, z*cos - y*sin) / rad;
        light = .65 + .37*z + .09*(y-x);
      } else {
        north = lat + (cy-j) / scale;
        if (Math.abs(north) > 90) continue;
        east = lon + (i-cx) / scale;
      }
      const p = 4 * (Math.min(1799, Math.floor((90-north)*10))*3600 +
        Math.floor((wrap(east)+180)*10));
      const k = 4 * (j*w+i);
      buf[k] = grid[p]*light;
      buf[k+1] = grid[p+1]*light;
      buf[k+2] = grid[p+2]*light;
      buf[k+3] = 255;
    }
  }
  ctx.putImageData(pixels, 0, 0);
  function circle(x,y,radius,color,fill=false) {
    ctx.beginPath();
    ctx.arc(x,y,radius,0,2*Math.PI);
    ctx.lineWidth = density*1.5;
    if (fill) { ctx.fillStyle=color; ctx.fill(); }
    else { ctx.strokeStyle=color; ctx.stroke(); }
  }
  if (globe) circle(cx,cy,r,"#94b6b3");
  points.forEach((point, i) => {
    const a = point.lat*rad, b = wrap(point.lon-lon)*rad;
    const behind = globe && sin*Math.sin(a) + cos*Math.cos(a)*Math.cos(b) < 0;
    const x = cx + (globe ? r*Math.cos(a)*Math.sin(b) : b/rad*scale);
    const y = cy - (globe ? r*(cos*Math.sin(a)-sin*Math.cos(a)*Math.cos(b)) : (point.lat-lat)*scale);
    if (active.examples) {
      const pin = $("examples").children[i];
      pin.hidden = behind || x < 0 || x > w || y < 0 || y > h;
      pin.style.left = x/density + "px";
      pin.style.top = y/density + "px";
    } else if (!behind) {
      circle(x,y,13*density,"#992b10");
      circle(x,y,8*density,"#fff5d7",true);
      circle(x,y,5.5*density,"#c84022",true);
    }
  });
}

function redraw() { if (!frame) frame = requestAnimationFrame(draw); }
function center() {
  const mean = key => points.reduce((sum, p) => sum + p[key], 0) / points.length;
  lat = mean("lat");
  lon = mean("lon");
  redraw();
}

function mapExamples() {
  const examples = $("examples");
  examples.replaceChildren();
  if (!active.examples) return;
  points.forEach((point, i) => {
    const pin = document.createElement("a");
    pin.href = "#" + new URLSearchParams({stop:point.id, view:globe ? "globe" : "map"});
    pin.textContent = i+1;
    const label = document.createElement("span");
    label.textContent = point.place.split(" · ")[0];
    pin.append(label);
    pin.setAttribute("aria-label", "Open " + point.place + " · " + point.title);
    examples.append(pin);
  });
}

function showPortrait(portrait) {
  $("portrait").hidden = !portrait;
  document.querySelector(".spread").classList.toggle("overview", !!portrait);
  if (!portrait) return;
  $("portrait-prompt").textContent = portrait.prompt;
  $("thinkers").replaceChildren(...portrait.thinkers.map(person => {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = "#stop=" + person.stop;
    link.title = "Visit the stop for " + person.name;
    const name = document.createElement("span");
    name.textContent = person.name + " ";
    const concept = document.createElement("strong");
    concept.textContent = person.concept;
    link.append(name, concept);
    item.append(link, person.question);
    return item;
  }));
}

// Chapters revisit dated stops in reading order. Keep one copy of each story
// so that maps, citations and media agree across the thematic and dated tours.
function initWithdrawal(tour) {
  $("tour-title").textContent = tour.title;
  $("tour-intro").textContent = tour.intro;
  withdrawal = tour.chapters.flatMap((chapter, index) => {
    const button = document.createElement("button");
    button.textContent = (index + 1) + " · " + chapter.title;
    button.onclick = () => go(chapter.stops[0].id);
    $("chapters").append(button);
    return chapter.stops.map(step => {
      const stop = stops.find(s => s.id === step.id);
      // The same source credit travels with this stop in every tour.
      if (step.records) stop.tracker = {...tour.tracker, records:step.records};
      return {...step, chapter:button, stop};
    });
  });
}

function showChapter(step) {
  $("timeline-key").hidden = !!step;
  for (const id of ["tour-guide", "tour-trace", "tour-key"]) $(id).hidden = !step;
  if (!step) return;
  for (const button of $("chapters").children) {
    if (button === step.chapter) button.setAttribute("aria-current","step");
    else button.removeAttribute("aria-current");
  }
  $("tour-note").textContent = step.note;
  const links = $("tour-records");
  links.replaceChildren();
  if (step.records) {
    const archive = document.createElement("a");
    archive.href = "../REFERENCES.html#A50";
    archive.textContent = "The Aid Report";
    links.append(archive);
  }
  for (const item of step.records || (step.link ? [step.link] : [])) {
    const a = document.createElement("a");
    a.href = item.url;
    a.textContent = item.id ? item.label + " · " + item.id : item.label;
    links.append(a);
  }
}

function update() {
  const query = new URLSearchParams(location.hash.slice(1));
  let theme = query.get("tour") || "All";
  if (![...$("theme").options].some(o => o.value === theme)) theme = "All";
  const id = query.get("stop");
  if (stops.some(s => s.id === id && s.theme === "Futures")) theme = "Futures";
  $("theme").value = theme;
  const thematic = theme === "Withdrawal";
  route = thematic ? withdrawal.map(step => step.stop) :
    stops.filter(s => theme === "All" ? s.theme !== "Futures" : s.theme === theme);
  const i = Math.max(0, route.findIndex(s => s.id === id));
  showChapter(thematic ? withdrawal[i] : null);
  const changed = active !== route[i];
  const leavingOverview = changed && active?.examples;
  active = route[i];
  if (changed) showPortrait(active.portrait);
  points = active.examples ? active.examples.map(key => stops.find(s => s.id === key)) : [active];
  globe = query.get("view") !== "map";
  mapExamples();
  $("flat").setAttribute("aria-pressed", !globe);
  $("globe").setAttribute("aria-pressed", globe);
  $("count").textContent = "Stop " + (i+1) + " of " + route.length;
  $("back").disabled = i === 0;
  $("next").disabled = i === route.length-1;
  $("back").onclick = () => go(route[i-1].id);
  $("next").onclick = () => go(route[i+1].id);
  const hadFocus = $("timeline").contains(document.activeElement);
  $("timeline").replaceChildren(...route.map((s,index) => {
    const btn = document.createElement("button");
    btn.textContent = thematic ? withdrawal[index].label : s.date;
    btn.title = thematic ? s.date + " · " + s.title : s.title;
    btn.setAttribute("aria-label", btn.textContent + " · " + btn.title);
    if (i === index) btn.setAttribute("aria-current","step");
    btn.onclick = () => go(s.id);
    return btn;
  }));
  const tick = $("timeline").children[i];
  $("timeline").scrollLeft = tick.offsetLeft - $("timeline").children[0].offsetLeft -
    ($("timeline").clientWidth - tick.offsetWidth)/2;
  if (hadFocus) tick.focus({preventScroll:true});
  $("kind").textContent = active.examples ? active.date :
    active.date + " · " + (theme === "Futures" ? "Imagined scenario" : active.type);
  for (const field of ["title","story","question","place"]) $(field).textContent = active[field];
  const citation = document.createElement("a");
  citation.href = "../REFERENCES.html#" + active.reading;
  citation.textContent = "[" + active.reading + "]";
  citation.setAttribute("aria-label", "Read source " + active.reading + " and its connection to this stop");
  $("context").replaceChildren(active.context + " ",citation);
  document.title = active.title + " · " +
    (thematic ? $("tour-title").textContent : "Geography of Knowledge and Power in the Age of AI");
  $("overview-reading").hidden = !active.examples;
  if (active.examples) $("overview-reading").href = "../REFERENCES.html#" + active.review;
  $("sources").textContent = theme === "Futures" ? "Background" : "Sources";
  for (const id of active.refs) {
    const a = document.createElement("a");
    a.href = "../REFERENCES.html#" + id;
    a.textContent = id;
    if (id === active.reading) a.className = "featured";
    $("sources").append(a);
  }
  $("position").textContent = (active.examples ? "Select a place to open its story" : "Approximate location") +
    " · Drag or use arrow keys to " + (globe ? "rotate" : "pan");
  canvas.setAttribute("aria-label", (globe ? "Globe" : "Map") + " of " + active.place);
  showPanel(query.get("tab"), active);
  if (changed) center();
  else redraw();
  // Bring the story into view after following a portrait or map link.
  if (leavingOverview && selectedTab() === "maps" && $("title").getBoundingClientRect().top < 0) {
    const story = document.querySelector("article");
    story.focus({preventScroll:true});
    story.scrollIntoView({block:"start"});
  }
}

function go(id, view = globe, tour = $("theme").value) {
  const hash = new URLSearchParams({tour,stop:id,view:view ? "globe" : "map"});
  if (selectedTab() !== "maps") hash.set("tab", selectedTab());
  location.hash = hash;
}
let drag;
canvas.onpointerdown = e => {
  drag = {x:e.clientX,y:e.clientY,lon,lat};
  canvas.setPointerCapture(e.pointerId);
};
canvas.onpointermove = e => {
  if (!drag) return;
  lon = wrap(drag.lon - (e.clientX-drag.x)*(globe ? .4 : .16));
  lat = clamp(drag.lat + (e.clientY-drag.y)*(globe ? .4 : .16));
  redraw();
};
canvas.onlostpointercapture = () => { drag = null; };
canvas.onkeydown = e => {
  const step = {ArrowUp:[0,8],ArrowDown:[0,-8],ArrowLeft:[-8,0],ArrowRight:[8,0]}[e.key];
  if (!step) return;
  e.preventDefault();
  lon = wrap(lon+step[0]);
  lat = clamp(lat+step[1]);
  redraw();
};

// Record tab choices in the hash even while the map files are downloading.
initTabs();
try {
  const [data, land, tour] = await Promise.all([readJSON("../content/stops.json"),
    readJSON("../assets/ne_110m_land.geojson"),readJSON("../content/withdrawal.json")]);
  stops = data;
  initWithdrawal(tour);
  grid = texture(land);
  $("theme").onchange = () => go("");
  $("reset").onclick = center;
  $("globe").onclick = () => go(active.id,true);
  $("flat").onclick = () => go(active.id,false);
  window.addEventListener("hashchange",update);
  new ResizeObserver(redraw).observe(canvas);
  update();
} catch (err) {
  $("title").textContent = "The atlas could not load";
  $("story").textContent = "Use the local preview instructions in README.md. " + err.message;
}
