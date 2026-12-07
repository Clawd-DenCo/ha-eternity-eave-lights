/* Run in a browser after loading dashboard/eternity-card.js. Synthetic only. */
async function runEternityCardTests() {
  let checks=0; const assert=(v,m)=>{if(!v)throw Error(m);checks++;};
  const calls=[], card=document.createElement("eternity-card");
  const config={entity:"light.test",template_entity:"select.templates",lamp_entities:Array.from({length:56},(_,i)=>"switch.lamp_"+(i+1))};
  card.setConfig(config);document.body.append(card);
  const states={"light.test":{state:"on",attributes:{brightness:128,native_effect:"Solid",effect_speed_raw:10,white_kelvin:5000,lamp_mask:"1".repeat(56)}},
    "select.templates":{state:"Christmas mode",attributes:{options:["Christmas mode","Mask test"]}}};
  config.lamp_entities.forEach(id=>states[id]={entity_id:id,state:"on"});
  let reject=false,release;
  const hass={states,callService:async(...args)=>{calls.push(args);if(reject)throw Error("Test device rejection");if(release)await new Promise(r=>release=r);}};
  card.hass=hass;
  const click=async b=>{b.click();await new Promise(r=>setTimeout(r,0));};
  const find=text=>[...card.shadowRoot.querySelectorAll("button")].find(b=>b.textContent===text);
  try {
    assert(!/[\u00c2\u00e2\u20ac\u2122]/.test(card.shadowRoot.textContent),"No misdecoded punctuation");
    assert(card.live.textContent.includes("\u00b7"),"Runtime separator preserved");
    assert(card.shadowRoot.textContent.includes("controller\u2019s raw 10\u20131000"),"Runtime apostrophe and dash preserved");
    assert(card.effects.options.length===21,"21 effects");
    assert(card.lamps.children.length===56,"56 lamps");
    assert(card.level.value==="50","Brightness from device");
    assert(card.effects.value==="Solid","Current effect");
    assert(card.whites.find(b=>b.dataset.kelvin==="5000").getAttribute("aria-pressed")==="true","Selected white");
    card.effects.value="Vibe";card.effects.dispatchEvent(new Event("change"));card.hass=hass;
    assert(card.effects.value==="Vibe","Updates preserve draft");
    await click(find("Apply effect"));assert(calls.at(-1)[2].effect==="Vibe","Effect payload");
    await click(card.whites[0]);assert(calls.at(-1)[2].kelvin===2200,"White payload");
    card.level.value="40";card.level.dispatchEvent(new Event("input"));assert(calls.at(-1)[1]==="set_white_preset","Slider staged");
    await click(find("Apply brightness"));assert(calls.at(-1)[2].brightness===102,"Brightness mapping");
    card.showColour("rgb");card.count.value="2";card.count.dispatchEvent(new Event("change"));
    assert(card.pickers.filter(p=>!p.parentElement.hidden).length===2,"Visible colour count");
    card.pickers[0].value="#00ff00";card.pickers[1].value="#0000ff";await click(find("Apply palette"));
    assert(JSON.stringify(calls.at(-1)[2].colours)==="[[0,255,0],[0,0,255]]","Ordered RGB");
    const before=calls.length;await click(find("Load current palette"));
    assert(calls.length===before&&!card.status.textContent.includes("verified"),"Local load does not claim acknowledgement");
    card.speed.value="3";card.speed.dispatchEvent(new Event("input"));await click(find("Apply speed"));assert(calls.length===before,"Reject invalid speed");
    card.speed.value="1000";card.speed.dispatchEvent(new Event("input"));await click(find("Apply speed"));assert(calls.at(-1)[2].value===1000,"Speed payload");
    card.name.value="   ";const n=calls.length;await click(find("Save new template"));assert(calls.length===n,"Blank template rejected");
    card.name.value="Christmas mode";await click(find("Save new template"));assert(calls.length===n,"No overwrite Christmas");
    card.name.value="Evening";await click(find("Save new template"));
    assert(calls.at(-1)[2].name==="Evening"&&calls.at(-1)[2].kind==="full","Full template payload");
    await click(card.applyTemplate);assert(calls.at(-1)[2].name==="Christmas mode","Template replay");
    await click(card.lamps.children[0]);assert(calls.at(-1)[3].entity_id==="switch.lamp_1"&&calls.at(-1)[1]==="turn_off","Scoped lamp");
    reject=true;await click(card.whites[1]);assert(card.status.textContent.includes("Test device rejection"),"Visible error");reject=false;
    release=true;card.whites[0].click();const count=calls.length;card.whites[1].click();
    assert(card.busy&&card.whites.every(b=>b.disabled)&&calls.length===count,"Pending prevents duplicate writes");release();release=null;
    await new Promise(r=>setTimeout(r,0));assert(!card.busy&&!card.whites[0].disabled,"Pending releases");
    states["light.test"].state="unavailable";card.hass=hass;assert(card.power.disabled&&card.whites.every(b=>b.disabled),"Unavailable disabled");
    states["light.test"].state="off";card.hass=hass;assert(!card.power.disabled&&card.power.textContent==="Turn on","Reconnect and power");
    states["select.templates"].attributes.options=[];card.hass=hass;assert(card.applyTemplate.disabled,"Empty templates disabled");
    states["select.templates"].attributes.options=["Christmas mode"];card.hass=hass;
    delete states["switch.lamp_1"];card.hass=hass;assert(card.lamps.children[0].disabled&&!card.lamps.children[1].disabled,"Missing scoped lamp disabled");
    card.setConfig(config);assert(card.shadowRoot.querySelectorAll("article").length===1,"Reconfiguration safe");
    return {passed:checks};
  } finally {card.remove();}
}
