"""A local abdominal weight correction for the pinned MPFB pelvis derivative."""
import hashlib

import numpy as np


# The endpoint rows identify the five compressed edges in the frozen pelvis patch.
TARGET_EDGES = ((6456, 49545), (60905, 49547), (22917, 6461),
                (29386, 67442), (38436, 17164))


# The five longitudinal edges straddle the transition from the fitted pelvis
# skin to the original lumbar skin. Values transfer mass from the lower to the
# upper lumbar operators. The fitted stencil includes immediate neighbors so
# the compressed strip can open without peeling its faces away from the collar.
# Keys are representative vertex rows in the original indexed glTF primitive.
LUMBAR_TRANSFER = (
    (6454, -0.0016479881910547022), (6455, -0.0007700378234652809),
    (6458, 0.00028815031329527783), (6459, 0.005106386826793586),
    (6461, 0.0013880991658149484), (17163, -0.0007372386078182193),
    (17165, 0.00011017488888003307), (22917, 0.0067347530600188246),
    (25091, 0.002615235422847868), (29386, 0.0016509322985070827),
    (33918, -0.0007241731105118595), (38436, 0.0018851631561281246),
    (40643, -0.0008171242880125942), (40645, -0.0012570929371789922),
    (42829, -0.0007750929104047402), (45064, -0.0007563914293770153),
    (49545, 0.0021109864489888787), (49547, 0.0016639329813263404),
    (53962, 0.0027378598843388435), (60901, -0.0006861416984532644),
    (60904, -0.0007772665251939625), (60905, 0.006637561582901226),
    (67438, -0.0006577697686387755), (67441, -0.0007325529927140076),
    (67442, 0.006526358407989994),
)


def relieve_abdominal_edges(data, joints, weights):
    """Return a skin with the split copies corrected, and the fit description.

    The local fingerprint permits an independent knee edit in the same GLB.
    It also rejects application to the original pre-pelvis skin or a second
    application to these rows. No bone slots or unrelated weights change.
    """
    rest = data['attributes']['POSITION']
    _, weld = np.unique(rest, axis=0, return_inverse=True)
    transfer = np.zeros(weld.max() + 1, dtype=float)
    for vertex, amount in LUMBAR_TRANSFER:
        transfer[weld[vertex]] = amount
    rows = np.flatnonzero(transfer[weld])
    digest = hashlib.sha256()
    for values in (rows.astype('<i4'), rest[rows], joints[rows], weights[rows]):
        digest.update(values.tobytes())
    if digest.hexdigest() != 'ab47bbb2e32c8b7bc64d4567fdf8d669255c9b7e39c0830eac6ca68cf540a5a5':
        raise ValueError('Expected the original 37 abdominal rows of the pelvis derivative')

    names = np.array(data['names'])[joints[rows]]
    lower = np.isin(names, ('root', 'spine04', 'spine05'))
    upper = np.isin(names, ('spine02', 'spine03'))
    source = weights[rows]
    lower_mass = (source * lower).sum(axis=1, keepdims=True)
    upper_mass = (source * upper).sum(axis=1, keepdims=True)
    if np.any(lower_mass <= 0) or np.any(upper_mass <= 0):
        raise ValueError('Expected upper and lower lumbar influences at every fitted weld')
    # Preserve the distribution among bones within each group, including
    # existing zero slots and any incidental thigh influence.
    direction = source * (upper / upper_mass - lower / lower_mass)
    result = weights.copy()
    result[rows] = source + transfer[weld[rows], None] * direction
    fit = {
        'region': 'anterior midline abdomen adjacent to spine03',
        'target_edges': [list(edge) for edge in TARGET_EDGES],
        'input_rows_sha256': digest.hexdigest(),
        'changed_welds': len(LUMBAR_TRANSFER),
        'changed_rows': len(rows),
        'max_transfer_fraction': float(np.abs(transfer).max()),
        'method': 'Frozen four-slot lumbar weight transfer fitted against length, fold and shading constraints.',
    }
    return result, fit
