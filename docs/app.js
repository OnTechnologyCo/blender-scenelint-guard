// DOM-safe client-side 3D Scene Preflight Playground for SceneLint & GameExport Guard

const PROFILES = {
  UE5: { label: 'Unreal Engine 5', maxTris: 100000, prefix: 'SM_' },
  UNITY: { label: 'Unity 6 / URP', maxTris: 65535, prefix: '' },
  GODOT: { label: 'Godot 4 (glTF 2.0)', maxTris: 65535, prefix: '' },
  WEBGL: { label: 'WebGL / Mobile glTF', maxTris: 25000, prefix: '' }
};

const DEFAULT_NAME_RE = /^(?:Cube|Sphere|Plane|Cylinder|Cone|Torus|Icosphere|Circle|Grid|Monkey|Suzanne|Mesh|Object)(?:\.\d{3})?$/i;
const SAFE_NAME_RE = /^[A-Za-z0-9_]+$/;

const RISKY_SAMPLE = {
  objects: [
    { name: 'Cube.001', type: 'MESH', scale: [-1.0, 1.0, 1.0], ngon_count: 4, triangle_count: 112000, uv_layers: 0, empty_material_slots: 2 },
    { name: 'Hero Prop!', type: 'MESH', scale: [1.0, 2.5, 1.0], ngon_count: 0, triangle_count: 4200, uv_layers: 1, empty_material_slots: 0 }
  ],
  textures: [
    { name: 'albedo_nonpot.png', width: 1500, height: 1024 },
    { name: 'normal_2k.png', width: 2048, height: 2048 }
  ]
};

const CLEAN_SAMPLE = {
  objects: [
    { name: 'SM_IndustrialCrate_01', type: 'MESH', scale: [1.0, 1.0, 1.0], ngon_count: 0, triangle_count: 2480, uv_layers: 2, empty_material_slots: 0 }
  ],
  textures: [
    { name: 'T_IndustrialCrate_D.png', width: 2048, height: 2048 }
  ]
};

const targetSelect = document.getElementById('targetSelect');
const sceneInput = document.getElementById('sceneInput');
const scoreBanner = document.getElementById('scoreBanner');
const findingsList = document.getElementById('findingsList');
const reportBox = document.getElementById('reportBox');

function isPot(n) {
  return Number.isInteger(n) && n > 0 && (n & (n - 1)) === 0;
}

function suggestName(raw, prefix) {
  const cleaned = String(raw || 'Asset').trim().replace(/[^A-Za-z0-9_]+/g, '_').replace(/^_+|_+$/g, '').replace(/_+/g, '_') || 'Asset';
  return prefix && !cleaned.startsWith(prefix) ? prefix + cleaned : cleaned;
}

function lintScene(snapshot, targetKey) {
  const profile = PROFILES[targetKey] || PROFILES.UE5;
  const objects = Array.isArray(snapshot.objects) ? snapshot.objects : [];
  const textures = Array.isArray(snapshot.textures) ? snapshot.textures : [];
  const findings = [];
  let penalty = 0;

  const push = (rule, severity, item, msg, fix, w) => {
    penalty += w;
    findings.push({ rule, severity, item, msg, fix });
  };

  for (const obj of objects) {
    const name = String(obj.name || 'Unnamed');
    const type = String(obj.type || 'MESH').toUpperCase();
    const scale = Array.isArray(obj.scale) ? obj.scale.map(Number) : [1, 1, 1];

    if (scale.some((s) => s < 0)) {
      push('NEGATIVE_SCALE', 'CRITICAL', name, `Negative scale (${scale.join(', ')}) flips normals.`, 'Apply Scale & Recalculate Normals.', 20);
    } else if (scale.some((s) => Math.abs(s - 1) > 0.001)) {
      push('UNAPPLIED_SCALE', 'HIGH', name, `Unapplied scale (${scale.join(', ')}).`, 'Apply Scale to (1, 1, 1).', 12);
    }

    if (DEFAULT_NAME_RE.test(name) || !SAFE_NAME_RE.test(name)) {
      push('NAMING_HYGIENE', 'MEDIUM', name, `Default or unsafe object name.`, `Rename to "${suggestName(name, profile.prefix)}".`, 8);
    } else if (profile.prefix && type === 'MESH' && !name.startsWith(profile.prefix)) {
      push('MISSING_ENGINE_PREFIX', 'LOW', name, `Missing ${profile.label} prefix "${profile.prefix}".`, `Rename to "${suggestName(name, profile.prefix)}".`, 4);
    }

    if (type !== 'MESH') continue;
    if (Number(obj.ngon_count || 0) > 0) {
      push('NGON_FACES', 'HIGH', name, `${obj.ngon_count} N-gon face(s) detected.`, 'Triangulate or convert N-gons to quads.', 14);
    }
    if (Number(obj.uv_layers || 0) <= 0) {
      push('MISSING_UV_MAP', 'CRITICAL', name, '0 UV layers found.', 'Unwrap mesh before export.', 18);
    }
    if (Number(obj.triangle_count || 0) > profile.maxTris) {
      push('POLYCOUNT_BUDGET', 'HIGH', name, `${Number(obj.triangle_count).toLocaleString()} tris exceeds ${profile.maxTris.toLocaleString()} limit.`, 'Add Decimate modifier or LODs.', 15);
    }
    if (Number(obj.empty_material_slots || 0) > 0) {
      push('EMPTY_MATERIAL_SLOT', 'MEDIUM', name, `${obj.empty_material_slots} empty material slot(s).`, 'Remove unused slots.', 6);
    }
  }

  for (const tex of textures) {
    const w = Number(tex.width || 0);
    const h = Number(tex.height || 0);
    if (w > 0 && h > 0 && (!isPot(w) || !isPot(h))) {
      push('NON_POT_TEXTURE', 'HIGH', String(tex.name || 'Texture'), `${w}x${h} is not power-of-two.`, 'Resize to 1024x1024 or 2048x2048.', 12);
    }
  }

  const score = Math.max(0, 100 - Math.min(100, penalty));
  const grade = score >= 85 ? 'READY' : score >= 55 ? 'NEEDS_FIX' : 'BLOCKED';
  return { target: targetKey, label: profile.label, score, grade, findings };
}

function run() {
  let snap;
  try {
    snap = JSON.parse(sceneInput.value);
  } catch (err) {
    scoreBanner.textContent = 'Invalid JSON';
    scoreBanner.className = 'score-banner score-block';
    const li = document.createElement('li');
    li.className = 'sev-CRITICAL';
    li.textContent = `[CRITICAL] INVALID_JSON: ${err.message}`;
    findingsList.replaceChildren(li);
    reportBox.textContent = '';
    return;
  }

  const res = lintScene(snap, targetSelect.value);
  scoreBanner.textContent = `${res.label}: ${res.score}/100 (${res.grade}) · ${res.findings.length} finding(s)`;
  scoreBanner.className = 'score-banner ' + (res.grade === 'READY' ? 'score-ready' : res.grade === 'NEEDS_FIX' ? 'score-warn' : 'score-block');

  const nodes = (res.findings.length ? res.findings : [{ severity: 'LOW', rule: 'ALL_PASS', item: 'Scene', msg: 'All 8 preflight checks passed!', fix: 'Ready to export.' }]).map((f) => {
    const li = document.createElement('li');
    li.className = 'sev-' + f.severity;
    li.textContent = `[${f.severity}] ${f.rule} (${f.item}): ${f.msg} Fix: ${f.fix}`;
    return li;
  });
  findingsList.replaceChildren(...nodes);
  reportBox.textContent = JSON.stringify(res, null, 2);
}

document.getElementById('runBtn').addEventListener('click', run);
targetSelect.addEventListener('change', run);
document.getElementById('riskyBtn').addEventListener('click', () => {
  sceneInput.value = JSON.stringify(RISKY_SAMPLE, null, 2);
  run();
});
document.getElementById('cleanBtn').addEventListener('click', () => {
  sceneInput.value = JSON.stringify(CLEAN_SAMPLE, null, 2);
  run();
});

sceneInput.value = JSON.stringify(RISKY_SAMPLE, null, 2);
run();
