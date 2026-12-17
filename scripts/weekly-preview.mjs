// Offline HTML review of the restricted Markdown emitted by weekly-generate.
const escape = s => s.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const inline = s => escape(s).replace(/\*\*([^*]+)\*\*/g,"<strong>$1</strong>")
  .replace(/\[([^\]]+)\]\((https:\/\/[^)\s]+)\)/g,'<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
export function preview(headline,date,body,teaser) {
  const blocks = body.map((s,i)=>{
    if(s.startsWith("### ")) return "<h3>"+inline(s.slice(4))+"</h3>";
    if(s.startsWith("## ")) return "<h2>"+inline(s.slice(3))+"</h2>";
    if(/^(- |1\. )/.test(s)){
      const tag=s.startsWith("-")?"ul":"ol";
      return "<"+tag+">"+s.split("\n").map(line=>"<li>"+inline(line.replace(/^(- |\d+\. )/,""))+"</li>").join("")+"</"+tag+">";
    }
    return '<p class="'+(!i?"lead":s.startsWith("[")?"source":s.startsWith("**")?"action":"")+'">'+inline(s)+"</p>";
  });
  return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(headline)+'</title><style>'+
  'body{margin:0;background:#fffcf6;color:#11253b;font:18px/1.57 Georgia,serif}main,nav,header div{width:min(88%,720px);margin:auto}nav,footer,.source,summary{font:600 14px/1.6 system-ui}nav{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;padding:18px 0;color:#086563}header{background:#102339;color:white;padding:36px 0}h1{font-size:clamp(32px,6vw,53px);line-height:1.06;letter-spacing:-.035em;margin:12px 0}header small{color:#a4e1d8;font:600 14px system-ui}h2{font-size:29px;border-top:1px solid #ced9d5;padding-top:22px;margin:32px 0 8px}h3{font:700 21px/1.3 system-ui;margin:23px 0 8px}p{margin:10px 0}.lead{font-size:23px;margin:30px 0}.action{background:#e4f3ee;padding:14px 18px;border-left:4px solid #00726b}a,strong,summary{color:#006763}li{margin:9px 0}summary{cursor:pointer}details,footer{padding:20px 0;border-top:1px solid #c6d7d2;margin-top:25px}pre{white-space:pre-wrap;font:16px/1.55 system-ui;overflow-wrap:anywhere}</style>'+
  '<nav><span>PAVAN TURLAPATI</span><span>REVIEW COPY · UNPUBLISHED</span></nav><header><div><small>WEEKLY MASHUP &nbsp; / &nbsp; '+date+'</small><h1>'+escape(headline)+'</h1></div></header><main>'+blocks.join("")+
  '<details><summary>Preview LinkedIn post</summary><pre>'+escape(teaser)+'</pre></details><footer>AI-assisted review copy. Experiments are proposals. Links open the original sources. The proposed edition URL will work only after publication.</footer></main></html>';
}
