import sharp from "sharp";
import type { APIRoute } from "astro";
import { publishedStories } from "../../lib/stories";

export async function getStaticPaths() {
  const stories = await publishedStories();
  return [
    { params: { card: "stories" }, props: { title: "Stories", subtitle: "Short fiction by Pavan T", issue: "FICTION" } },
    { params: { card: "perfectly-human" }, props: { title: "Perfectly Human", subtitle: "Funny little stories about the strange things we do.", issue: "COLLECTION" } },
    ...stories.map(({ id, data }) => ({
      params: { card: "perfectly-human-" + id },
      props: { title: data.title, subtitle: data.subtitle, issue: "STORY " + String(data.number).padStart(2,"0") },
    })),
  ];
}

export const GET: APIRoute = async ({ props }) => {
  const { title, subtitle, issue } = props;
  const story = issue.startsWith("STORY ");
  const ink = "#14283b", red = "#aa3224";
  const serif = "Liberation Serif, DejaVu Serif, serif";
  const header = story ? "The Human Times" : "Pavan T";
  const xml = (s: string) => s.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;");
  const svg = (body: string, w=1200,h=630) => Buffer.from(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">${body}</svg>`
  );
  // Measure rendered lettering so future titles fit without cropping.
  async function lettering(value: string, width: number, height: number, y: number, italic=false) {
    const size = 160;
    const raw = svg(`<text x="24" y="186" font-family="${serif}" font-size="${size}" font-weight="${italic ? 400 : 700}" font-style="${italic ? 'italic' : 'normal'}" fill="${ink}">${xml(value)}</text>`, Math.min(32000, (value.length+2)*size), 256);
    const cropped = await sharp(raw).trim().png().toBuffer();
    const { data, info } = await sharp(cropped).resize(width,height,{fit:"inside"}).png().toBuffer({resolveWithObject:true});
    return {input:data,left:Math.round((1200-info.width)/2),top:Math.round(y-info.height/2)};
  }
  const bg = svg(`
    <rect width="1200" height="630" fill="#fbf4e4"/>
    <path d="M55 47H1145 M55 156H1145 M55 498H1145 M55 581H1145" stroke="${ink}" stroke-width="3"/>
    <path d="M55 164H1145 M55 490H1145" stroke="${ink}"/>
    <g font-family="DejaVu Sans, sans-serif" fill="${red}" font-weight="bold" font-size="21" letter-spacing="2">
      <text x="64" y="110">${title === "AI IS DEAD!!" ? "SUNDAY" : "LITERARY"}</text>
      <text x="1136" y="110" text-anchor="end">${issue}</text>
    </g>
    <g text-anchor="middle" font-family="${serif}" fill="${ink}">
      <text x="600" y="123" font-weight="bold" font-size="68">${header}</text>
      <text x="600" y="550" font-size="31" font-weight="bold" fill="${red}">${story ? "PERFECTLY HUMAN   •   Pavan T" : "PAVANTURLAPATI.COM"}</text>
    </g>`);
  const parts = await Promise.all([lettering(title,1040,147,284),lettering(subtitle,1024,43,427,true)]);
  const png = await sharp(bg).composite(parts).png().toBuffer();
  return new Response(new Uint8Array(png), {headers: {"Content-Type":"image/png"}});
};
