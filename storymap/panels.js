// The hash owns the selected tab as well as the map's tour, stop and projection.
const $ = id => document.getElementById(id);
const tabs = [...document.querySelectorAll('[role="tab"]')];
const names = tabs.map(button => button.getAttribute("aria-controls"));
const media = "../assets/media/";
let tab = "maps", stop, files, bibliography, csvURL;
export const selectedTab = () => tab;

function node(tag, text, style) {
  const el = document.createElement(tag);
  if (text) el.textContent = text;
  if (style) el.className = style;
  return el;
}
function link(label, href, download = false) {
  const a = node("a",label);
  a.href = href;
  if (download) a.download = download;
  return a;
}
function links(...items) {
  const row = node("div",null,"links");
  row.append(...items);
  return row;
}
function source(id, label = id) { return link(label, "../REFERENCES.html#"+id); }
async function fetchResource(path) {
  const r = await fetch(path);
  if (!r.ok) throw Error(path);
  return path.endsWith(".json") ? r.json() : r.text();
}
function choose(name) {
  const hash = new URLSearchParams(location.hash.slice(1));
  if (name === "maps") hash.delete("tab");
  else hash.set("tab",name);
  location.hash = hash;
}
export function initTabs() {
  tabs.forEach((btn,i) => {
    btn.onclick = () => choose(names[i]);
    btn.onkeydown = e => {
      const index = {ArrowRight:i+1,ArrowLeft:i-1,Home:0,End:tabs.length-1}[e.key];
      if (index === undefined) return;
      e.preventDefault();
      const next = (index+tabs.length)%tabs.length;
      tabs[next].focus({preventScroll:true});
      choose(names[next]);
    };
  });
}

function trackerCredit(t) {
  return t.title+" v"+t.version+" © "+t.released.slice(0,4)+" "+t.creator;
}
function trackerLinks(t) {
  const block = node("div",null,"fine");
  block.append(link(trackerCredit(t),t.doi)," · ",link(t.license,t.licenseUrl),
    node("p",t.changes),links(...t.records.map(r => link(r.id+" · "+r.label,r.url))));
  return block;
}
function csv(s, evidence) {
  const rows = [["stop","date","place","latitude","longitude","location_type","field","value","sources"],
    ...[...evidence.rows,{label:"Interpretation",value:evidence.limit}].map(r =>
      [s.id,s.date,s.place,s.lat ?? "",s.lon ?? "",s.examples ? "comparison" : "approximate viewing center",r.label,r.value,s.refs.join(" ")]
    )];
  const t = s.tracker;
  if (t) {
    const credit = [trackerCredit(t),t.doi,t.license,t.licenseUrl,t.changes,
      ...t.records.map(r => r.id+" "+r.url)].join(" · ");
    rows[0].push("tracker_attribution");
    for (const row of rows.slice(1)) row.push(credit);
  }
  if (s.refs.includes("G08") || s.refs.includes("G11")) {
    rows[0].push("coordinate_attribution");
    const credit = s.refs.includes("G11")
      ? "GeoNames · https://www.geonames.org/ · CC BY 4.0 · https://creativecommons.org/licenses/by/4.0/"
      : "Wikidata contributors · https://www.wikidata.org/ · CC0";
    for (const row of rows.slice(1)) row.push(credit+" · Rounded map centre");
  }
  const body = rows.map(row => row.map(x => '"'+String(x).replaceAll('"','""')+'"').join(",")).join("\r\n");
  csvURL = URL.createObjectURL(new Blob(["\uFEFF",body], {type:"text/csv;charset=utf-8"}));
  return link("Download stop CSV",csvURL,s.id+".csv");
}
function targetComparison() {
  const box = node("div",null,"target-comparison");
  const label = node("label","Campaign target in millions of children");
  const input = node("input");
  input.type = "range";
  input.min = "16";
  input.max = "24";
  input.step = "0.5";
  input.value = "18";
  input.id = "campaign-target";
  label.htmlFor = input.id;
  const result = node("output");
  result.setAttribute("for",input.id);
  const reset = node("button","Restore UN target");
  reset.type = "button";
  function updateTarget() {
    const goal = input.valueAsNumber;
    const share = Math.round(100 * 18.4 / goal);
    input.setAttribute("aria-valuetext",goal+" million children");
    result.textContent = goal+" million · "+share+"% of "+(goal===18?"the original target":"a hypothetical target");
  }
  input.oninput = updateTarget;
  reset.onclick = () => {input.value = "18"; updateTarget();};
  updateTarget();
  box.append(label,input,result,reset,node("p","Hold the rounded count of 18.4 million children fixed. Why does the percentage change?","fine"),source("A49","UN report · 25 June 2026"));
  return box;
}
function describe(panel,s,guide) {
  panel.append(node("div",s.date+"  ·  "+s.type,"eyebrow"),node("h2",s.place));
  if (s.id==="rosling" || s.id==="georgia") {
    panel.append(links(link("Change the legend · 3D life expectancy map","relief.html#classify"),
      source("H49","Monmonier · How to Lie with Maps")));
  }
  const dl = node("dl");
  for (const item of guide.rows) dl.append(node("dt",item.label),node("dd",item.value));
  if (s.id==="dhaka-measles") panel.append(targetComparison());
  panel.append(dl,node("p",guide.limit,"limit"));
  if (s.examples) {
    panel.append(links(...s.examples.map((id, i) => link(guide.rows[i].label,"#stop="+id+"&tab=data"))));
  } else {
    panel.append(node("p","Approximate map center · "+s.lat+"° latitude, "+s.lon+"° longitude","fine"));
  }
  const files=links(csv(s,guide),link("All stops · JSON","../content/stops.json"),
    link("All evidence · JSON","evidence.json"));
  if (s.tracker) panel.append(trackerLinks(s.tracker));
  if (s.id==="rosling") files.append(link("Life expectancy · CSV","../content/life.csv","life.csv"),source("G03","Gapminder terms"));
  if (s.theme==="Aid" && s.place.includes("Mozambique")) files.append(
    link("Mozambique aid, FY2001–24 · CSV","../content/aid.csv","aid.csv"),source("G06","Series notes"));
  if (s.id==="moz-treatment") files.append(link("amfAR provincial table · PDF","https://mer.amfar.org/factsheets/MOZ_2025_factsheet.pdf#page=2"));
  if (s.id==="uganda-prevention") files.append(link("Uganda report · PDF","https://frontlineaids.org/wp-content/uploads/2025/11/UGANDA-Accountability-report-2025_FINAL_DIGITAL.pdf#page=1"));
  if (s.id==="ai-winners") files.append(link("AI adoption table · PDF","https://www.microsoft.com/en-us/research/wp-content/uploads/2026/01/Microsoft-AI-Diffusion-Report-2025-H2.pdf#page=4"));
  const chapter = s.theme==="Aid" ? "05-aid" : s.theme==="AI" ? "04-targeting" :
    s.theme==="Futures" ? "06-futures" : s.id==="rosling" ? "03-gaps" :
    ["goa","departure","clinic","produced","discipline"].includes(s.id) ? "02-clinic" : "01-archive";
  panel.append(files,links(link("Related lesson","../book/"+chapter+".html"),
    link("Open in Python lab","../lite/lab/index.html?path="+chapter+".ipynb")));
}
function credit(item) {
  return links(source(item.key,"Credit "+item.key),link("Collection record",item.source),link("CC0 1.0 · rights",item.rights));
}
function player(path,title) {
  const v = node("video");
  v.controls = true;
  v.playsInline = true;
  v.preload = "metadata";
  v.setAttribute("aria-label",title);
  v.src = media+path;
  return v;
}
function image(path,alt) {
  const a = link("",media+path);
  const img = node("img");
  img.alt = alt;
  img.loading = "lazy";
  img.src = a.href;
  a.append(img);
  return a;
}
function itemCard(item, video) {
  const card = node("div",null,"item");
  card.append(node("div","Collection "+(video?"video":"image")+"  ·  CC0","eyebrow"),
    node("h2",item.title),video?player(item.file,item.alt):image(item.file,item.alt),
    node("p",item.caption),node("p",item.creator,"fine"),credit(item));
  if (video) card.append(node("p",item.alt+(item.file.includes("zahna")?" The approaching train grows louder, rushes past and recedes.":" Silent video."),"fine"));
  return card;
}
function photoEssay(photo) {
  const aside = node("aside",null,"photo-essay");
  aside.append(node("div","Think Global Health · external photograph","eyebrow"),
    node("div",photo.credit),
    links(link("View the original report",photo.url),
      link("2026 photo essay","https://www.thinkglobalhealth.org/article/best-of-2026-a-year-of-global-health-in-photo"),
      source(photo.key,"Credit "+photo.key)));
  return aside;
}
function original(panel,s,guide,video) {
  const file="atlas/"+s.id+(video?".webm":".png");
  const card = node("div",null,"item");
  const title = video?"Map explainer · 18 seconds · silent":"Illustrated guide";
  card.append(node("div","Atlas original  ·  "+s.date,"eyebrow"),node("h2",title));
  const description = guide.rows.map(r=>r.label+". "+r.value).join(" ")+" "+guide.limit;
  card.append(video ? player(file,s.title) : image(file,s.title+". "+description));
  if (video) {
    const details = node("details");
    const action = s.examples ? "The map highlights each place in turn, then shows all three together."
      : "The locator map zooms in on the approximate viewing center.";
    details.append(node("summary","Read video transcript"),node("p",s.date+" · "+s.place+". "+action));
    for (const r of guide.rows) details.append(node("p",r.label+" · "+r.value));
    details.append(node("p",guide.limit));
    card.append(details);
  }
  card.append(links(link("Download "+(video?"WebM":"PNG"),media+file,file.split("/")[1]),source("R13","Map & icon credits")));
  if (s.tracker) card.append(trackerLinks(s.tracker));
  panel.append(card);
}
function itemNavigation(panel) {
  const items = [...panel.querySelectorAll(".item")];
  if (items.length < 2) return;
  const nav = node("div",null,"item-nav");
  nav.setAttribute("role","group");
  nav.setAttribute("aria-label","Choose a resource");
  items.forEach((card,i)=>{
    const label = panel.id==="video" ? (i===0?"Map video":"CC0 clip")
      : (i===items.length-1?"Illustrated guide":items.length===2?"CC0 image":"Image "+(i+1));
    const button = node("button",label);
    button.title = card.querySelector("h2").textContent;
    button.onclick = () => {
      panel.querySelectorAll("video").forEach(v=>v.pause());
      items.forEach((item,n)=>{
        item.hidden = i!==n;
        nav.children[n].setAttribute("aria-pressed",i===n);
      });
    };
    nav.append(button);
    card.hidden = i!==0;
    button.setAttribute("aria-pressed",i===0);
  });
  panel.prepend(nav);
}
async function references(panel,s,related) {
  panel.append(node("div",s.type==="Scenario"?"Background for a fictional scenario":"Reading the evidence","eyebrow"),
    node("h2",s.place));
  const entries = node("div",null,"citations");
  panel.append(entries);
  for (const key of s.refs) {
    const item = node("div",null,"citation");
    if (key===s.reading) item.classList.add("selected-reading");
    item.append(source(key),node("div","Open annotated source"));
    entries.append(item);
  }
  panel.append(node("h3","Images and video"));
  for (const item of related) {
    const line = node("p",null,"fine");
    line.append(link(item.title,item.source)," · "+item.creator+" · ",link("CC0",item.rights));
    panel.append(line);
  }
  panel.append(links(source("R13","Atlas graphics and videos"),link("Full bibliography","../REFERENCES.html")));
  // Reuse the built citations. Preserve their links and leave out the review paragraphs.
  if (!bibliography) bibliography = fetchResource("../REFERENCES.html").then(html =>
    new DOMParser().parseFromString(html,"text/html"));
  try {
    const doc = await bibliography;
    const essay = s.review && doc.getElementById(s.review);
    if (essay) entries.before(links(source(s.review, "Read the review · " + essay.textContent)));
    s.refs.forEach((key,i) => {
      const anchor = doc.getElementById(key);
      if (!anchor) return;
      const out = entries.children[i].lastElementChild;
      out.replaceChildren();
      for (let x=anchor.nextElementSibling?.nextSibling; x && x.nodeName!=="BR"; x=x.nextSibling) {
        out.append(x.cloneNode(true));
      }
      const path = anchor.parentElement.querySelector(".reading-note");
      if (path) {
        const note = path.cloneNode(true);
        for (const a of note.querySelectorAll('a[href^="#"]')) a.href = "../REFERENCES.html"+a.hash;
        out.append(note);
      }
    });
  } catch {
    bibliography = null;
    entries.prepend(node("p","The review is unavailable. Use the individual source keys to retry."));
  }
}
export async function showPanel(name,s) {
  if (!names.includes(name)) name = "maps";
  if (tab===name && stop===s) return;
  if (tab!=="maps") {
    const old = $(tab);
    old.querySelectorAll("video").forEach(v => {v.pause(); v.removeAttribute("src"); v.load();});
    old.replaceChildren();
  }
  if (csvURL) URL.revokeObjectURL(csvURL);
  const firstVisit = !stop;
  tab=name;
  stop=s;
  tabs.forEach((btn,i)=>{
    const on = name===names[i];
    $(names[i]).hidden=!on;
    btn.setAttribute("aria-selected",on);
    btn.tabIndex = on?0:-1;
  });
  if (name==="maps") return;
  const panel=$(name);
  if (firstVisit && matchMedia("(max-width:900px)").matches) {
    requestAnimationFrame(()=>panel.parentElement.scrollIntoView({block:"start"}));
  }
  panel.scrollTop=0;
  panel.replaceChildren(node("p","Opening resources…"));
  try {
    if (!files) files=Promise.all(["evidence.json",media+"history.json",media+"modern.json",media+"clips.json"].map(fetchResource));
    const [data,...groups]=await files;
    if (name!==tab || s!==stop) return;
    const guide=data[s.id];
    const related=groups.flat().filter(item=>item.stops.includes(s.id));
    panel.replaceChildren();
    if (name==="data") describe(panel,s,guide);
    if (name==="references") await references(panel,s,related);
    if (name==="video") {
      original(panel,s,guide,true);
      for (const item of related.filter(x=>x.file.endsWith(".webm"))) panel.append(itemCard(item,true));
      itemNavigation(panel);
      if (s.id==="cabo" || s.id==="onset") panel.append(links(link("CNN field report · external video, © CNN","https://www.cnn.com/videos/title-2573517"),source("A16","Credit A16")));
      if (guide.recording) {
        const {key,title,url} = guide.recording;
        panel.append(node("h3","Harvard CID · external discussion"),
          links(link(title+" on YouTube",url),source(key,"Credit "+key)));
      }
    }
    if (name==="images") {
      for (const item of related.filter(x=>!x.file.endsWith(".webm"))) panel.append(itemCard(item,false));
      original(panel,s,guide,false);
      itemNavigation(panel);
      if (guide.photo) panel.prepend(photoEssay(guide.photo));
    }
  } catch {
    files=null;
    if (name!==tab || s!==stop) return;
    const retry=node("button","Try again");
    retry.onclick=()=>{stop=null;showPanel(name,s);};
    panel.replaceChildren(node("p","This resource could not be loaded."),retry);
  }
}
