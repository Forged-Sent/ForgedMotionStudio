"""Manual replay of a Studio model download against a matching local capture directory."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'studio'))
from consumer_bundle import MAX_DOWNLOAD, destination, read_limited, read_members, receive_download
from consumer_source import MAX_POSTER, capture_sequence
from fns_crosswalk import BODYWEIGHT
from hand_capabilities_validate import Clip, body, load, posed_vertices
from squat_encoded_captures import replay_encode
from squat_portable import check_local_motion, digest, encoded, fields, json_record, require
from squat_recorded_body import (FPS, SEGMENTS, check_camera, image_coordinates, projected,
                                 segment_midpoints, silhouette)


def compare(model, video, view):
    """Use the registered camera and the actual delivered triangle skin on the film clock."""
    gltf, blob = load(model)
    clip, skin = Clip(gltf, blob), body(gltf, blob)
    fields(view, fps=FPS, width=512, height=512)
    require(clip.duration == view['duration_s'] and len(skin['joints']) == 163, 'Wrong timed MPFB model')
    segments = [(clip.by_name[a], clip.by_name[b]) for a, b in SEGMENTS.values()]
    points, masks = [], []
    for i in range(view['frames']):
        world = clip.world(i / FPS)
        points.append(segment_midpoints(world, segments))
        pixels = image_coordinates(posed_vertices(skin, world), view['camera'])
        masks.append(np.packbits(silhouette(pixels, skin['tri'])))
    proof = check_camera(video, projected(np.asarray(points), view['camera']), masks)
    fields(proof, frames=view['frames'], failed_frames=[])
    fields(proof['phase_alignment'], status='PASS')
    check_local_motion(proof['local_motion'], view['frames'])
    return proof


def replay(download, pin, captures, output):
    out = destination(output)
    require(out.suffix == '.json' and not out.exists(), 'Choose a new JSON report')
    files, receipt = receive_download(read_limited(download, MAX_DOWNLOAD), pin, 'Goblet Squat', BODYWEIGHT)
    film = receipt['film']
    members, _ = read_members(files[film['bundle']['path']])
    require('model.glb' in members, 'Use a download with a model')
    source = json_record(members['manifest.json'])['source']
    view = film['presentation']
    camera, count = view['camera'], view['frames']
    require(camera in ('front', 'side') and captures.name == 'frames-' + camera, 'Wrong camera directory')
    media_sha = source['evidence']['sha256']['media.json']
    media = read_limited(captures.parent / source['build_id'] / 'media.json', 1024 * 1024)
    require(digest(media) == media_sha, 'Capture report differs from the registered review')
    reference = json_record(media)['recorded_body']['cameras'][camera]
    expected = reference['encode_replay']
    with TemporaryDirectory(dir=out.parent) as tmp:
        # Decode only the exact sequence checked in this private snapshot.
        frames = Path(tmp) / 'frames'
        frames.mkdir()
        for i in range(count):
            name = f'{i:04d}.png'
            (frames / name).write_bytes(read_limited(captures / name, MAX_POSTER))
        capture_sequence(frames, view, members['poster.png'], expected['png_sequence_sha256'])
        actual = replay_encode(frames, view['fps'], count)
        require(actual == expected and actual['mp4_sha256'] == digest(members['preview.mp4']),
                'Re-encoded captures differ from the delivered movie')
        model, video = Path(tmp) / 'model.glb', Path(tmp) / 'preview.mp4'
        model.write_bytes(members['model.glb'])
        video.write_bytes(members['preview.mp4'])
        require(digest(model.read_bytes()) == source['files_sha256']['model.glb']
                and digest(video.read_bytes()) == actual['mp4_sha256'], 'Scratch media changed')
        proof = compare(model, video, view)
        fields(reference, **proof)
    report = dict(download_sha256=pin, film_id=film['film_id'], glb_sha256=source['files_sha256']['model.glb'],
                  media_sha256=media_sha, camera=camera, poster_frame=view['poster_frame'],
                  poster_sha256=digest(members['poster.png']), encode_replay=actual,
                  projection=proof, status='PASS', public_ready=False)
    with out.open('xb') as stream:
        stream.write(encoded(report))
    print(f'PASS {count} frames, {camera}, poster {view["poster_frame"]}, private technical check only')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('download', type=Path)
    parser.add_argument('download_sha256')
    parser.add_argument('captures', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    replay(args.download, args.download_sha256, args.captures, args.output)
