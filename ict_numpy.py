"""Pure-numpy ICT FaceKit forward pass. No Blender or PyTorch dependencies.

The ICT model is linear in identity + expression coefficients (no joints,
no LBS, no posedirs — unlike FLAME):

    v = template + sum_k(id[k] * shapedirs[k]) + sum_k(ex[k] * expressiondirs[k])

Coefficients live in z-score units (shapedirs are L2-normalized at cache-
build time), so identity β=1 corresponds to one "standard mode" of variation
and expressions ex=1 corresponds to roughly "fully expressed".
"""

import numpy as np


def ict_forward(identity_params, expression_params, model):
    """Reconstruct ICT vertices from identity + expression coefficients.

    Parameters
    ----------
    identity_params   : (100,) or shorter — identity shape coefficients
    expression_params : (53,) or shorter — ARKit blendshape coefficients
    model             : dict with keys ``template``, ``shapedirs``,
                        ``expressiondirs``

    Returns
    -------
    verts : (V, 3) float64
    """
    template = model["template"]
    shapedirs = model["shapedirs"]            # (K_id, V, 3) or (V, 3, K_id)
    expressiondirs = model["expressiondirs"]  # same shape orientation

    # Pad to full coefficient length
    id_full = np.zeros(shapedirs.shape[0], dtype=np.float64)
    id_full[: len(identity_params)] = identity_params
    ex_full = np.zeros(expressiondirs.shape[0], dtype=np.float64)
    ex_full[: len(expression_params)] = expression_params

    # shapedirs shape is (K, V, 3) as saved by build_ict_model.py
    # Einsum: k * (k, v, c) -> (v, c)
    v = template.astype(np.float64)
    v = v + np.einsum("k,kvc->vc", id_full, shapedirs)
    v = v + np.einsum("k,kvc->vc", ex_full, expressiondirs)
    return v


def load_ict_model(npz_path):
    """Load the ICT FaceKit npz built by build_ict_model.py.

    Returns a dict with keys ``template``, ``shapedirs``, ``expressiondirs``,
    ``expression_names``, ``faces``, ``face_region``, ``skin_region``.
    """
    data = np.load(npz_path, allow_pickle=True)
    return {
        "template": np.asarray(data["template"], dtype=np.float64),
        "shapedirs": np.asarray(data["shapedirs"], dtype=np.float64),
        "expressiondirs": np.asarray(data["expressiondirs"], dtype=np.float64),
        "expression_names": [str(s) for s in data["expression_names"]],
        "faces": np.asarray(data["faces"], dtype=np.int32),
        "face_region": np.asarray(data["face_region"], dtype=np.int32),
        "skin_region": np.asarray(data["skin_region"], dtype=np.int32),
    }
