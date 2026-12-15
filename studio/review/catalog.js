// Only authored fixtures belong here. Reference-library IDs describe research separately.
const library = 'outputs/equipment-library/';
const body = 'outputs/bodyweight/';
const motion = 'motions/synthetic/squat.json';
const equipmentNotes = 'docs/EQUIPMENT_LIBRARY_REVIEW.md';
const galleryFiles = [library + 'catalog.json', library + 'variation.json'];
const modules = ['node_modules/three/build/three.module.js',
  'node_modules/three/examples/jsm/controls/OrbitControls.js',
  'node_modules/three/examples/jsm/loaders/GLTFLoader.js',
  'node_modules/three/examples/jsm/utils/BufferGeometryUtils.js'];

export const examples = [
  {
    id: 'goblet-squat-experimental', name: 'Dumbbell goblet squat', kind: 'Exercise',
    equipment: 'dumbbell', grip: 'vertical-dumbbell-shaft', subtitle: 'MPFB character · Vertical shaft hold',
    source: motion, model: library + 'goblet.glb', report: library + 'milestone.json',
    notes: equipmentNotes, reference: 'reference-library/grips/vertical-dumbbell-shaft.md',
    technicalSummary: 'The exported hands and dumbbell travelled together over the three-second synthetic loop. The contact check sampled 181 poses.',
    referenceSummary: 'The library has a grip research record for this shaft hold. It contains a staff anecdote and lacks matched photographs. Upper-head support is a different grip.',
    gap: 'The skin pinches between the thumb and palm. Matched close-ups of this two-hand shaft grip are missing.',
    visual: 'Partial', movement: 'Unapproved',
    frames: ['front', 'side'].map(view => [view, library + view + '-bottom.png']),
    preview: 'studio/equipment/preview.html', previewFiles: ['quick-front.mp4', 'quick-side.mp4'].map(f => library + f),
    detail: 'studio/equipment/?demo', detailFiles: galleryFiles, records: [library + 'variation.json'],
  },
  {
    id: 'squat-technical', name: 'Bodyweight squat', kind: 'Exercise',
    equipment: null, subtitle: 'MPFB character · Unloaded synthetic motion',
    source: motion, model: body + 'squat-technical.glb', report: body + 'validation.json',
    notes: 'docs/MILESTONE_REVIEW.md', reference: 'reference-library/exercises/squat/air-squat.md',
    technicalSummary: 'The exported model and its video completed the same loop. The measured foot-joint drift was about 11 mm per foot.',
    referenceSummary: 'The air-squat research page documents different arm positions across its sources. Continuous return-phase playback and an exact frontal alignment view are still missing.',
    gap: 'The soles lift slightly near the bottom and the arms stay rigid. A rights-cleared movement capture and human review are still needed.',
    visual: 'Unapproved', movement: 'Unapproved',
    frames: ['front', 'side'].map(view => [view, body + view + '-bottom.png']),
    previewFiles: [body + 'squat-technical.mp4'], detail: 'studio/',
    detailFiles: [],
    records: [body + 'squat-technical.png'],
  },
  ...['dumbbell', 'kettlebell', 'barbell'].map(id => ({
    id, name: id[0].toUpperCase() + id.slice(1), kind: 'Equipment', equipment: id,
    subtitle: 'Standalone equipment · Procedural model', source: 'pipeline/build_exercise.py',
    model: library + id + '.glb', report: library + 'catalog-validation.json',
    notes: equipmentNotes, reference: 'reference-library/equipment/' + id + '.md',
    technicalSummary: 'The equipment check measured the exported model dimensions, checked its nominal contact points and matched the file to its generator record.',
    referenceSummary: 'The equipment notes identify possible parts and contact surfaces. Measurements of a real implement are still needed.',
    gap: id === 'dumbbell' ? 'The model has nominal contact points. Hand placement is reviewed separately in the goblet squat example.'
      : 'Only the standalone model has been checked. A movement demonstration and load rating are unavailable.',
    visual: 'Unreviewed', movement: 'No movement', frames: [['Inspection', library + id + '.webp']],
    previewFiles: [library + id + '.webp'], detail: 'studio/equipment/#' + id, detailFiles: galleryFiles,
    records: [library + 'catalog.json'],
  })),
];

export function outputPaths(item) {
  return [...new Set([item.model, item.report, ...item.frames.map(([, path]) => path),
    ...item.previewFiles, ...item.records, ...item.detailFiles])];
}

export function viewerDependencies(item) {
  return [item.model, ...item.detailFiles, ...modules];
}
