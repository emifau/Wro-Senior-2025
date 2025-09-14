/* global Blockly */
(function(){
  // Restructure DOM to add a draggable divider and code-pane actions
  const wsDiv = document.getElementById('workspace');
  const toolbox = document.getElementById('toolbox');
  const codeEl = document.getElementById('code');
  const hint = document.querySelector('header .hint');
  if (hint) hint.innerHTML = 'Tip: ejecuta <code>python blocks_app/server.py</code> para guardar directo en main.py';
  const mainEl = document.querySelector('main');
  if (mainEl && !document.getElementById('editor-container')) {
    const container = document.createElement('div');
    container.id = 'editor-container';
    const divider = document.createElement('div');
    divider.id = 'divider';
    const codePane = document.getElementById('code-pane');
    // Move existing nodes into the new container
    mainEl.appendChild(container);
    container.appendChild(wsDiv);
    container.appendChild(divider);
    container.appendChild(codePane);
    // Build code-pane header with actions if missing
    if (!codePane.querySelector('.code-pane-header')) {
      const header = document.createElement('div');
      header.className = 'code-pane-header';
      const h3 = codePane.querySelector('h3') || Object.assign(document.createElement('h3'), {textContent: 'Código Python (Pybricks)'});
      const actions = document.createElement('div');
      actions.className = 'code-actions';
      actions.innerHTML = '<button id="btn-save-project" title="Reemplazar main.py (requiere servidor)">Guardar en proyecto</button>' +
                          '<button id="btn-save-as" title="Elegir archivo y guardar">Guardar como main.py</button>';
      header.appendChild(h3);
      header.appendChild(actions);
      codePane.insertBefore(header, codeEl);
    }
  }

  const workspace = Blockly.inject(wsDiv, {
    toolbox,
    trashcan: true,
    grid: {
      spacing: 20,
      length: 3,
      colour: '#ccc',
      snap: true
    },
    zoom: {
      controls: true,
      wheel: true,
      startScale: 1.0,
      maxScale: 2.0,
      minScale: 0.5
    },
    renderer: 'zelos',
    move: {
      scrollbars: true,
      drag: true,
      wheel: true
    }
  });

  function header(){
    // Shebang + import to keep EV3 execution happy
    return "#!/usr/bin/env pybricks-micropython\n\nfrom robot_functions import *\n";
  }

  function generate(){
    try {
      if (!Blockly || !Blockly.Python) {
        throw new Error('No se cargó el generador Python de Blockly. Revisa tu conexión.');
      }
      const codeBody = Blockly.Python.workspaceToCode(workspace);
      const code = header() + codeBody;
      codeEl.textContent = code || '# (Vacío) agrega bloques para generar código.';
      return code;
    } catch (e) {
      const msg = (e && e.message) ? e.message : String(e);
      codeEl.textContent = `# Error al generar código:\n# ${msg}`;
      console.error(e);
      return '';
    }
  }

  // Buttons
  document.getElementById('btn-generate').addEventListener('click', generate);
  document.getElementById('btn-copy').addEventListener('click', async () => {
    const code = generate();
    try {
      await navigator.clipboard.writeText(code);
      alert('Código copiado al portapapeles');
    } catch (e) {
      // Fallback
      const ta = document.createElement('textarea');
      ta.value = code; document.body.appendChild(ta); ta.select();
      document.execCommand('copy'); document.body.removeChild(ta);
      alert('Código copiado (fallback)');
    }
  });
  document.getElementById('btn-download').addEventListener('click', () => {
    const code = generate();
    const blob = new Blob([code], {type: 'text/x-python'});
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'generated_main.py';
    a.click();
    URL.revokeObjectURL(a.href);
  });

  // Save as (File System Access API)
  let lastHandle = null;
  async function saveAsPicker(){
    const code = generate();
    if (!window.showSaveFilePicker) {
      alert('Tu navegador no soporta File System Access API. Usa el botón "Guardar en proyecto" con el servidor o "Descargar".');
      return;
    }
    try {
      const handle = await window.showSaveFilePicker({
        suggestedName: 'main.py',
        types: [{ description: 'Python', accept: {'text/x-python': ['.py']} }]
      });
      const writable = await handle.createWritable();
      await writable.write(code);
      await writable.close();
      lastHandle = handle;
      alert('Guardado como ' + handle.name);
    } catch (e) {
      if (e && e.name === 'AbortError') return;
      alert('No se pudo guardar: ' + (e.message || e));
    }
  }
  document.getElementById('btn-save-as')?.addEventListener('click', saveAsPicker);

  // Save to project using local server API
  async function saveToProject(){
    const code = generate();
    try {
      const res = await fetch('/api/save-main', {
        method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({code})
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json().catch(()=>({ok:true}));
      alert(data?.message || 'main.py guardado en el proyecto');
    } catch (e) {
      alert('No se pudo guardar en el proyecto. Asegúrate de ejecutar:\npython blocks_app/server.py\n\nDetalle: ' + (e.message || e));
    }
  }
  document.getElementById('btn-save-project')?.addEventListener('click', saveToProject);

  // Resizer logic
  (function enableResizer(){
    const divider = document.getElementById('divider');
    const container = document.getElementById('editor-container');
    const codePane = document.getElementById('code-pane');
    if (!divider || !container || !codePane) return;
    let dragging = false;
    function onMove(ev){
      if (!dragging) return;
      const rect = container.getBoundingClientRect();
      const x = ev.clientX - rect.left; // position within container
      const minCode = 260; // px
      const maxCode = rect.width * 0.7; // px
      let codeW = rect.width - x - divider.offsetWidth/2; // desired code width
      if (codeW < minCode) codeW = minCode;
      if (codeW > maxCode) codeW = maxCode;
      codePane.style.width = codeW + 'px';
      if (window.Blockly) Blockly.svgResize(workspace);
    }
    function onUp(){ dragging = false; document.body.classList.remove('dragging'); window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseup', onUp); }
    divider.addEventListener('mousedown', (ev)=>{ dragging = true; document.body.classList.add('dragging'); window.addEventListener('mousemove', onMove); window.addEventListener('mouseup', onUp); ev.preventDefault(); });
    window.addEventListener('resize', ()=>{ if (window.Blockly) Blockly.svgResize(workspace); });
  })();

  // Generate initially (ignora errores si no hay internet)
  try { generate(); } catch (_) {}
})();
