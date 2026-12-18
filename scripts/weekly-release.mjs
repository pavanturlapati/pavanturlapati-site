import { readFile, writeFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";

export function publication(date, draft, teaser, report) {
  if (date !== report.date || report.shortlist.length < 3 || !draft.includes('date: "' + date + '"')
    || !draft.includes('draft: true') || !draft.includes('## The big three')
    || !teaser.includes('https://pavanturlapati.com/weekly/' + date + '/')) throw Error("Invalid weekly draft");
  return draft.replace(/^draft: true$/m, "draft: false")
    .replace(/^disclosure: "AI-assisted editorial draft"$/m, 'disclosure: "AI-assisted weekly briefing"');
}

export function embed(article, id) {
  if (!/^[a-zA-Z0-9_-]{11}$/.test(id) || /^draft: true/m.test(article)) throw Error("Invalid video or article");
  const existing = article.match(/^youtubeId: "([^"]+)"$/m)?.[1];
  if (existing === id) return article;
  if (existing || article.includes('youtube-nocookie.com/embed/')) throw Error("Already has another video");
  if (!/^date:/m.test(article)) throw Error("Missing publication date");
  return article.replace(/^date:.*$/m, line => line + '\nyoutubeId: "' + id + '"');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const { DATE: date, VIDEO: video, SCHEDULED: scheduled } = process.env;
  if (!/^\d{4}-\d\d-\d\d$/.test(date)) throw Error("Invalid edition");
  const path = 'src/content/weekly/' + date + '.md';
  const read = file => readFile(file, "utf8");
  const current = await read(path).catch(e => { if (e.code !== 'ENOENT') throw e; });
  if (scheduled === 'true' && !current) {
    if (new Date(date+'T12:00Z').getUTCDay() !== 2) throw Error("Expected Tuesday");
    const teaser = await read("review/linkedin.txt");
    const md = publication(date, await read("review/edition.md"), teaser, JSON.parse(await read("review/review.json")));
    await writeFile(path, md, {flag:"wx"});
    await writeFile("data/linkedin/"+date+".txt", teaser, {flag:"wx"});
  } else if (video) {
    const md = embed(current, video);
    if (md !== current) await writeFile(path, md);
  } else if (!current || /^draft: true/m.test(current)) throw Error("Missing live issue");
}
