// AgentX preview markers: driven by reported saved edits.
if (window.parent !== window && !window.__agentxLivePointerV3) {
  window.__agentxLivePointerV3 = true;
  const markers = new Map();
  const host = document.createElement('div');
  host.setAttribute('aria-hidden', 'true');
  Object.assign(host.style, {
    position: 'fixed', inset: '0', zIndex: '2147483647', pointerEvents: 'none'
  });
  const shadow = host.attachShadow({mode: 'open'});
  document.documentElement.append(host);
  const style = document.createElement('style');
  style.textContent = `
    .marker { position:absolute; font: 600 12px/1.4 system-ui,sans-serif;
      transition: transform 150ms ease; filter:drop-shadow(0 2px 4px #0009); }
    .cursor { display:block; width:27px; height:32px; overflow:visible; }
    .label { position:absolute; left:19px; top:22px; padding:5px 10px;
      border-radius:5px; color:#111827; background:var(--agent-color);
      white-space:nowrap; max-width:220px; overflow:hidden; text-overflow:ellipsis; }
    .outline { position:absolute; border:2px solid var(--agent-color);
      border-radius:8px; opacity:.75; box-sizing:border-box; }
    .notice { position:absolute; right:12px; padding:7px 10px;
      background:#17212c; color:white; border-left:3px solid var(--agent-color);
      font:600 12px/1.4 system-ui,sans-serif; border-radius:5px; }
    [hidden] { display:none!important; }
    @media(prefers-reduced-motion:reduce){.marker{transition:none}}
  `;
  shadow.append(style);
  function clear(name) {
    const old = markers.get(name);
    if (!old) return;
    old.marker.remove(); old.outline.remove(); old.notice.remove();
    markers.delete(name);
  }
  function create(name, target, color, until) {
    clear(name);
    const marker = document.createElement('div');
    marker.className = 'marker';
    const outline = document.createElement('div');
    outline.className = 'outline';
    const notice = document.createElement('div');
    notice.className = 'notice';
    for(const part of [marker, outline, notice]) {
      part.style.setProperty('--agent-color', color);
      shadow.append(part);
    }
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox','0 0 26 32');
    svg.setAttribute('class','cursor');
    const arrow = document.createElementNS('http://www.w3.org/2000/svg','path');
    arrow.setAttribute('d','M2 2 L24 18 L14 19 L20 29 L15 31 L9 21 L3 27 Z');
    arrow.setAttribute('fill',color);
    arrow.setAttribute('stroke','#101820');
    arrow.setAttribute('stroke-width','1.5');
    arrow.setAttribute('stroke-linejoin','round');
    svg.append(arrow);
    const label = document.createElement('span');
    label.className = 'label'; label.textContent = name + ' · edited';
    marker.append(svg,label);
    notice.textContent = name + ' · ' + target + ' (off screen)';
    markers.set(name,{marker,outline,notice,target,until});
    update();
  }
  function update() {
    let offset = 12;
    for (const [name,m] of markers) {
      if (Date.now() > m.until) { clear(name); continue; }
      const el = document.getElementById(m.target) ||
        document.querySelector('[data-agentx="' + CSS.escape(m.target) + '"]');
      const r = el?.getBoundingClientRect();
      const visible = !!(el && r && r.width>0 && r.height>0 &&
        r.right>0 && r.bottom>0 && r.left<innerWidth && r.top<innerHeight &&
        getComputedStyle(el).visibility !== 'hidden');
      m.marker.hidden = !visible;
      m.outline.hidden = !visible;
      m.notice.hidden = visible;
      if (!visible) { m.notice.style.top=offset+'px'; offset+=35; continue; }
      const x=Math.max(0,r.left), y=Math.max(0,r.top);
      const w=Math.min(innerWidth,r.right)-x, h=Math.min(innerHeight,r.bottom)-y;
      m.marker.style.transform='translate('+x+'px,'+y+'px)';
      Object.assign(m.outline.style,{left:x+'px',top:y+'px',width:w+'px',height:h+'px'});
    }
  }
  window.addEventListener('message', e => {
    if (e.source !== window.parent) return;
    const m=e.data;
    if(m && m.agentx==='ping') {
      announce(); return;
    }
    if(!m || m.agentx!==true || typeof m.name!=='string' ||
       typeof m.target!=='string' || !/^[A-Za-z0-9_-]{1,80}$/.test(m.target)) return;
    const color=typeof m.color==='string' && CSS.supports('color',m.color)
      ? m.color : '#79eac0';
    const until=Number.isFinite(m.at)?Math.min(m.at+20000,Date.now()+20000):Date.now()+12000;
    if(until>Date.now()) create(m.name.slice(0,80),m.target,color,until);
  });
  function announce(){window.parent.postMessage({agentx:'ready'},'*');}
  announce();
  setInterval(update,150);
  addEventListener('scroll',update,true);
  addEventListener('resize',update);
}
