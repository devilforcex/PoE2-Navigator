/* Local synthetic browser check for the visual draft. Never loads a profile. */
(async function(){
  'use strict';
  const result=document.getElementById('result'),checks=[];
  function check(condition,label){if(!condition)throw Error(label);checks.push(label);}
  const xml=new DOMParser().parseFromString(`<PathOfBuilding2>
    <Skills activeSkillSet="1"><SkillSet id="1" title="First"/><SkillSet id="2" title="Second"/></Skills>
    <Items activeItemSet="1"><ItemSet id="1"/><ItemSet id="2"/></Items>
    <Tree activeSpec="1"><Spec/><Spec><WeaponSet1 nodes="1,2"/><WeaponSet2 nodes="3,4"/></Spec></Tree>
  </PathOfBuilding2>`,'application/xml').documentElement;
  const variants=window.NavigatorBuildVariants,choices=variants.describe(xml);
  const gear=['Weapon 1','Helmet','Body Armour','Gloves','Boots','Ring 1','Ring 2','Amulet','Belt','Charm 1']
    .map(slot=>[slot,'Rarity: RARE\nTest '+slot+'\nItem Level: 10\nImplicits: 0',null]);
  const data={title:'Synthetic build',gear,skillGroups:[{label:'Clear',slot:'Weapon 1',weaponSets:[1],
    gems:[{name:'Lightning Arrow',level:12,quality:20},{name:'Innervate',level:8}]},
    {label:'Boss',slot:'Weapon 2',gems:[{name:'Lightning Rod',level:10}]}],
    passive:{version:'1_0',nodes:[1,2],specialised:false},notes:['Review the recorded set.']};
  let journal={title:'Synthetic quest',description:'Journal guidance',boss:{name:'Test boss',bg:'Existing note'}},opened=0;
  function render(panel,selection){
    const view=window.NavigatorBuildView.render(panel,data,{getJournal:()=>journal,openJournal:()=>opened++});
    window.NavigatorPassiveView.render(view.treeHost,data.passive);
    variants.render(panel,xml,choices,selection,next=>render(panel,variants.select(choices,next)));
  }
  try{
    const ui=document.getElementById('ui-test'),active=ui.querySelector('.site-nav button');
    check(getComputedStyle(active).color==='rgb(255, 255, 255)','navigation text is white');
    check(getComputedStyle(active).boxShadow.includes('rgb(255, 59, 48)'),'active accent is red');
    check(getComputedStyle(ui.querySelector('.banner')).display==='none','non-journal views hide journal banner');
    check(getComputedStyle(ui.querySelector('.site-action')).color==='rgb(255, 255, 255)','primary action text is white');
    ui.remove();
    const wide=document.getElementById('wide'),narrow=document.getElementById('narrow');
    render(wide,variants.select(choices,null));render(narrow,variants.select(choices,null));
    const tab=key=>[...wide.querySelectorAll('[role=tab]')].find(b=>b.textContent===key);
    const selected=()=>wide.querySelector('[role=tab][aria-selected=true]');
    const visiblePanels=()=>[...wide.querySelectorAll('[role=tabpanel]')].filter(p=>!p.closest('[hidden]'));
    check(selected()===tab('Инвентар')&&visiblePanels().length===1,'inventory is the default section');
    tab('Умения').click();
    check(selected()===tab('Умения')&&!!visiblePanels()[0].querySelector('.nbv-skill-card'),'skills tab shows skills only');
    const skillTabs=[...visiblePanels()[0].querySelectorAll('.nbv-skill-tab')];
    check(skillTabs.length===2&&skillTabs[0].getAttribute('aria-selected')==='true','skill names are buttons');
    skillTabs[1].click();
    check(skillTabs[1].getAttribute('aria-selected')==='true'&&
      [...visiblePanels()[0].querySelectorAll('.nbv-skill-card')].filter(p=>!p.hidden).length===1,'skill button selects its details');
    skillTabs[1].dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowUp',bubbles:true}));
    check(skillTabs[0].getAttribute('aria-selected')==='true','skill keyboard navigation works');
    tab('Умения').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));
    check(selected()===tab('Пасивно дърво')&&document.activeElement===selected()&&!!visiblePanels()[0].querySelector('.npv'),'keyboard opens tree');
    tab('Показатели').click();
    check(selected()===tab('Показатели')&&visiblePanels().length===1,'stats tab selected');
    tab('Насоки').click();
    check(visiblePanels()[0].querySelector('.nbv-guide-card')?.textContent.includes('Synthetic quest'),'journal guidance is shown');
    [...visiblePanels()[0].querySelectorAll('button')].find(b=>b.textContent==='Отвори журнала').click();
    check(opened===1,'journal shortcut opens without editing progress');
    journal={title:'Another quest',description:'Updated guidance'};
    tab('Показатели').click();tab('Насоки').click();
    check(visiblePanels()[0].querySelector('.nbv-guide-card')?.textContent.includes('Another quest'),'journal guidance refreshes');
    [...visiblePanels()[0].querySelectorAll('button')].find(b=>b.textContent==='Пасивно дърво').click();
    check(selected()===tab('Пасивно дърво'),'review shortcut opens the tree tab');
    tab('Инвентар').click();
    const grid=wide.querySelector('.nbv-gear-grid');
    check(grid.dataset.layout==='inventory','inventory defaults on');
    check(wide.querySelectorAll('.nbv-gear-card').length===10,'all items remain reachable');
    check(!!wide.querySelector('.nbv-gear-extra .nbv-gear-card'),'unknown slot stays separate');
    const card=grid.querySelector('[data-slot-area=helmet]');card.click();
    check(wide.querySelector('dialog').open,'item drawer opens');
    wide.querySelector('.nbv-item-close').click();
    check(!wide.querySelector('dialog').open&&document.activeElement===card,'drawer closes and restores focus');
    const modes=wide.querySelectorAll('.nbv-layout-button');modes[1].click();
    check(grid.dataset.layout==='list'&&modes[1].getAttribute('aria-pressed')==='true','list toggle works');
    modes[0].click();
    const selects=wide.querySelectorAll('.nbvar-controls select');
    selects[0].value='2';selects[1].value='2';selects[2].value='2';selects[0].dispatchEvent(new Event('change'));
    check(wide.querySelector('.nbvar-stages span')?.textContent==='Ръчно съчетание','explicit stage selection works');
    wide.querySelector('.nbvar-advanced').open=true;
    wide.querySelector('input[aria-label="Име на вариант"]').value='Campaign';
    [...wide.querySelectorAll('button')].find(b=>b.textContent==='Запази вариант').click();
    const stage=[...wide.querySelectorAll('.nbvar-stages button')].find(b=>b.textContent==='Campaign');
    check(!!stage,'named stage is available');stage.click();
    check([...wide.querySelectorAll('.nbvar-stages button')].some(b=>b.textContent==='Campaign'&&b.getAttribute('aria-pressed')==='true'),'named stage is selected');
    check(window.NavigatorPassiveView.readWeaponSets(xml.querySelector('Spec:last-child')).length===2,'weapon records parse separately');
    check(window.NavigatorArt.passiveUrl('Art/2DArt/SkillIcons/passives/BowDamage.png')?.endsWith('/BowDamage.webp'),'tree icon path resolves');
    check(wide.querySelector('.npv-art-toggle').getAttribute('aria-pressed')==='false','external tree art starts off');
    const tree=document.getElementById('tree-test'),pv=window.NavigatorPassiveView;
    const graph=pv.parseExport({tree:'Default',nodes:{
      '1':{skill:1,name:'First passive',x:0,y:0,isNotable:true,stats:Array(16).fill('10% increased Damage with a long description')},
      '2':{skill:2,name:'Second passive',x:100,y:100,stats:['5% increased Life'],in:['1']}
    }});
    pv.mountGraph(tree,graph,[1,2]);
    const canvas=tree.querySelector('canvas'),rect=canvas.getBoundingClientRect();
    const camera=pv.fit(graph.bounds,canvas.clientWidth,canvas.clientHeight);
    const point=pv.project(graph.nodes.get(1),camera,canvas.clientWidth,canvas.clientHeight);
    canvas.dispatchEvent(new PointerEvent('pointermove',{pointerType:'mouse',clientX:rect.left+point.x,clientY:rect.top+point.y}));
    const popup=tree.querySelector('.npv-float'),bounds=popup.getBoundingClientRect();
    check(!popup.hidden&&popup.textContent.includes('First passive'),'hover opens floating details');
    canvas.dispatchEvent(new PointerEvent('pointermove',{pointerType:'mouse',clientX:rect.left+point.x+2,clientY:rect.top+point.y+2}));
    check(popup.getBoundingClientRect().left===bounds.left,'preview stays still while reading');
    check(bounds.left>=0&&bounds.top>=0&&bounds.right<=innerWidth+1&&bounds.bottom<=innerHeight+1,'floating details stay inside viewport');
    check(getComputedStyle(popup).overflowY==='auto'&&popup.scrollHeight>popup.clientHeight,'long details scroll inside popup');
    popup.scrollTop=50;popup.dispatchEvent(new Event('scroll',{bubbles:true}));
    check(popup.scrollTop>0,'popup scroll is retained');
    const row=tree.querySelector('.npv-node');row.click();
    check(!popup.hidden&&document.activeElement===popup,'keyboard selection pins and focuses details');
    document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
    check(popup.hidden&&document.activeElement===row,'Escape closes and restores focus');
    tree.remove();
    check(await window.NavigatorPoBImport.decode('eJyzCUgsyfBPcyrNzEnJzEs3srMBM_XtbPTRZQBLpA8B')===
      '<PathOfBuilding2><Build/></PathOfBuilding2>','compressed PoB code decodes in browser');
    let applied=null,undone=false;
    window.NavigatorPoBImport.bind({
      preview:value=>({title:'Synthetic Ranger',skillGroups:[{}],gear:[{}],profileName:'Test',context:'same'}),
      apply:(value,context)=>{applied={value,context};return {valid:()=>!undone,undo:()=>{undone=true;}};}
    });
    document.getElementById('pobOpen').click();
    const dialog=document.querySelector('.pob-dialog'),input=dialog.querySelector('textarea');
    input.value='<PathOfBuilding2><Build/></PathOfBuilding2>';input.dispatchEvent(new Event('input'));
    const buttons=[...dialog.querySelectorAll('button')];
    buttons.find(b=>b.textContent==='Преглед').click();
    await new Promise(resolve=>setTimeout(resolve,0));
    const commit=buttons.find(b=>b.textContent==='Зареди в текущия профил');
    check(!commit.disabled&&dialog.querySelector('.pob-preview').textContent.includes('Synthetic Ranger'),'PoB preview is explicit');
    commit.click();
    check(applied?.context==='same'&&!document.getElementById('pobUndoBar').hidden,'PoB apply offers undo');
    document.getElementById('pobUndo').click();
    check(undone&&document.getElementById('pobUndoBar').hidden,'PoB undo works');
    for(const panel of [wide,narrow])check(panel.scrollWidth<=panel.clientWidth+1,'no horizontal overflow at '+panel.clientWidth);
    result.dataset.status='pass';result.textContent='PASS\n'+checks.join('\n');
  }catch(e){result.dataset.status='fail';result.textContent='FAIL: '+e.message+'\n'+checks.join('\n');}
})();
