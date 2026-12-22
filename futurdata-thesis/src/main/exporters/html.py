"""Adapt the recovered Nespresso HTML wizard; no replacement visual template."""

from dataclasses import asdict

from .model import image_uri, visible_indicators


def payload(report, options):
    g = report.guide

    def artifact(a):
        if a is None:
            return {}
        return dict(
            node_id=a.id,
            name=a.name,
            weight=a.mass,
            weight_unit=a.unit,
            material=a.material,
            role=a.role,
            classification=a.classification,
            downstream=a.downstream,
            image={"path": image_uri(a.images[0])}
            if a.images and options.include_images
            else None,
            illustrations=[image_uri(im) for im in a.images[1:]]
            if options.include_images
            else [],
        )

    steps = []
    for p in g.procedures:
        actions = [
            dict(
                node_id=i.id,
                text=i.text,
                tools=i.tools,
                details=i.details,
                image={"path": image_uri(i.images[0])}
                if i.images and options.include_images
                else None,
                illustrations=[image_uri(im) for im in i.images[1:]]
                if options.include_images
                else [],
            )
            for i in p.instructions
        ]
        steps.append(
            dict(
                index=p.index,
                node_id=p.id,
                operation=p.name,
                input=artifact(p.input),
                tools_required=p.tools,
                actions=actions,
                outputs=[artifact(a) for a in p.outputs],
                continues_as=[artifact(a) for a in p.continues_as],
                image={"path": image_uri(p.images[0])}
                if p.images and options.include_images
                else None,
                engineering=p.indicators if options.include_engineering else (),
                details=p.details if options.include_engineering else (),
                safety=p.safety,
                description=p.description,
            )
        )
    return dict(
        schema_version="3.0",
        product=artifact(g.product),
        steps=steps,
        bill_of_materials=[artifact(a) for a in g.terminals],
        mode=g.mode,
        scope=g.scope_note,
        roots=g.root_ids,
        choices=dict(g.selected_choices),
        branches=[asdict(b) for b in g.branches],
        routes=[
            dict(
                asdict(r),
                indicators=visible_indicators(r.indicators)
                if options.include_engineering
                else (),
            )
            for r in g.routes
        ],
        valid=g.valid_for_execution,
        engineering=options.include_engineering,
        warnings=list(g.warnings) if options.include_warnings else [],
        overview=g.overview_svg if options.include_overview else "",
    )


def html_guide(report, options):
    from ..services.html_exporter.html_exporter import HTMLExporter
    from ..services.html_exporter.scripts import get_scripts

    ir = payload(report, options)
    html = HTMLExporter()._build_html(ir)
    import json

    raw = json.dumps(ir, ensure_ascii=False).replace("</", "<\\/")
    safe = (
        json.dumps(ir, ensure_ascii=False)
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )
    html = html.replace(raw, "__ARIADNE_PREPARED_JSON_PAYLOAD__", 1)
    script = get_scripts().replace(
        "const steps=ir.steps||[], product=ir.product||{}, bom=ir.bill_of_materials||[];",
        "let steps=ir.steps||[], bom=ir.bill_of_materials||[];const product=ir.product||{};",
    )
    script = script.replace("'minimalWizard:'", "'ariadneSeparation:'+ir.mode+':'")
    script = script.replace(
        '<div class="welcome-placeholder">No product image available</div>', ""
    )
    script = script.replace(
        '<select onchange="updatePart', '<select data-grade="1" onchange="updatePart'
    )
    script = script.replace(
        '<input type="number"', '<input data-mass="1" type="number"'
    )
    script = script.replace(
        "updatePart('" + chr(36) + "{k}',",
        "updatePart(" + chr(36) + "{esc(JSON.stringify(k))},",
    )
    script = script.replace(
        "document.addEventListener('keydown'",
        EXTENSIONS + "\ndocument.addEventListener('keydown'",
    )
    html = html.replace(get_scripts(), script)
    for old, new in (
        ("Disassembly Wizard", "Separation Wizard"),
        ("INTERACTIVE DISASSEMBLY GUIDE", "INTERACTIVE SEPARATION GUIDE"),
        ("Start disassembly", "Start separation"),
        ("DISASSEMBLY REPORT", "SEPARATION REPORT"),
        ("Disassembly completed", "Separation pathway report"),
        (
            "Parts removed in this step — grade each one",
            "AND output Artifacts — record observations",
        ),
        ("Starting assembly", "Starting Artifact"),
        ("<th>Component</th>", "<th>Artifact</th>"),
        ("<span>Steps</span>", "<span>Processes</span>"),
        ("<span>Components</span>", "<span>Artifacts</span>"),
        ("Remaining assembly after this step", "Continuing Artifact"),
        (
            "Follow the guided instructions to safely disassemble the product step by step, grade each recovered component, and generate a final recovery report.",
            "Follow a selected separation pathway, inspect all jointly produced Artifacts and record observations for the final report.",
        ),
        (
            '<div class="side-title">STEPS</div>',
            '<div class="side-title">PROCESSES</div>',
        ),
    ):
        html = html.replace(old, new)
    html = html.replace(
        '<div class="welcome-stats">',
        '<div id="pathwayChoices" class="pathway-choices"></div><div class="welcome-stats">',
    )
    html = html.replace(
        '<div class="nav-row">',
        '<details id="engineeringPanel" class="engineering-panel"><summary>Engineering information and safety</summary><div id="engineeringContent"></div></details><div class="nav-row">',
    )
    html = html.replace(
        '<button class="primary restart-btn"',
        '<button class="primary" onclick="downloadReport()">Download report</button><button class="primary restart-btn"',
    )
    html = html.replace("</style>", EXTRA_STYLES + "</style>")
    return html.replace("__ARIADNE_PREPARED_JSON_PAYLOAD__", safe, 1)


EXTRA_STYLES = """
.pathway-choices label{display:block;color:var(--muted);margin:8px 0}.pathway-choices select{max-width:100%;background:var(--panel2);color:var(--text);border:1px solid var(--line);border-radius:8px;padding:8px}
.pathway-choices p{font-size:13px!important;line-height:1.45!important}.pathway-choice{margin-bottom:10px}
.engineering-panel{padding:12px 18px;background:var(--panel);border:1px solid var(--line);border-radius:12px;margin-top:16px;font-size:13px}
.engineering-panel summary{cursor:pointer;color:var(--accent2)}.engineering-facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin-top:12px}
.engineering-facts div{padding:9px;border:1px solid var(--line);border-radius:8px}.engineering-facts span{display:block;color:var(--muted);font-size:11px}.engineering-facts strong{font-size:13px;font-weight:600}
.welcome-card:has(.welcome-visual:empty){grid-template-columns:1fr;max-width:960px}.welcome-visual:empty{display:none}
.instructions-panel img{max-width:100%;object-fit:contain;cursor:zoom-in}.scope-note{color:var(--muted);font-size:13px;line-height:1.5}.part-body .scope-note{color:var(--accent2)}
#overviewContent svg{width:100%;height:auto;background:#f7f9fc;border-radius:10px}.branch-list{padding:12px;margin:12px 0;border:1px solid var(--line);border-radius:10px}
"""

EXTENSIONS = r"""
const preparedSteps=[...steps], preparedTerminals=[...bom];
const preparedById=Object.fromEntries(preparedSteps.map(p=>[p.node_id,p]));
const preparedBranches=Object.fromEntries(ir.branches.map(b=>[b.artifact_id,b]));
let choices={...ir.choices},unresolved=[];
const originalSave=save;
save=function(){try{localStorage.setItem(STORAGE_KEY,JSON.stringify({currentStep,grades,started,choices}))}catch(e){}};
function resolvePresentation(){
 if(ir.mode!=='tree'){steps=[...preparedSteps];bom=[...preparedTerminals];unresolved=[];return;}
 const pending=[...ir.roots],seen=new Set(),selected=new Set(),terminalIds=new Set();unresolved=[];
 for(let n=0;n<pending.length;n++){
  const id=pending[n];if(seen.has(id))continue;seen.add(id);
  const branch=preparedBranches[id];
  if(!branch){terminalIds.add(id);continue;}
  const options=branch.alternatives.map(pair=>pair[0]);
  const chosen=options.length===1?options[0]:choices[id];
  if(!chosen||!options.includes(chosen)){unresolved.push(id);continue;}
  selected.add(chosen);preparedById[chosen].outputs.forEach(a=>pending.push(a.node_id));
 }
 steps=preparedSteps.filter(p=>selected.has(p.node_id));
 bom=preparedTerminals.filter(a=>terminalIds.has(a.node_id));
}
function chooseAlternative(artifact,process){if(process)choices[artifact]=process;else delete choices[artifact];refreshChoices();}
function chooseNamed(index){if(index==='')return;choices=Object.fromEntries(ir.routes[Number(index)].choices);refreshChoices();}
function currentRoute(){return ir.routes.find(r=>r.complete&&r.process_ids.length===steps.length&&r.process_ids.every(id=>steps.some(p=>p.node_id===id)));}
function refreshChoices(){
 resolvePresentation();currentStep=0;save();renderChoices();renderWelcome();renderSidebar();renderOverview();bindWelcome();
}
function renderChoices(){
 const host=document.getElementById('pathwayChoices');if(!host)return;
 host.innerHTML='<p>'+esc(ir.scope)+'</p>';
 if(ir.mode==='tree'){
  if(ir.routes.length){const label=document.createElement('label');label.textContent='Named pathway';const picker=document.createElement('select');picker.id='namedRoute';picker.add(new Option('Custom / choose alternatives',''));ir.routes.forEach((r,i)=>picker.add(new Option(r.name+(r.complete?'':' (incomplete)'),String(i))));picker.onchange=()=>chooseNamed(picker.value);host.append(label,picker);}
  ir.branches.filter(b=>b.alternatives.length>1).forEach(b=>{const box=document.createElement('div');box.className='pathway-choice';const label=document.createElement('label');label.textContent='OR — '+b.name;const picker=document.createElement('select');picker.dataset.choice=b.artifact_id;picker.add(new Option('Choose one Process…',''));b.alternatives.forEach(([id,name])=>picker.add(new Option(name,id)));picker.value=choices[b.artifact_id]||'';picker.onchange=()=>chooseAlternative(b.artifact_id,picker.value);box.append(label,picker);host.appendChild(box);});
 }
 if(unresolved.length){const note=document.createElement('p');note.className='summary-warning';note.textContent='Resolve '+unresolved.length+' reachable OR choice(s) before starting.';host.appendChild(note);}
 if(!ir.valid){const note=document.createElement('p');note.className='summary-warning';note.textContent='Incomplete tree: documentation only; not an executable guide.';host.appendChild(note);}
 const start=document.querySelector('.welcome-start');if(start)start.disabled=!!unresolved.length||!ir.valid;
}
const oldInit=init;init=function(){try{const saved=JSON.parse(localStorage.getItem(STORAGE_KEY)||'{}');if(ir.mode==='tree')choices={...choices,...saved.choices};}catch(e){}resolvePresentation();oldInit();grades=Object.assign(Object.create(null),grades);renderChoices();bindWelcome();};
function bindWelcome(){document.querySelectorAll('#welcomeImage img').forEach(im=>im.onclick=()=>openImage(im.src));}
const oldStart=startWizard;startWizard=function(){if(unresolved.length||!ir.valid)return;if(!steps.length){showSummary();return;}oldStart();};
const oldActions=renderActions;renderActions=function(actions){oldActions(actions);actions.forEach((a,i)=>{const box=document.querySelectorAll('#actionsList .instruction')[i];if(!box)return;const body=box.lastElementChild;box.querySelectorAll("img").forEach(im=>im.onclick=()=>openImage(im.src));(a.details||[]).forEach(t=>{const p=document.createElement('p');p.className='meta';p.textContent=t;body.appendChild(p);});(a.illustrations||[]).forEach(path=>{const im=document.createElement('img');im.src=path;im.alt=a.text;im.className='instruction-image';im.onclick=()=>openImage(path);body.appendChild(im);});});};
function engineeringFacts(rows){return '<div class="engineering-facts">'+rows.map(([k,v])=>'<div><span>'+esc(k)+'</span><strong>'+esc(v)+'</strong></div>').join('')+'</div>';}
const oldOutputs=renderOutputs;renderOutputs=function(outputs){oldOutputs(outputs);outputs.forEach((a,i)=>{const card=document.querySelectorAll('#outputsList .part-card')[i];if(!card)return;const meta=card.querySelector('.meta');const rows=[];if(a.weight!=null)rows.push('Mass: '+a.weight+' '+(a.weight_unit||''));if(a.material)rows.push('Materials: '+a.material);if(a.color)rows.push('Color: '+a.color);meta.textContent=rows.join(' · ');card.querySelector('select').dataset.grade=String(a.node_id);card.querySelector('input').dataset.mass=String(a.node_id);});};
const oldSidebar=renderSidebar;renderSidebar=function(){oldSidebar();document.querySelectorAll('.step-copy small').forEach((el,i)=>{const p=steps[i];if(p)el.textContent=p.outputs.length+' AND outputs · '+p.actions.length+' instructions';});};
function extraViews(paths,host){if(!paths?.length)return;const details=document.createElement('details');const summary=document.createElement('summary');summary.textContent='Additional views';details.appendChild(summary);paths.forEach(path=>{const im=document.createElement('img');im.src=path;im.alt='Additional Artifact view';im.style.maxHeight='100px';im.style.maxWidth='100%';im.style.objectFit='contain';im.onclick=()=>openImage(path);details.appendChild(im);});host.appendChild(details);}
const oldStep=renderStep;renderStep=function(){oldStep();const p=steps[currentStep];if(!p)return;
 document.querySelectorAll('#actionsList img').forEach(im=>im.onclick=()=>openImage(im.src));
 extraViews(p.input?.illustrations,document.getElementById('imageBox'));document.querySelectorAll('#outputsList .part-body').forEach((box,i)=>extraViews(p.outputs[i]?.illustrations,box));
 document.getElementById('stepCounter').textContent='PROCESS '+(currentStep+1)+' OF '+steps.length;
 const panel=document.getElementById('engineeringPanel');panel.hidden=!ir.engineering&&!p.safety.length;panel.querySelector('summary').textContent=ir.engineering?'Engineering information and safety':'Safety and preconditions';
 document.getElementById('engineeringContent').innerHTML=engineeringFacts(p.engineering)+
 (p.description?'<p>'+esc(p.description)+'</p>':'')+(p.safety.length?'<h4>Safety and preconditions</h4><ul>'+p.safety.map(t=>'<li>'+esc(t)+'</li>').join('')+'</ul>':'')+
 p.details.map(([k,v])=>'<p><strong>'+esc(k)+':</strong> '+esc(v)+'</p>').join('');
 const cards=document.querySelectorAll('#outputsList .part-body');p.outputs.forEach((a,i)=>{if(!cards[i])return;const note=document.createElement('p');note.className='scope-note';note.textContent=(a.downstream.length?'Intermediate / continuing Artifact':'Terminal Artifact')+' · AND output';cards[i].insertBefore(note,cards[i].children[1]||null);});
 const continues=document.getElementById('continuesAs');p.continues_as.forEach(a=>(a.downstream||[]).filter(id=>steps.some(s=>s.node_id===id)).forEach(id=>{const b=document.createElement('button');b.className='secondary';b.textContent='Continue: '+preparedById[id].operation;b.onclick=()=>goToStep(steps.findIndex(s=>s.node_id===id));continues.appendChild(b);}));
};
const oldOverview=renderOverview;renderOverview=function(){oldOverview();document.getElementById('overviewContent').innerHTML+='<p class="scope-note">'+esc(ir.scope)+'</p>'+ir.overview+ir.branches.map(b=>'<div class="branch-list"><strong>'+esc(b.name)+'</strong><p>'+(b.alternatives.length>1?'OR alternatives: ':'Process: ')+b.alternatives.map(pair=>esc(pair[1])).join(' · ')+'</p></div>').join('');};
const oldSummary=renderSummary;renderSummary=function(){oldSummary();const route=currentRoute();const box=document.getElementById('summaryWarning');
 box.innerHTML+='<p class="scope-note">Terminal Artifacts are not automatically recovered materials. Grading and destinations are observations/suggestions and do not alter engineering results.</p>'+
 (ir.engineering&&route?engineeringFacts(route.indicators):ir.engineering?'<p class="scope-note">Custom pathway: calculate and save this configuration in ARIADNE for authoritative totals. This document does not recalculate engineering.</p>':'')+
 (ir.warnings.length?'<details class="engineering-panel"><summary>Scope and warnings</summary>'+ir.warnings.map(w=>'<p>'+esc(w)+'</p>').join('')+'</details>':'');
};
function downloadReport(){const route=currentRoute();const data={project:product.name,scope:ir.scope,choices,processes:steps.map(s=>({id:s.node_id,name:s.operation})),terminal_artifacts:bom.map(a=>({id:a.node_id,name:a.name,nominal_mass:a.weight,unit:a.weight_unit,observations:grades[a.node_id]||{}})),engineering:ir.engineering&&route?route.indicators:null,engineering_note:'Observations do not modify source quantities or engineering results.',warnings:ir.warnings};
 const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='separation-recovery-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
"""
