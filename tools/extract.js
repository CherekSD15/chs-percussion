const fs=require('fs');const s=fs.readFileSync(process.argv[2],'utf8');
const a=s.indexOf('const D=(y,m,d)=>'),b=s.indexOf('\n',s.indexOf('const partOf='));
let code=s.slice(a,b);
const out=new Function(code+`;
const iso=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
return {nights:nights.map(n=>({d:iso(n.d),k:n.k,name:n.name,sat:!!n.sat,slots:n.slots})),ENS:ENS.map(iso),LES:LES.map(iso),SOLO,SOLO_T,ENSEMBLE,ALL,LEVELS,NOTES,PIECES,PARTS,ASSIGN,PARTLINK};`)();
fs.writeFileSync(process.argv[3]||'data.json',JSON.stringify(out,null,1));console.log(Object.keys(out),out.nights.length);
