// Inference port of reader.py and the single-session evaluator in memory/engine.py.
const model=__PARAMS__, w={};
for(const [k,v] of Object.entries(model.weights)){
  w[k]=new Float32Array(Uint8Array.from(atob(v),x=>x.charCodeAt(0)).buffer);
}
function linear(layer,x,relu=false){
  const matrix=w[layer+'.weight'], out=w[layer+'.bias'].slice();
  for(let i=0;i<out.length;i++){
    let value=out[i];
    for(let k=0;k<x.length;k++)value+=matrix[i*x.length+k]*x[k];
    out[i]=relu?Math.max(value,0):value;
  }
  return out;
}
function highest(x){
  const maximum=Math.max(...x);
  return [x.indexOf(maximum),1/Array.from(x).reduce((v,z)=>v+Math.exp(z-maximum),0)];
}
function predict(words){
  let x=words.map((word,i)=>{
    const key=word.toLowerCase(), id=Object.hasOwn(model.vocab,key)?model.vocab[key]:1;
    return Float32Array.of(...w['emb.weight'].slice(16*id,16*id+16),Number(/^[A-Z]/.test(word)),
                           Number(i===0),Number(i===words.length-1),Number(id===1));
  });
  for(const name of ['first','second']){
    x=x.map((v,j)=>{
      const window=new Float32Array(5*v.length);
      for(let k=-2;k<=2;k++)if(x[j+k])window.set(x[j+k],(k+2)*v.length);
      return linear(name,window,true);
    });
  }
  const pool=x[0].map((_,i)=>Math.max(...x.map(row=>row[i])));
  return {op:highest(linear('operation',pool)),roles:x.map(row=>highest(linear('roles',row)))};
}
function check(ok,msg){if(!ok)throw new Error(msg)}
const includes=(list,word)=>list.split(' ').includes(word);
function clause(text,query){
  const words=Array.from(text.replaceAll('’',"'").matchAll(/[A-Za-z]+(?:-[A-Za-z]+)*(?:'[a-zA-Z]+)?|[^\sA-Za-z]/g))
    .filter(m=>!['?','!',','].includes(m[0])).map(m=>({text:m[0],start:m.index,end:m.index+m[0].length}));
  check(words.length>0&&words.length<=28&&words.every(t=>/^[a-z]+(?:-[a-z]+)*$/i.test(t.text)),
        'Try a shorter sentence with single-word names and simple punctuation.');
  const {op:[idx,prob],roles}=predict(words.map(t=>t.text));
  const low=words.map(t=>t.text.toLowerCase()),has=s=>low.some(x=>includes(s,x));
  const op=model.ops[idx], field=n=>words.filter((t,i)=>roles[i][0]===n).map(t=>t.text);
  words.forEach((t,i)=>t.role=roles[i][0]);
  check(prob>=model.op_min&&roles.every(r=>r[1]>=model.role_min),'The reader is uncertain. Try rephrasing one instruction at a time.');
  check(words.every((t,i)=>t.role!==0||Object.hasOwn(model.vocab,low[i])),
        'The reader would skip an unfamiliar word. Please rephrase the instruction or question.');
  check(op!=='reject'&&(op==='query')===query,'The reader could not identify a supported instruction or question.');
  const phrase=' '+low.join(' ')+' ';
  check(!low.some(x=>model.unsupported.includes(x))&&!model.unresolved.some(s=>phrase.includes(' '+s+' ')),
        'Please remove alternatives or conditions and use today or tomorrow.');
  const fallback=op==='default'&&/^if (?:nothing matches|no (?:label|rule) (?:matches|applies)) use [a-z-]+$/.test(low.join(' '));
  if(has('if when provided pending assuming once while subject depending conditional requires approved approval otherwise-if')){
    check(fallback,
          'This condition needs more information before the rule can apply.');
  }
  check((!has('no')||fallback)&&!has(query?'never cannot':'not never cannot stop except ignore and it them there here him her those these'),
        'Use one positive assignment per sentence with explicit names.');
  const days=field(3).map(x=>x.toLowerCase());
  check(days.length<=1&&days.join()===low.filter(x=>includes('today tomorrow',x)).join()&&
        (!days.length||includes('assign default query',op)),'The time limit is unclear.');
  const day=days[0]||'any',names=field(2);
  check(names.length===Number(includes('assign default',op))&&names.every(x=>
        !model.vague.includes(x.toLowerCase())&&!includes('today tomorrow',x.toLowerCase())&&/^[A-Z]/.test(x)),
        'Use one capitalized place name for each assignment.');
  const tags=field(1).map(x=>x.toLowerCase()),exclude=field(4).map(x=>x.toLowerCase());
  check(tags.concat(exclude).every(x=>!model.vague.includes(x)&&!includes('rule instruction priority the this those a an instead not no except unless never only all any and or today tomorrow yesterday always everything nothing else',x)),
        'Name the category explicitly.');
  let record;
  if(query){
    check(day!=='any'&&[1,2].includes(tags.length)&&new Set(tags).size===tags.length,
          'Ask about today or tomorrow and one or two categories.');
    check(exclude.length===low.filter(x=>x==='not').length&&exclude.length<=1&&!tags.includes(exclude[0])&&
          (!exclude.length||(tags.length===1&&low.indexOf('not')<words.findIndex(t=>t.role===4)))&&
          (!has('and')||tags.length+exclude.length>=2),'Please make the categories and exclusions explicit.');
    record=[day,tags];
  }else{
    check(!exclude.length&&tags.length===Number(!includes('default reset',op)), 'Use one category per assignment.');
    if(includes('default reset',op))check(has('default fallback usual normally matches applies other unmatched else otherwise rest standard'),'No clear default was found.');
    if(includes('withdraw reset',op))check(has('withdraw withdrawn cancel cancelled canceled remove revoke revoked delete forget drop clear void'),'No clear cancellation was found.');
    if(op==='prefer')check(has('priority prioritise prioritize first precedence wins prefer overrides outranks beats'),'No clear priority was found.');
    const tag=tags[0]||'*';
    record=includes('assign default',op)?['set',tag,names[0],day]:[op==='prefer'?'prefer':'withdraw',tag];
  }
  return {text,words,op,record};
}
function decide(history,[day,tags]){
  const active=new Map(), known=new Set(), reasons=[];
  let preferred=null,rule=-1;
  history.forEach(([op,tag,d,when],i)=>{
    if(op==='set')known.add(tag);
    if(op==='withdraw')check(known.has(tag),'A withdrawal must refer to a recorded assignment.');
    if(op==='prefer'){
      if(rule>=0)reasons[rule]='Replaced priority';
      preferred=tag;rule=i;reasons.push('Priority unused');
    }else if(tag!=='*'&&!tags.includes(tag))reasons.push('Other category');
    else if(op==='withdraw'){
      if(active.has(tag))reasons[active.get(tag).i]='Withdrawn';
      active.delete(tag);reasons.push('Withdrawal');
    }else if(when!=='any'&&when!==day)reasons.push('Outside day');
    else{
      if(active.has(tag))reasons[active.get(tag).i]='Replaced';
      active.set(tag,{d,i});reasons.push('Active');
    }
  });
  if(active.has('*')&&active.size>1){reasons[active.get('*').i]='Default unused';active.delete('*')}
  if(active.has(preferred)&&active.size>1){
    for(const [tag,val] of active)if(tag!==preferred){reasons[val.i]='Lower priority';active.delete(tag)}
    reasons[rule]='Priority used';
  }
  const candidates=Array.from(active.values()).sort((a,b)=>a.i-b.i);
  const support=candidates.map(c=>c.i+1);
  const conflict=new Set(candidates.map(x=>x.d.toLowerCase())).size>1;
  for(const x of candidates)reasons[x.i]=conflict?'Conflict':'Selected';
  return {answer:conflict||!candidates.length?'UNKNOWN':candidates.at(-1).d,support,reasons,conflict};
}
function runReader(rules,question){
  try{
    check(rules.length<=4096&&question.length<=512,'Shorten the text.');
    const parts=rules.trim().replace(/\.$/,'').split('.');
    check(parts.length<=32&&!rules.includes('?'),'Use statements in the rule box.');
    const clauses=parts.map(s=>clause(s.trim(),false));
    const query=clause(question.trim().replace(/\?$/,''),true);
    const result=decide(clauses.map(z=>z.record),query.record);
    return {...result,clauses,query};
  }catch(error){return {answer:'CLARIFY',message:error.message}}
}
