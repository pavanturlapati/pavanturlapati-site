import { execFileSync } from "node:child_process";
import { readFileSync, readdirSync } from "node:fs";
import { parseFrontmatter } from "astro/markdown";
import { normalizeTitle, normalizeUrl } from "./weekly-lib.mjs";

export const day = 86400000;
export const localDate = date => new Intl.DateTimeFormat("en-CA", {timeZone:"America/New_York"}).format(date);
export const site = "https://pavanturlapati.com";
const read = path => readFileSync(path, "utf8");
const data = name => JSON.parse(read("data/" + name + ".json"));
const git = args => execFileSync("git", args, {encoding:"utf8"}).trim();
function files(dir, { optional = false } = {}) {
  try {
    return readdirSync(dir).filter(f => f.endsWith(".md"));
  } catch (error) {
    // Git omits empty content collections from a fresh checkout.
    if (optional && error.code === "ENOENT") return [];
    throw error;
  }
}
export const safe = s => String(s).replace(/[\r\n<>[\]\x60*_\\]/g," ").replace(/\s+/g," ").trim();
export function link(title, url) {
  const parsed = new URL(url);
  if (parsed.protocol !== "https:" || parsed.username || parsed.password) throw Error("Invalid public link");
  return "[" + safe(title) + "](" + parsed.href.replaceAll("(", "%28").replaceAll(")", "%29") + ")";
}

export function history(date) {
  const seen = new Set();
  for (const f of files("src/content/weekly")) {
    const age = Date.parse(date) - Date.parse(f.slice(0,10));
    if (!(age >= 0 && age <= 60*day)) continue;
    const text = read("src/content/weekly/" + f);
    if (parseFrontmatter(text).frontmatter.draft) continue;
    for (const [,url] of text.matchAll(/\]\((https?:\/\/[^)\s]+)\)/g)) seen.add(normalizeUrl(url));
    for (const [,title] of text.matchAll(/^### (.+)$/gm)) seen.add(normalizeTitle(title));
    for (const title of parseFrontmatter(text).frontmatter.sourceTitles ?? []) seen.add(normalizeTitle(title));
  }
  return seen;
}

export function rank(items, seen, now) {
  return items.flatMap(item => {
    const {source, section, title, url, published, snippet} = item;
    if (section==="Personal" || !url.startsWith("https://") || seen.has(normalizeUrl(url)) ||
        seen.has(normalizeTitle(title)) || /webinar|sponsored|register now|funding round|raises \$|alpha\.|beta\.|nightly|release candidate/i.test(title)) return [];
    if (source==="Maestro" && !/^Maestro v\d/.test(title)) return [];
    const text = title+" "+snippet;
    if (section==="QSR" && (!/digital|kiosk|order accuracy|mobile|voice ai|drive.thru|loyalty|payment system|forecast|point.of.sale|automation|cybersecurity/i.test(title) ||
        /bankruptcy|sues|stock|opens |menu item/i.test(title))) return [];
    let topic = section;
    if (section==="AI" && /test(ing|s)?\b|evals?\b|regression|quality assurance/i.test(title)) topic="Testing";
    const relevant = /test|evaluat|evals|reliab|automation|agent|quality|checkout/i.test(text);
    const practical = /how |build|measur|implement|test|deploy|workflow|fix|support|migrat/i.test(text);
    const direct = !["Hacker News","TechCrunch AI","Modern Restaurant Management"].includes(source);
    const novelty = /new |launch|release|introduc|add |fix|first |version/i.test(text);
    const impact = /customer|enterprise|productivity|cost|rollout|incident|scale|ROI|risk|reliability/i.test(text);
    const age = Math.floor((now-Date.parse(published))/day);
    const score = 25*relevant + 20*practical + (direct?20:5) + 15*novelty + 10*impact + Math.max(0,10-age);
    return [{...item,section:topic,score}];
  }).sort((a,b)=>b.score-a.score || b.published.localeCompare(a.published));
}

export function select(ranked, picks) {
  const limits = {AI:2,Testing:2,Leadership:1,QSR:1,Tools:4};
  const result=[];
  const priority = ["Postman","Maestro"].map(name=>ranked.find(i=>i.source===name)).filter(Boolean);
  const pool = picks ? picks.map(url=>{
    const item=ranked.find(i=>i.url===url);
    if (!item) throw Error("Missing or previously covered source: "+url);
    return item;
  }) : [...priority,...ranked];
  for (const item of pool) {
    const {source,section}=item;
    if (!limits[section] || result.filter(i=>i.source===source).length >= (section==="Tools"?1:2)) continue;
    if (!picks && item.score < 45 && !priority.includes(item)) continue;
    result.push(item);
    limits[section]--;
  }
  return result;
}

// Only published content, public channel items and reviewed project milestones.
// Never use arbitrary commit subjects, private repositories or local folder names.
export function activity(collected, seen) {
  const now = Date.parse(collected.generated);
  const since = now-collected.windowDays*day;
  const fresh = stamp => Date.parse(stamp)>since && Date.parse(stamp)<=now;
  const result=[];
  function add(group,title,url,stamp) {
    if (fresh(stamp) && !seen.has(normalizeUrl(url))) result.push({group,title,url,date:new Date(stamp).toISOString()});
  }
  const paths={projects:"projects",articles:"articles",journal:"journal",animation:"hobbies/animation",stories:"stories/perfectly-human",notes:"opinion"};
  for (const [key,route] of Object.entries(paths)) {
    const dir="src/content/"+key;
    for(const f of files(dir, { optional: true })) {
      const path=dir+"/"+f;
      const {frontmatter:m}=parseFrontmatter(read(path));
      if(m.draft || !m.title) continue;
      const date=m.date || git(["log","--diff-filter=A","-1","--format=%cI","--",path]);
      add(["animation","stories"].includes(key)?"Creative corner":"Built & published",m.title,site+"/"+route+"/"+f.slice(0,-3)+"/",date);
    }
  }
  const changes=git(["log","--since="+new Date(since).toISOString(),"--format=%cI","--","src/pages/index.astro","src/components/Carousel.astro"]).split("\n");
  if (changes.some(fresh)) add("Built & published","Pavan’s homepage and portfolio updates",site+"/",changes.find(fresh));
  for (const item of collected.items.filter(i=>i.section==="Personal")) {
    if (item.source==="GitHub releases") {
      add("Built & published",item.title,item.url,item.timestamp);
      continue;
    }
    const song=data("music").find(v=>v.id===new URL(item.url).searchParams.get("v"));
    if(song) add("Creative corner",song.title,item.url,item.timestamp??item.published);
  }
  for(const post of data("vedanta")) add("Beyond work",post.title,post.url,post.publishedAt);
  for(const film of data("letterboxd").filter(f=>f.kind==="review")) add("Beyond work","Film review · "+film.title,film.url,film.publishedAt);
  const games=data("chesscom").games.filter(g=>fresh(g.endedAt));
  if(games.length) add("Beyond work","Recent chess games and openings",site+"/hobbies/chess/",games[0].endedAt);
  return result.sort((a,b)=>b.date.localeCompare(a.date));
}
