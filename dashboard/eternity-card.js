/* Dependency-free HA card. Editors are staged; device state is never optimistic. */
class EternityCard extends HTMLElement {
  setConfig(config) {
    if (!config.entity || !config.template_entity) throw Error("entity and template_entity required");
    this.config = config;
    this.levelDirty = this.effectDirty = this.speedDirty = false; this.editorInitialized = false;
    if (this.shadowRoot) { this.shadowRoot.replaceChildren(); this.root = null; this.render(); this.update(); }
  }
  set hass(hass) { this._hass = hass; if (!this.root) this.render(); this.update(); }
  getCardSize() { return 14; }
  node(tag, text, parent = this.root, cls) {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    parent.append(n); return n;
  }
  button(text, fn, parent, primary = false) {
    const b = this.node("button", text, parent, primary ? "primary" : "");
    b.type = "button"; b.onclick = fn; return b;
  }
  command(text, fn, parent, success, primary = false) {
    const b = this.button(text, () => this.run(fn, success), parent, primary);
    b.dataset.command = ""; return b;
  }
  field(text, parent, type = "select") {
    const label = this.node("label", undefined, parent, "field");
    this.node("span", text, label);
    return this.node(type, undefined, label);
  }
  option(select, value, text = value) { const o = this.node("option", text, select); o.value = value; }
  note(text, parent) { return this.node("p", text, parent, "hint"); }
  group(title, hint, parent) {
    const g = this.node("div", undefined, parent, "group");
    this.node("h3", title, g); if (hint) this.note(hint, g); return g;
  }
  async run(fn, success = "Device verified the command.") {
    if (this.busy) return;
    this.busy = true; this.feedback("Sending \u00b7 waiting for device verification\u2026", "pending"); this.update();
    try { await fn(); this.feedback(success, "success"); }
    catch (e) { this.feedback("Not completed: " + (e.message || String(e)), "error"); }
    finally { this.busy = false; this.update(); }
  }
  feedback(text, state) { this.status.textContent = text; this.status.dataset.state = state; }
  call(service, data) { return this._hass.callService("eternity_eave_lights", service, data, {entity_id:this.config.entity}); }
  light(data) { return this._hass.callService("light", "turn_on", data, {entity_id:this.config.entity}); }
  render() {
    if (!this.shadowRoot) this.attachShadow({mode:"open"});
    this.root = this.shadowRoot;
    this.node("style").textContent = `
      :host{display:block;--accent:var(--primary-color,#166f80);--surface:var(--ha-card-background,var(--card-background-color,#fff));--ink:var(--primary-text-color,#172c38);--muted:var(--secondary-text-color,#52636d);--line:var(--divider-color,#dce4e7)}
      *{box-sizing:border-box}[hidden]{display:none!important}
      article{background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:20px;overflow:hidden;font:14px/1.5 var(--paper-font-body1_-_font-family,system-ui,sans-serif)}
      header{padding:24px;background:linear-gradient(125deg,color-mix(in srgb,var(--accent) 12%,var(--surface)),var(--surface));display:flex;align-items:center;gap:16px;justify-content:space-between}
      h2{font-size:24px;line-height:1.2;letter-spacing:-.5px;margin:4px 0 8px}h3{font-size:16px;margin:0 0 8px}
      .eyebrow{font-size:11px;font-weight:750;letter-spacing:1.6px;text-transform:uppercase;color:var(--muted)}
      .live{color:var(--muted);margin:0}.badge{display:inline-block;font-size:12px;font-weight:650;color:var(--accent);margin-right:8px}
      .content{padding:0 24px 24px}.group{padding:22px 0;border-bottom:1px solid var(--line)}
      p{margin:0 0 12px}.hint{font-size:13px;color:var(--muted);line-height:1.5}
      .row{display:flex;gap:10px;align-items:end;flex-wrap:wrap}.row>.field{flex:1;min-width:140px}
      button,input,select{font:inherit;color:inherit;max-width:100%}
      button{min-height:44px;border:1px solid var(--line);border-radius:10px;padding:10px 16px;background:var(--surface);font-weight:650;cursor:pointer;transition:background .15s}
      button:hover:not(:disabled){background:color-mix(in srgb,var(--accent) 10%,var(--surface))}
      button.primary,button[aria-pressed=true]{background:var(--accent);color:var(--text-primary-color,#fff);border-color:var(--accent)}
      button:disabled{opacity:.48;cursor:not-allowed}button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid var(--accent);outline-offset:3px}
      input:not([type=color]):not([type=range]),select{width:100%;min-height:44px;border:1px solid var(--line);border-radius:9px;padding:10px;background:var(--surface)}
      .field{display:flex;flex-direction:column;gap:6px;min-width:0}.field>span{font-size:13px;font-weight:600}
      .slider{flex:1;min-width:150px}input[type=range]{width:100%;min-height:44px;accent-color:var(--accent);margin:0}
      .value{font-variant-numeric:tabular-nums;color:var(--muted);font-size:13px}
      .segments{display:flex;gap:4px;padding:4px;background:color-mix(in srgb,var(--ink) 6%,var(--surface));border-radius:12px;margin-bottom:16px}
      .segments button{flex:1;border:0}.whites{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
      .white{display:flex;align-items:center;justify-content:center;gap:8px;padding:12px 4px;font-size:13px}.swatch{width:16px;height:16px;border-radius:50%;border:1px solid #0002;flex-shrink:0}
      .colours{display:flex;flex-wrap:wrap;gap:12px;margin:14px 0}.colour{display:flex;flex-direction:column;align-items:center;gap:5px;font-size:12px;color:var(--muted)}
      input[type=color]{width:48px;height:48px;border:1px solid var(--line);border-radius:10px;background:var(--surface);padding:3px;cursor:pointer}
      details{border-bottom:1px solid var(--line);padding:18px 0}summary{cursor:pointer;font-size:16px;font-weight:650;min-height:32px}details>.hint{margin-top:10px}
      details .group{border:0;padding:18px 0 0}.lamps{display:grid;grid-template-columns:repeat(auto-fit,minmax(44px,1fr));gap:6px;margin-top:16px}
      .lamps button{padding:6px;min-width:44px;font-size:13px}.status{margin-top:16px;padding:12px 14px;border-radius:10px;background:color-mix(in srgb,var(--accent) 7%,var(--surface));font-size:13px;overflow-wrap:anywhere}
      .status[data-state=error]{border-left:4px solid var(--error-color,#b3261e)}.status[data-state=success]{border-left:4px solid var(--success-color,#28824b)}
      .footer{font-size:11px;color:var(--muted);margin:12px 0 0}
      @media(max-width:400px){header{padding:20px 16px;gap:8px}h2{font-size:22px}.content{padding:0 16px 20px}.row>button{flex-grow:1}.whites{gap:6px}.white{flex-direction:column;gap:4px}}
      @media(prefers-reduced-motion:reduce){button{transition:none}}
    `;
    const article = this.node("article");
    const header = this.node("header", undefined, article), heading = this.node("div", undefined, header);
    this.node("div", "Outdoor lighting", heading, "eyebrow");
    this.node("h2", this.config.title || "Eternity lights", heading);
    this.live = this.node("p", undefined, heading, "live");
    this.power = this.command("Turn on", () => {
      const on = this._hass.states[this.config.entity]?.state === "on";
      return this._hass.callService("light", on ? "turn_off" : "turn_on", {}, {entity_id:this.config.entity});
    }, header, "Power command verified.", true);
    const content = this.node("div", undefined, article, "content");
    this.status = this.node("div", "Ready. Changes apply only when you choose an action.", content, "status");
    this.status.setAttribute("role","status"); this.status.setAttribute("aria-live","polite"); this.status.setAttribute("aria-atomic","true");
    const brightness = this.group("Brightness", "Applying brightness turns the lights on.", content);
    const br = this.node("div", undefined, brightness, "row");
    const slider = this.node("label", undefined, br, "slider");
    this.levelText = this.node("span", "100%", slider, "value");
    this.level = this.node("input", undefined, slider);
    Object.assign(this.level,{type:"range",min:0,max:100,step:1,value:100}); this.level.setAttribute("aria-label","Brightness percent");
    this.level.oninput = () => { this.levelDirty = true; this.levelText.textContent = this.level.value + "% \u00b7 not applied"; };
    this.command("Apply brightness", async () => { await this.light({brightness:Math.round(Number(this.level.value)*255/100)}); this.levelDirty=false; }, br);
    const colour = this.group("Colour", "White and colour changes keep the current effect and power state.", content);
    const tabs = this.node("div", undefined, colour, "segments");
    tabs.setAttribute("role","group"); tabs.setAttribute("aria-label","Colour editor");
    this.whiteTab = this.button("White", () => this.showColour("white"), tabs);
    this.rgbTab = this.button("Colour palette", () => this.showColour("rgb"), tabs);
    this.whitePanel = this.node("div", undefined, colour);
    const whites = this.node("div", undefined, this.whitePanel, "whites"); this.whites=[];
    for (const [kelvin,label,swatch] of [[2200,"Candle","#ffb45b"],[2700,"Warm","#ffce88"],[3000,"Soft","#ffdfaf"],[4000,"Neutral","#fff0d8"],[5000,"Daylight","#fff9ed"],[6000,"Cool","#e4f1ff"]]) {
      const b=this.command("",()=>this.call("set_white_preset",{kelvin}),whites);
      b.className="white"; const dot=this.node("span",undefined,b,"swatch"); dot.style.background=swatch; dot.setAttribute("aria-hidden","true");
      this.node("span",label+" \u00b7 "+kelvin+"K",b); b.dataset.kelvin=kelvin; this.whites.push(b);
    }
    this.note("Six captured presets. Swatches are illustrative, not calibrated output.",this.whitePanel);
    this.rgbPanel=this.node("div",undefined,colour); this.rgbPanel.hidden=true;
    this.note("Choose 1\u20136 colours in playback order. Edits stay here until applied; applying replaces white.",this.rgbPanel);
    this.count=this.field("Number of colours",this.rgbPanel); for(let i=1;i<=6;i++)this.option(this.count,String(i));
    this.count.onchange=()=>this.updatePickers();
    const colours=this.node("div",undefined,this.rgbPanel,"colours");
    this.pickers=Array.from({length:6},(_,i)=>{
      const label=this.node("label",undefined,colours,"colour");this.node("span",String(i+1),label);
      const p=this.node("input",undefined,label);Object.assign(p,{type:"color",value:["#ff0000","#00ff00","#0000ff","#ffcc00","#ff00ff","#00ffff"][i]});
      p.setAttribute("aria-label","Palette colour "+(i+1)); return p;
    });
    const paletteActions=this.node("div",undefined,this.rgbPanel,"row");
    this.button("Load current palette",()=>{
      const p=this._hass.states[this.config.entity]?.attributes.palette;
      if(!Array.isArray(p)||!p.length||p.length>6){this.feedback("No RGB palette to load. Choose colours above to replace the current white preset.","error");return;}
      this.count.value=String(p.length); p.forEach((rgb,i)=>this.pickers[i].value="#"+rgb.map(c=>c.toString(16).padStart(2,"0")).join(""));
      this.updatePickers();this.feedback("Current palette loaded into the editor. No lights changed.","info");
    },paletteActions);
    this.command("Apply palette",()=>this.call("set_palette",{colours:this.pickers.slice(0,Number(this.count.value)).map(p=>[1,3,5].map(i=>parseInt(p.value.slice(i,i+2),16)))}),paletteActions,undefined,true);
    this.showColour("white"); this.updatePickers();
    const effects=this.group("Effect & movement","Selecting an effect turns the lights on. Speed uses the controller\u2019s raw 10\u20131000 scale.",content);
    const er=this.node("div",undefined,effects,"row");
    this.effects=this.field("Effect",er);
    for(const e of ["Blocking","Chain","Chase","Collide","Drift","Fade Melt","Fade Shift","Flame","Lightning","Morph","Pulse","Shimmer","Shuffle","Solid","Stacking","Strobe","Thunderstorm","Twinkle","Wave","Wave Chase","Vibe"])this.option(this.effects,e);
    this.effects.onchange=()=>this.effectDirty=true;
    this.command("Apply effect",async()=>{await this.light({effect:this.effects.value});this.effectDirty=false;},er);
    const sr=this.node("div",undefined,effects,"row");sr.style.marginTop="14px";
    this.speed=this.field("Speed \u00b7 raw value",sr,"input");Object.assign(this.speed,{type:"number",min:10,max:1000,step:1});
    this.speed.oninput=()=>this.speedDirty=true;
    this.command("Apply speed",async()=>{if(!this.speed.value||!Number.isInteger(Number(this.speed.value))||Number(this.speed.value)<10||Number(this.speed.value)>1000)throw Error("Enter a whole speed value from 10 to 1000.");await this.call("set_speed",{value:Number(this.speed.value)});this.speedDirty=false;},sr);
    const templates=this.node("details",undefined,content);this.node("summary","Saved templates \u00b7 Home Assistant",templates);
    this.note("Saved here in Home Assistant, separate from the vendor app. Existing templates cannot be overwritten.",templates);
    const tr=this.node("div",undefined,templates,"row");this.templates=this.field("Template",tr);
    this.applyTemplate=this.command("Apply template",()=>this.call("apply_template",{name:this.templates.value}),tr);
    this.note("Full-state templates restore saved power, colour, effect, brightness and lamps. Lamp-only templates change enabled lamps only.",templates);
    const save=this.group("Save the current lights","Saves the reported device state, not unapplied editor changes.",templates);
    this.name=this.field("New template name",save,"input");this.name.maxLength=80;this.name.placeholder="e.g. Warm evenings";
    const saveRow=this.node("div",undefined,save,"row");this.kind=this.field("What to save",saveRow);
    this.option(this.kind,"full","Full lighting state");this.option(this.kind,"mask","Enabled lamps only");
    this.command("Save new template",async()=>{
      const name=this.name.value.trim();if(!name)throw Error("Enter a name for the new template.");
      if([...this.templates.options].some(o=>o.value===name))throw Error("That name already exists. Use a different name to keep the original safe.");
      await this.call("save_template",{name,kind:this.kind.value});this.name.value="";
    },saveRow,"Template saved in Home Assistant.",true);
    const lamps=this.node("details",undefined,content);this.node("summary","Individual lamps",lamps);
    this.lampSummary=this.note("",lamps);
    this.note("Tap a number to enable or disable that lamp. Highlighted means enabled. Numbers are controller indices, not a mapped roof layout.",lamps);
    this.lamps=this.node("div",undefined,lamps,"lamps");
    this.node("p","Device verification confirms reported state, not calibrated colour or animation accuracy.",content,"footer");
  }
  showColour(mode) {
    this.whitePanel.hidden=mode!=="white";this.rgbPanel.hidden=mode!=="rgb";
    this.whiteTab.setAttribute("aria-pressed",mode==="white");this.rgbTab.setAttribute("aria-pressed",mode==="rgb");
  }
  updatePickers() { this.pickers.forEach((p,i)=>p.parentElement.hidden=i>=Number(this.count.value)); }
  update() {
    if(!this._hass||!this.root)return;
    const s=this._hass.states[this.config.entity],a=s?.attributes||{},available=["on","off"].includes(s?.state);
    const summary=[s?.state==="on"?"On":s?.state==="off"?"Off":"Unavailable",a.native_effect,a.white_kelvin?a.white_kelvin+"K":a.palette?.length?a.palette.length+" colours":null].filter(Boolean).join(" \u00b7 ");
    this.live.textContent=summary;this.power.textContent=s?.state==="on"?"Turn off":"Turn on";this.power.setAttribute("aria-pressed",s?.state==="on");
    if(!this.levelDirty){this.level.value=Math.round((a.brightness??255)*100/255);this.levelText.textContent=this.level.value+"%";}
    if(!this.effectDirty&&a.native_effect)this.effects.value=a.native_effect;
    if(!this.speedDirty)this.speed.value=a.effect_speed_raw??10;
    if (!this.editorInitialized && available) {
      this.showColour(a.white_kelvin ? "white" : "rgb");
      if (Array.isArray(a.palette) && a.palette.length && a.palette.length <= 6) {
        this.count.value = String(a.palette.length);
        a.palette.forEach((rgb,i)=>this.pickers[i].value="#"+rgb.map(c=>c.toString(16).padStart(2,"0")).join(""));
        this.updatePickers();
      }
      this.editorInitialized = true;
    }
    this.shadowRoot.querySelectorAll("input,select").forEach(n=>n.disabled=!!this.busy);
    this.whites.forEach(b=>b.setAttribute("aria-pressed",Number(b.dataset.kelvin)===a.white_kelvin));
    const ts=this._hass.states[this.config.template_entity],options=(ts?.attributes.options||[]).filter(v=>v!=="unknown"&&v!=="unavailable");
    if(JSON.stringify(options)!==this.templates.dataset.options) {
      const selected=this.templates.value;this.templates.replaceChildren();
      if(!options.length)this.option(this.templates,"","No saved templates");
      options.forEach(v=>this.option(this.templates,v));
      if(options.includes(selected))this.templates.value=selected;
      else if(options.includes(ts?.state))this.templates.value=ts.state;this.templates.dataset.options=JSON.stringify(options);
    }
    const mask=a.lamp_mask||"",ids=this.config.lamp_entities||[];
    if(this.lamps.children.length!==mask.length) {
      this.lamps.replaceChildren();
      for(let i=0;i<mask.length;i++) {
        const b=this.command(String(i+1),()=>{
          const sw=this._hass.states[this.config.lamp_entities?.[i]];
          if(!sw||!["on","off"].includes(sw.state))throw Error("This lamp is unavailable.");
          return this._hass.callService("switch",sw.state==="on"?"turn_off":"turn_on",{}, {entity_id:this.config.lamp_entities[i]});
        },this.lamps);
        b.setAttribute("aria-label","Lamp "+(i+1));
      }
    }
    this.lampSummary.textContent=mask?mask.split("").filter(v=>v==="1").length+" of "+mask.length+" lamps enabled":"No lamp state reported.";
    this.shadowRoot.querySelectorAll("button[data-command]").forEach(b=>b.disabled=this.busy||!available);
    this.applyTemplate.disabled=this.busy||!available||!options.length||["unavailable","unknown"].includes(ts?.state);
    [...this.lamps.children].forEach((b,i)=>{
      b.setAttribute("aria-pressed",mask[i]==="1");
      b.disabled=this.busy||!available||!ids[i]||!["on","off"].includes(this._hass.states[ids[i]]?.state);
    });
    this.root.setAttribute?.("aria-busy",this.busy?"true":"false");
    this.status.setAttribute("aria-busy",this.busy?"true":"false");
    if(!available&&!this.busy)this.feedback("Lights unavailable. Check the controller connection; commands are disabled.","error");
    else if(available&&this.status.textContent.startsWith("Lights unavailable."))this.feedback("Connected. Ready for your next action.","info");
  }
}
customElements.define("eternity-card",EternityCard);
window.customCards=window.customCards||[];
window.customCards.push({type:"eternity-card",name:"Eternity lights",description:"White, colour palettes, effects and HA-only saved templates"});
