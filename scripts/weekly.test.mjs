import { test } from "node:test";
import assert from "node:assert/strict";
import { rank, select, link, activity, history } from "./weekly-editor.mjs";
import { preview } from "./weekly-preview.mjs";
const now=Date.parse("2026-12-16T18:00:00Z");
const item={section:"Tools",source:"Maestro",title:"Maestro v2.14.0",url:"https://github.com/mobile-dev-inc/Maestro/releases/tag/v2.14.0",published:"2026-12-14",snippet:"Release"};
test("keep only one Maestro release and include Postman",()=>{
  const candidates=[item,{...item,title:"Maestro CLI 2.14.0"},{...item,source:"Postman",title:"Test MCP skills",url:"https://blog.postman.com/test/"}];
  assert.deepEqual(select(rank(candidates,new Set(),now)).map(i=>i.source),["Postman","Maestro"]);
});
test("historical links, promotional items and private notes stay out",()=>{
  const seen=history("2026-12-16");
  const candidates=[{...item,source:"Postman",title:"Webinar tomorrow"},{...item,section:"Personal"},{...item,url:"https://github.com/microsoft/playwright/releases/tag/v1.66.0?utm_source=a"}];
  assert.equal(rank(candidates,seen,now).length,0);
  assert.throws(()=>link("oops","file:///private"));
});
test("a music link must match a published video",()=>{
  const items=[{...item,section:"Personal",source:"Pavan T Music",url:"https://www.youtube.com/watch?v=invalid"}];
  assert(!activity({generated:new Date(now).toISOString(),windowDays:7,items},new Set()).some(i=>i.url===items[0].url));
});
test("preview is escaped and marked unpublished",()=>{
  const html=preview("<script>", "2026-12-16",["<script>"],"test");
  assert(!html.includes("<script>"));assert(html.includes("UNPUBLISHED"));
});
