"""Render a raw held world-space reference beside its decoded joint checkpoint."""

import argparse
import json
from pathlib import Path
import sys


def workbench(archive, folder):
    # Runs in the pinned standalone Blender process. The mesh exists only in memory.
    import bpy
    from mathutils import Matrix, Vector
    import numpy as np

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = 'RGB'
    scene.display.render_aa = '16'
    shading = scene.display.shading
    shading.light = 'STUDIO'
    shading.color_type = 'OBJECT'
    shading.show_specular_highlight = False
    shading.background_type = 'WORLD'
    scene.world = bpy.data.worlds.new('Background')
    scene.world.color = (.021, .029, .041)

    def add_surface(name, points, triangles, normals, color):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points.tolist(), [], triangles.tolist(), shade_flat=False)
        mesh.update()
        if normals is not None:
            mesh.normals_split_custom_set_from_vertices(normals.tolist())
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.color = (*color, 1.)
        return obj

    camera = bpy.data.cameras.new('Matched camera')
    scene.camera = bpy.data.objects.new('Matched camera', camera)
    scene.collection.objects.link(scene.camera)
    camera.clip_start = .001
    with np.load(archive, allow_pickle=False) as data:
        equipment = data['equipment'].reshape(-1, 3)
        add_surface('Dumbbell', equipment, np.arange(len(equipment)).reshape(-1, 3),
                    None, (.22, .30, .39))
        views = json.loads(data['cameras'].item())
        for key in ('joint', 'reference'):
            obj = add_surface(key, data[key], data['tri'], data[key + '_normals'],
                              (.71, .64, .54))
            for name, view in views.items():
                eye, target, up = (Vector(view[k]) for k in ('camera', 'target', 'up'))
                back = (eye - target).normalized()
                right = up.cross(back).normalized()
                transform = Matrix((right, back.cross(right), back)).transposed().to_4x4()
                transform.translation = eye
                scene.camera.matrix_world = transform
                camera.angle = np.deg2rad(view['fov'])
                scene.render.filepath = str(folder / f'{key}-{name}.png')
                bpy.ops.render.render(write_still=True)
            bpy.data.objects.remove(obj, do_unlink=True)
    print('Rendered raw meshes with Blender', bpy.app.version_string)


def compare(candidate, out):
    import subprocess
    import tempfile

    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

    from hand_capabilities import ROOT, digest, output_path, unit
    from hand_contact_alignment import case_data
    from hand_reusable import smooth_normals
    from head_support_validate import equipment_triangles

    source = output_path('elbow-full-surface')
    baseline = source / 'joint.glb'
    row = json.loads((source / 'joint-measurement.json').read_bytes())
    sha = digest(baseline)
    if sha != row['glb_sha256'] or sha != '10635f98a96f8ed0c3106006a0f3206ab0efc0d4739a8993b1343a027b582c92':
        raise ValueError('Expected the measured joint checkpoint')
    case = case_data(baseline)
    joint = case['posed']
    tri = case['data']['tri']
    reference = np.load(candidate, allow_pickle=False)
    if reference.shape != joint.shape or not np.isfinite(reference).all():
        raise ValueError(f'Expected {joint.shape} finite world-space body coordinates')
    _, weld = np.unique(np.round(case['data']['attributes']['POSITION'], 7), axis=0, return_inverse=True)
    equipment = equipment_triangles(case['g'], case['b'])
    transform = case['world'][case['clip'].by_name['Dumbbell']]
    equipment = equipment @ transform[:3, :3].T + transform[:3, 3]

    captures = json.loads((source / 'capture/arm-views.json').read_bytes())
    if captures['manifest_sha256'] != digest(source / 'manifest.json'):
        raise ValueError('Unbound archived camera configuration')
    cameras = {shot['view']: {k: shot['state'][k] for k in ('camera', 'target', 'up', 'fov')}
               for shot in captures['screenshots'] if shot['id'] == 'joint' and shot['pixels'] == 960}
    faces = np.unique(row['expanded']['raw'])
    crease = joint[np.unique(tri[faces])].mean(axis=0)
    direction = unit(np.array(cameras['three']['camera']) - cameras['three']['target'])
    views = dict(crease={**cameras['three'], 'target': crease.tolist(),
                         'camera': (crease + .225 * direction).tolist()},
                 side=cameras['side'], context=cameras['context'])
    labels = dict(crease='Inner crease', side='Elbow profile', context='Shoulder to hand')
    sizes = (960, 320)
    paths = {(view, size): out / f'compare-{view}-{size}.png' for view in views for size in sizes}
    if any(path.exists() for path in paths.values()):
        raise FileExistsError('Choose a fresh comparison output directory')
    out.mkdir(exist_ok=True, parents=True)
    blender = ROOT / 'work/toolchain/blender-4.5.11-windows-x64/blender.exe'
    source_info = dict(checkpoint_sha256=sha, raw_positions_sha256=digest(candidate),
                       render='Blender 4.5.11 Workbench, welded area-weighted normals on both raw surfaces')
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        archive = folder / 'raw.npz'
        np.savez(archive, tri=tri, joint=joint, reference=reference, equipment=equipment,
                 joint_normals=smooth_normals(joint, tri, weld),
                 reference_normals=smooth_normals(reference, tri, weld), cameras=json.dumps(views))
        subprocess.run([str(blender), '--background', '--factory-startup', '-t', '2',
                        '--python-exit-code', '1', '--python', str(Path(__file__).resolve()),
                        '--', str(archive), str(folder)], check=True)
        for view in views:
            for size in sizes:
                result = Image.new('RGB', (size * 2, size))
                draw = ImageDraw.Draw(result)
                font = ImageFont.load_default(size=max(12, size // 40))
                for i, (key, title) in enumerate((('joint', 'Joint checkpoint'), ('reference', 'Raw candidate'))):
                    with Image.open(folder / f'{key}-{view}.png') as image:
                        result.paste(image.resize((size, size), Image.Resampling.LANCZOS), (size * i, 0))
                    x, y = size * i + size // 40, size // 40
                    label = f'{title}  /  {labels[view]}'
                    box = draw.textbbox((x, y), label, font=font)
                    draw.rectangle((box[0] - 4, box[1] - 3, box[2] + 4, box[3] + 3), fill='#141c26')
                    draw.text((x, y), label, font=font, fill='#f3f0e9')
                metadata = PngImagePlugin.PngInfo()
                metadata.add_text('Evidence', json.dumps({**source_info, 'camera': views[view],
                                                          'pixels_per_panel': size}))
                with paths[view, size].open('xb') as handle:
                    result.save(handle, format='PNG', pnginfo=metadata)
                print(paths[view, size], digest(paths[view, size]))


if __name__ == '__main__':
    if '--' in sys.argv and '--background' in sys.argv:
        source, folder = sys.argv[sys.argv.index('--') + 1:]
        workbench(Path(source), Path(folder))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('candidate', type=Path, help='World-space posed body positions in joint.glb vertex order (.npy)')
        parser.add_argument('--output', type=Path,
                            default=Path('outputs/hand-capabilities/elbow-held-reference'))
        arguments = parser.parse_args()
        compare(arguments.candidate, arguments.output)
