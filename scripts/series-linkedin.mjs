// One approved release, independent of the Weekly Mashup workflow.
// No live calls during --dry-run. The durable sending claim is committed by the
// workflow before POST, so an ambiguous result is never automatically retried.
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { createHash } from "node:crypto";

const path = "data/series-linkedin/bobo-episode-01.json";
const payloadPath = ".series-linkedin/payload.json";
const command = process.argv[2];
const release = JSON.parse(await readFile(path, "utf8"));
const today = new Intl.DateTimeFormat("en-CA", {
  timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit",
}).format(new Date());
const expected = {
  id: "bobo-episode-01",
  date: "2026-12-24",
  url: "https://pavanturlapati.com/stories/bobos-little-adventures/bobo-and-the-thirsty-flower/",
  image: "public/series-assets/bobo/episode-01/share.jpg",
};
for (const [key, value] of Object.entries(expected)) {
  if (release[key] !== value) throw Error("Unexpected release " + key);
}
if (!release.approved || !release.commentary.includes(expected.url) || release.commentary.length > 3000) throw Error("Approved content is missing or invalid");
const image = await readFile(release.image);
if (image.length < 1000 || image[0] !== 0xff || image[1] !== 0xd8) throw Error("Approved share image is missing or invalid");
const hash = createHash("sha256").update(JSON.stringify([release.commentary, release.title, release.description, release.url])).update(image).digest("hex");
const save = async () => writeFile(path, JSON.stringify(release, null, 2) + "\n");
if (command === "--dry-run") {
  console.log("Dry run only. No LinkedIn API calls made.");
  console.log(release.commentary);
  console.log("Share image: " + release.image + ", " + image.length + " bytes");
  console.log("Content digest: " + hash);
  process.exit(0);
}
if (today !== release.date) {
  console.log("Not the approved New York publication date. No post.");
  process.exit(0);
}
if (command === "--claim") {
  if (release.status !== "scheduled") throw Error("Release already claimed; check receipts");
  const prepared = JSON.parse(await readFile(payloadPath, "utf8"));
  if (prepared.hash !== hash) throw Error("Prepared content changed");
  release.status = "sending";
  release.contentHash = hash;
  release.claimedAt = new Date().toISOString();
  await save();
  process.exit(0);
}
if (command !== "--prepare" && command !== "--publish") throw Error("Unknown command");
if (command === "--prepare" && release.status !== "scheduled") {
  console.log("Existing release status " + release.status + ". No automatic retry.");
  process.exit(0);
}
if (command === "--publish" && (release.status !== "sending" || release.contentHash !== hash)) throw Error("Missing durable sending claim");
const token = process.env.LINKEDIN_ACCESS_TOKEN;
const author = process.env.LINKEDIN_AUTHOR_URN;
const version = process.env.LINKEDIN_API_VERSION || "202608";
if (!token || !/^urn:li:person:[A-Za-z0-9_-]+$/.test(author || "") || !/^\d{6}$/.test(version)) throw Error("Existing LinkedIn member credentials or version unavailable");
if (process.env.LINKEDIN_TOKEN_EXPIRES && process.env.LINKEDIN_TOKEN_EXPIRES <= today) throw Error("LinkedIn token expiry reached; renew before release");
const api = "https://api.linkedin.com/rest";
const headers = { Authorization: "Bearer " + token, "Linkedin-Version": version, "X-Restli-Protocol-Version": "2.0.0", "Content-Type": "application/json" };
const escapeLittleText = s => s.replace(/[\\|{}@[\]()<>#*_~]/g, c => "\\" + c);

if (command === "--prepare") {
  const page = await fetch(release.url, { redirect: "follow", signal: AbortSignal.timeout(30000) });
  if (!page.ok || new URL(page.url).hostname !== "pavanturlapati.com" || !(await page.text()).includes(release.title)) throw Error("Story page is not verified live");
  const init = await fetch(api + "/images?action=initializeUpload", {
    method: "POST", headers, body: JSON.stringify({ initializeUploadRequest: { owner: author } }), signal: AbortSignal.timeout(30000),
  });
  if (!init.ok) throw Error("LinkedIn image initialization failed: " + init.status);
  const { value } = await init.json();
  const destination = new URL(value.uploadUrl);
  if (destination.protocol !== "https:" || destination.hostname !== "www.linkedin.com" || !/^urn:li:image:[A-Za-z0-9_-]+$/.test(value.image)) throw Error("Invalid LinkedIn upload destination/image URN");
  const upload = await fetch(destination, {
    method: "PUT", headers: { Authorization: "Bearer " + token, "Content-Type": "image/jpeg" }, body: image, redirect: "error", signal: AbortSignal.timeout(60000),
  });
  if (!upload.ok) throw Error("LinkedIn cover upload failed: " + upload.status);
  // Member write-only tokens cannot always read image status. Allow processing
  // time without retrying or broadening access; the post API validates the image.
  await new Promise(resolve => setTimeout(resolve, 15000));
  const payload = {
    author, commentary: escapeLittleText(release.commentary),
    visibility: "PUBLIC",
    distribution: { feedDistribution: "MAIN_FEED", targetEntities: [], thirdPartyDistributionChannels: [] },
    content: { article: { source: release.url, thumbnail: value.image, title: release.title, description: release.description } },
    lifecycleState: "PUBLISHED", isReshareDisabledByAuthor: false,
  };
  await mkdir(".series-linkedin", { recursive: true });
  await writeFile(payloadPath, JSON.stringify({ hash, payload }));
  console.log("Prepared approved link and cover. No public post yet.");
  process.exit(0);
}
const { hash: preparedHash, payload } = JSON.parse(await readFile(payloadPath, "utf8"));
if (preparedHash !== hash || payload.author !== author || payload.content.article.source !== release.url) throw Error("Prepared payload no longer matches the claim");
const res = await fetch(api + "/posts", { method: "POST", headers, body: JSON.stringify(payload), signal: AbortSignal.timeout(30000) });
if (res.status !== 201) throw Error("LinkedIn post was not confirmed (HTTP " + res.status + "). Leave sending claim; check platform before any retry.");
const urn = res.headers.get("x-restli-id");
if (!urn || !/^urn:li:(share|ugcPost):\d+$/.test(urn)) throw Error("LinkedIn accepted the request but did not return a usable post ID. Check platform before retry.");
release.status = "published";
release.publishedAt = new Date().toISOString();
release.linkedin = "https://www.linkedin.com/feed/update/" + urn + "/";
console.log("Published: " + release.linkedin);
await save();
