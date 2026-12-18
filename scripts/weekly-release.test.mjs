import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync, mkdirSync, writeFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {execFileSync} from 'node:child_process';
import {publication,embed} from './weekly-release.mjs';
const date="2026-12-22", id="testVideo01";
const text="First check the fix.\n\nhttps://pavanturlapati.com/weekly/"+date+"/";
const draft='---\ntitle: "Weekly Mashup"\ndate: "'+date+'"\ndraft: true\n---\n## The big three\n';
const report={date,shortlist:[1,2,3]};
test('guard dates, draft state and video ownership of the slot',()=>{
  assert.throws(()=>publication(date,draft,text,{...report,date:'2026-12-15'}));
  assert.throws(()=>embed(draft,id));
  const live=publication(date,draft,text,report);
  assert.match(live,/draft: false/);
  const friday=embed(live,id);
  assert.equal(embed(friday,id),friday);
  assert.throws(()=>embed(friday,'testVideo02'));
});
test('Tuesday and Friday have independent receipts, links and text-only payloads',()=>{
  const cwd=mkdtempSync(join(tmpdir(),'weekly-post-'));
  try {
    for(const dir of ['src/content/weekly','data/linkedin']) mkdirSync(join(cwd,dir),{recursive:true});
    writeFileSync(join(cwd,'data/linkedin',date+'.txt'),text);
    const run=(article,VIDEO='')=>{
      writeFileSync(join(cwd,'src/content/weekly',date+'.md'),article);
      return execFileSync(process.execPath,[resolve('scripts/weekly-linkedin.mjs'),'--date',date,'--dry-run'],{cwd,encoding:'utf8',env:{...process.env,VIDEO}});
    };
    const payload=s=>JSON.parse(s.slice(s.indexOf('{')));
    const live=publication(date,draft,text,report);
    assert.equal(payload(run(live)).commentary,text);
    assert.equal(payload(run(live)).content,undefined);
    const withReceipt=live.replace('draft: false','linkedin: "https://www.linkedin.com/feed/update/test/"');
    assert.match(run(withReceipt),/Nothing to post/);
    const fri=embed(withReceipt,id);
    assert.ok(payload(run(fri,id)).commentary.includes('watch?v='+id));
    assert.match(run(fri.replace('youtubeId:', 'videoLinkedin: "recorded"\nyoutubeId:'),id),/Nothing to post/);
  } finally { rmSync(cwd,{recursive:true,force:true}); }
});
