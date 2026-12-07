/* HA-only editor; all commands await the integration's fresh device readback. */
class EternityCard extends HTMLElement {
  setConfig(config) { if (!config.entity || !config.template_entity) throw Error("entity and template_entity required"); this.config=config; }
  set hass(hass) { this._hass=hass; if (!this.root) this.render(); this.update(); }
  getCardSize() { return 12; }
  node(tag, text, parent=this.root) { const n=document.createElement(tag); if(text!==undefined)n.textContent=text; parent.append(n); return n; }
  button(text, fn, parent=this.root) { const b=this.node("button",text,parent); b.onclick=()=>this.run(fn); return b; }
  async run(fn) {
    if(this.busy)return;
    this.busy=true; this.status.textContent="Waiting for device verification…";
    try { await fn(); this.status.textContent="Command acknowledged by device. Physical output is not colour-calibrated."; }
    catch(e) { this.status.textContent="Failed: "+e.message; }
    finally {this.busy=false;}
  }
  call(service,data) { return this._hass.callService("eternity_eave_lights",service,data,{entity_id:this.config.entity}); }
  render() {
    this.attachShadow({mode:"open"}); this.root=this.shadowRoot;
    const style=this.node("style"); style.textContent=`
      :host{display:block}section{padding:16px;background:var(--ha-card-background,var(--card-background-color));border-radius:12px;color:var(--primary-text-color);font:16px sans-serif}
      button,input,select{font:inherit;padding:9px;margin:4px;max-width:100%;box-sizing:border-box}
      button{cursor:pointer}button:focus-visible{outline:3px solid var(--primary-color)}
      .row{display:flex;flex-wrap:wrap;align-items:center;gap:4px}.lamps{display:grid;grid-template-columns:repeat(4,1fr)}
      .lamps button[aria-pressed=true]{background:var(--primary-color);color:var(--text-primary-color)}
      p{line-height:1.4}input[type=color]{width:52px;height:44px;padding:3px}
    `;
    const section=this.node("section"); this.root=section;
    this.node("h2","Eternity controls"); this.live=this.node("p");
    this.status=this.node("p");this.status.setAttribute("role","status");this.status.setAttribute("aria-live","polite");
    this.button("Power on",()=>this._hass.callService("light","turn_on",{}, {entity_id:this.config.entity}));
    this.button("Power off",()=>this._hass.callService("light","turn_off",{}, {entity_id:this.config.entity}));
    this.node("h3","Effect / brightness / raw speed");
    this.effects=this.node("select");this.effects.setAttribute("aria-label","Native effect");
    this.button("Apply effect",()=>this._hass.callService("light","turn_on",{effect:this.effects.value},{entity_id:this.config.entity}));
    this.level=this.node("input");Object.assign(this.level,{type:"number",min:0,max:255,value:255});this.level.setAttribute("aria-label","Brightness 0 to 255");
    this.button("Apply brightness",()=>this._hass.callService("light","turn_on",{brightness:Number(this.level.value)},{entity_id:this.config.entity}));
    this.speed=this.node("input");Object.assign(this.speed,{type:"number",min:10,max:1000,value:10});this.speed.setAttribute("aria-label","Raw speed 10 to 1000");
    this.button("Apply speed",()=>this.call("set_speed",{value:Number(this.speed.value)}));
    this.node("h3","White presets");
    const whites=this.node("div");whites.className="row";
    for(const kelvin of [2200,2700,3000,4000,5000,6000])this.button(kelvin+"K",()=>this.call("set_white_preset",{kelvin}),whites);
    this.node("h3","Ordered RGB palette");
    this.node("p","Edit locally, then Apply. Replaces white with RGB; preserves effect, speed, brightness and power.");
    this.count=this.node("select");this.count.setAttribute("aria-label","Palette colour count");
    for(let i=1;i<=6;i++){const o=this.node("option",String(i),this.count);o.value=i;}
    this.colours=this.node("div");this.colours.className="row";
    this.pickers=Array.from({length:6},()=>{const i=this.node("input",undefined,this.colours);i.type="color";i.value="#ff0000";return i;});
    this.pickers.forEach((p,i)=>p.setAttribute("aria-label","Palette colour "+(i+1)));
    this.button("Load reported RGB palette",()=>{const p=this._hass.states[this.config.entity]?.attributes.palette;if(!p)throw Error("Current program has no reported RGB palette");this.count.value=p.length;p.forEach((rgb,i)=>this.pickers[i].value="#"+rgb.map(c=>c.toString(16).padStart(2,"0")).join(""));});
    this.button("Apply palette",()=>this.call("set_palette",{colours:this.pickers.slice(0,Number(this.count.value)).map(p=>[1,3,5].map(i=>parseInt(p.value.slice(i,i+2),16)))}));
    this.node("h3","Custom Templates — Home Assistant");
    this.node("p","Separate from vendor-app templates. Mask templates store enabled lamps only. Full-state templates include colour/effect/speed, brightness, mask and power. Existing templates cannot be overwritten.");
    this.templates=this.node("select");this.templates.setAttribute("aria-label","HA Custom Template");
    this.button("Apply template",()=>this.call("apply_template",{name:this.templates.value}));
    this.name=this.node("input");this.name.placeholder="New template name";this.name.maxLength=80;this.name.setAttribute("aria-label","New HA template name");
    this.kind=this.node("select");for(const k of ["mask","full"]){const o=this.node("option",k,this.kind);o.value=k;}
    this.kind.setAttribute("aria-label","Template kind");
    this.button("Save new template",()=>this.call("save_template",{name:this.name.value,kind:this.kind.value}));
    this.node("h3","Enabled lamps");
    this.node("p","Controller indices, not a verified physical layout. Each click is one verified command.");
    this.lamps=this.node("div");this.lamps.className="lamps";
  }
  update() {
    const s=this._hass.states[this.config.entity];if(!s){this.live.textContent="Entity unavailable";return;}
    const a=s.attributes;this.live.textContent=s.state+" · "+a.native_effect+" · speed "+a.effect_speed_raw+" · "+(a.white_kelvin?a.white_kelvin+"K":(a.palette?.length||"?")+" RGB colours");
    const fill=(node,values)=>{if(JSON.stringify(values)!==node.dataset.options){const selected=node.value;node.replaceChildren();for(const v of values){const o=document.createElement("option");o.textContent=v;o.value=v;node.append(o);}if(values.includes(selected))node.value=selected;node.dataset.options=JSON.stringify(values);}};
    fill(this.effects,["Blocking","Chain","Chase","Collide","Drift","Fade Melt","Fade Shift","Flame","Lightning","Morph","Pulse","Shimmer","Shuffle","Solid","Stacking","Strobe","Thunderstorm","Twinkle","Wave","Wave Chase","Vibe"]);
    fill(this.templates,this._hass.states[this.config.template_entity]?.attributes.options||[]);
    const mask=a.lamp_mask||"";
    if(this.lamps.children.length!==mask.length){this.lamps.replaceChildren();for(let i=0;i<mask.length;i++)this.button(String(i+1),()=>{
      const sw=this._hass.states[this.config.lamp_entities?.[i]];
      if(!sw)throw Error("Lamp entity missing");
      return this._hass.callService("switch",sw.state==="on"?"turn_off":"turn_on",{}, {entity_id:sw.entity_id});
    },this.lamps);}
    [...this.lamps.children].forEach((b,i)=>{b.setAttribute("aria-label","Lamp "+(i+1));b.setAttribute("aria-pressed",mask[i]==="1");});
  }
}
customElements.define("eternity-card",EternityCard);
window.customCards=window.customCards||[];
window.customCards.push({type:"eternity-card",name:"Eternity controls",description:"Native effects, White presets, ordered RGB palettes and HA-only custom templates"});
