// Sunday Music Studio LinkedIn release queue. Only dated, approved content is sent.
// Manual workflow dispatch is validation only. A durable sending claim prevents duplicates.
import { readdir, readFile, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";

const dir = "data/music-linkedin";
const today = new Intl.DateTimeFormat("en-CA", {timeZone:"America/New_York",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());
const isSunday = date => /^\d{4}-\d{2}-\d{2}$/.test(date||"") && new Date(date+"T12:00:00Z").toISOString().slice(0,10)===date && new Date(date+"T12:00:00Z").getUTCDay()===0;
const links = ["fullVideo","short","channel","instagram"];
const contentHash = item => createHash("sha256").update(JSON.stringify([item.id,item.date,item.commentary,...links.map(key=>item[key]||"")])).digest("hex");
const validPath = path => /^data\/music-linkedin\/[a-z0-9][a-z0-9-]*\.json$/.test(path||"");
const validate = (path,item) => {
  if (!validPath(path) || path!==dir+"/"+item.id+".json" || !["pending_schedule","scheduled","sending","published"].includes(item.status)) throw Error("Invalid music release record");
  if (item.template!=="templates/music-studio-linkedin.md" || !item.title || !item.commentary || item.commentary.length>3000 || !item.commentary.includes(item.title)) throw Error("Invalid music release content");
  if (!["https://www.youtube.com/@ptmusic56","https://youtube.com/@ptmusic56"].includes(item.channel) || (item.instagram !== undefined && item.instagram!=="https://www.instagram.com/dpt4u56/") || !/^https:\/\/(youtu\.be\/[A-Za-z0-9_-]{11}|www\.youtube\.com\/watch\?v=[A-Za-z0-9_-]{11})$/.test(item.fullVideo) || (item.short && !/^https:\/\/www\.youtube\.com\/shorts\/[A-Za-z0-9_-]{11}$/.test(item.short))) throw Error("Invalid music destination links");
  for (const k of links) if (item[k] && !item.commentary.includes(item[k])) throw Error("Missing approved link: "+k);
  if (item.status!=="pending_schedule") {
    if (!isSunday(item.date) || !item.approval || item.approvedContentSha256!==contentHash(item)) throw Error("Music release must be dated for a Sunday and approved in its current version: "+path);
    if (item.status==="sending" && item.contentHash!==contentHash(item)) throw Error("Sending content changed; reconcile before retry");
    if (item.status==="published" && !/^https:\/\/www\.linkedin\.com\/feed\/update\/urn:li:(share|ugcPost):\d+\/$/.test(item.linkedin||"")) throw Error("Published music release is missing a verified post receipt");
  }
};
const records = [];
for (const file of (await readdir(dir)).filter(x=>x.endsWith(".json")).sort()) {
  const path=dir+"/"+file;
  const item=JSON.parse(await readFile(path,"utf8"));
  validate(path,item);
  records.push({path,item});
}
const command=process.argv[2];
const due=records.filter(r=>r.item.date===today&&r.item.status!=="pending_schedule");
if (command==="--dry-run") {
  const dates=new Set();
  for (const {path,item} of records) {
    if (item.status!=="pending_schedule") {
      if (dates.has(item.date)) throw Error("More than one music release for "+item.date);
      dates.add(item.date);
    }
    console.log("No publishing:",path,item.title,item.date||"pending date",item.status);
  }
  process.exit(0);
}
if (due.length>1) throw Error("Multiple music releases for today; do not post");
if (command==="--select") {
  if (due[0]?.item.status==="sending") throw Error("Prior send is uncertain; reconcile receipt before retry");
  if (due[0]?.item.status==="scheduled") console.log(due[0].path);
  process.exit(0);
}
const path=process.argv[3];
const picked=due.find(r=>r.path===path);
if (!picked || !isSunday(today)) throw Error("No approved release for today's Sunday date");
const {item}=picked;
const hash=contentHash(item);
const token=process.env.LINKEDIN_ACCESS_TOKEN;
const author=process.env.LINKEDIN_AUTHOR_URN;
const version=process.env.LINKEDIN_API_VERSION||"202608";
if (!token||!/^urn:li:person:[A-Za-z0-9_-]+$/.test(author||"")||!/^\d{6}$/.test(version)) throw Error("LinkedIn credentials unavailable");
if (process.env.LINKEDIN_TOKEN_EXPIRES&&process.env.LINKEDIN_TOKEN_EXPIRES<=today) throw Error("LinkedIn token expiry reached");
const save=async()=>writeFile(path,JSON.stringify(item,null,2)+"\n");
if (command==="--claim") {
  if (item.status!=="scheduled") throw Error("Music release not scheduled; reconcile before retry");
  item.status="sending";item.contentHash=hash;item.claimedAt=new Date().toISOString();
  await save();process.exit(0);
}
if (command!=="--publish"||item.status!=="sending"||item.contentHash!==hash) throw Error("Missing durable claim or changed content");
const escapeLittleText=s=>s.replace(/[\\|{}@[\]()<>#*_~]/g,c=>"\\"+c);
const res=await fetch("https://api.linkedin.com/rest/posts",{
  method:"POST",
  headers:{Authorization:"Bearer "+token,"Linkedin-Version":version,"X-Restli-Protocol-Version":"2.0.0","Content-Type":"application/json"},
  body:JSON.stringify({author,commentary:escapeLittleText(item.commentary),visibility:"PUBLIC",distribution:{feedDistribution:"MAIN_FEED",targetEntities:[],thirdPartyDistributionChannels:[]},lifecycleState:"PUBLISHED",isReshareDisabledByAuthor:false}),
  signal:AbortSignal.timeout(30000)
});
if(res.status!==201) throw Error("LinkedIn did not confirm post (HTTP "+res.status+"); reconcile before retry");
const urn=res.headers.get("x-restli-id");
if(!urn||!/^urn:li:(share|ugcPost):\d+$/.test(urn)) throw Error("LinkedIn accepted request but no usable post ID; reconcile before retry");
item.status="published";item.publishedAt=new Date().toISOString();item.linkedin="https://www.linkedin.com/feed/update/"+urn+"/";
await save();
console.log("Confirmed Music Studio LinkedIn post:",item.linkedin);
