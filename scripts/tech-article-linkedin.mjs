// Single approved Wednesday article release. Manual invocation is validation only
// in the workflow. A durable sending claim prevents ambiguous post retries.
import { readFile, writeFile } from "node:fs/promises";
import { createHash } from "node:crypto";

const path = "data/tech-linkedin/weekly-video-mashup.json";
const item = JSON.parse(await readFile(path, "utf8"));
const expected = {
  id: "weekly-video-mashup",
  date: "2026-12-23",
  article: "src/content/articles/automating-the-weekly-video-mashup.md",
  url: "https://pavanturlapati.com/articles/automating-the-weekly-video-mashup/",
};
for (const [key, value] of Object.entries(expected)) if (item[key] !== value) throw Error("Unexpected release " + key);
if (!item.commentary.includes(item.url) || item.commentary.length > 3000) throw Error("Invalid LinkedIn teaser");
const article = await readFile(item.article, "utf8");
const front = article.match(/^---\n([\s\S]*?)\n---\n/);
if (!front) throw Error("Missing frontmatter");
const title = JSON.parse(front[1].match(/^title: (.*)$/m)?.[1] || '""');
if (!title || !front[1].includes("date: " + item.date)) throw Error("Invalid date/title");
const command = process.argv[2];
// A changed draft or teaser must be independently reviewed again before release.
// Normalize the draft flag so the same reviewed text verifies after website release.
if (["scheduled", "sending"].includes(item.status)) {
  const reviewedHash = createHash("sha256").update(article.replace(/^draft: (true|false)$/m, "draft: true")).update(item.commentary).digest("hex");
  if (item.review?.template !== "templates/technical-article.md" || item.review?.templateVersion !== "1.0" || item.review?.status !== "passed" || item.review?.contentSha256 !== reviewedHash) {
    throw Error("Article or teaser has not passed independent review in its current version; review before release");
  }
}
const today = new Intl.DateTimeFormat("en-CA", {timeZone: "America/New_York",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());
const hash = createHash("sha256").update(article).update(item.commentary).digest("hex");
const save = async () => writeFile(path,JSON.stringify(item,null,2)+"\n");
if (command === "--dry-run") {
  console.log("No publishing. Article:",title,"—",item.date);
  console.log("Word count:",article.trim().split(/\s+/).length);
  console.log(item.commentary);
  process.exit(0);
}
if (today !== item.date) { console.log("Not the approved release date."); process.exit(0); }
if (command === "--release") {
  if (item.status !== "scheduled") throw Error("Already claimed; reconcile status before any retry");
  if (/^draft: true$/m.test(front[1])) await writeFile(item.article,article.replace(/^draft: true$/m,"draft: false"));
  else if (!/^draft: false$/m.test(front[1])) throw Error("Unexpected article draft state");
  process.exit(0);
}
const token = process.env.LINKEDIN_ACCESS_TOKEN;
const author = process.env.LINKEDIN_AUTHOR_URN;
const version = process.env.LINKEDIN_API_VERSION || "202608";
if (!token || !/^urn:li:person:[A-Za-z0-9_-]+$/.test(author||"") || !/^\d{6}$/.test(version)) throw Error("LinkedIn credentials unavailable");
if (process.env.LINKEDIN_TOKEN_EXPIRES && process.env.LINKEDIN_TOKEN_EXPIRES <= today) throw Error("LinkedIn token expiry reached");
if (!/^draft: false$/m.test(front[1])) throw Error("Article still draft");
if (command === "--claim") {
  if (item.status !== "scheduled") throw Error("Release is not scheduled; reconcile status");
  const deadline = Date.now() + 12 * 60_000;
  let live = false;
  while (Date.now() < deadline) {
    try {
      const page = await fetch(item.url + "?cb=" + Date.now(), { signal: AbortSignal.timeout(20000) });
      if (page.ok && new URL(page.url).hostname === "pavanturlapati.com" && (await page.text()).includes(title)) { live = true; break; }
    } catch {}
    await new Promise(r => setTimeout(r,20000));
  }
  if (!live) throw Error("Article not verified live; do not post");
  item.status = "sending";
  item.contentHash = hash;
  item.claimedAt = new Date().toISOString();
  await save();
  process.exit(0);
}
if (command !== "--publish" || item.status !== "sending" || item.contentHash !== hash) throw Error("Missing durable sending claim or content changed");
const escapeLittleText = s => s.replace(/[\\|{}@[\]()<>#*_~]/g,c=>"\\"+c);
const res = await fetch("https://api.linkedin.com/rest/posts", {
  method:"POST",
  headers:{Authorization:"Bearer "+token,"Linkedin-Version":version,"X-Restli-Protocol-Version":"2.0.0","Content-Type":"application/json"},
  body:JSON.stringify({
    author, commentary:escapeLittleText(item.commentary), visibility:"PUBLIC",
    distribution:{feedDistribution:"MAIN_FEED", targetEntities:[], thirdPartyDistributionChannels:[]},
    lifecycleState:"PUBLISHED",isReshareDisabledByAuthor:false,
  }),
  signal:AbortSignal.timeout(30000),
});
if(res.status!==201) throw Error("LinkedIn did not confirm post (HTTP "+res.status+"); reconcile before any retry");
const urn=res.headers.get("x-restli-id");
if(!urn || !/^urn:li:(share|ugcPost):\d+$/.test(urn))throw Error("LinkedIn accepted request but no usable post ID; reconcile before retry");
item.status="published";item.publishedAt=new Date().toISOString();item.linkedin="https://www.linkedin.com/feed/update/"+urn+"/";
await save();
await writeFile(item.article,article.replace(/^date: (.*)$/m,(_,date)=>"date: "+date+"\nlinkedin: "+JSON.stringify(item.linkedin)));
console.log("Confirmed LinkedIn post:",item.linkedin);
