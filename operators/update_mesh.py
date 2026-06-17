"""Update ICT mesh vertices from current slider values."""

import numpy as np
import bpy

from .. import ict_numpy
from .load_model import ensure_cache, _ict_to_blender_axes

MESH_NAME = "ICT_Viewer"

# Overflow storage for the indices the visible 10-slider UI doesn't cover.
# Lives as IDProperty arrays on the scene so it persists across save/reload.
ID_OVERFLOW_KEY = "ict_viewer_id_overflow"
EX_OVERFLOW_KEY = "ict_viewer_ex_overflow"
N_VISIBLE = 10  # how many sliders are exposed in the UI


def _read_overflow(scene, key, length):
    raw = scene.get(key)
    out = np.zeros(length, dtype=np.float64)
    if raw is None:
        return out
    arr = np.asarray(list(raw), dtype=np.float64)
    n = min(arr.size, length)
    out[:n] = arr[:n]
    return out


def update_mesh(context):
    """Re-evaluate ICT model and push vertices to the mesh object."""
    model, _ = ensure_cache(context)
    if model is None:
        return

    obj = bpy.data.objects.get(MESH_NAME)
    if obj is None:
        return

    scene = context.scene
    n_id = model["shapedirs"].shape[0]
    n_ex = model["expressiondirs"].shape[0]

    id_full = np.zeros(n_id, dtype=np.float64)
    ex_full = np.zeros(n_ex, dtype=np.float64)

    sp = scene.ict_viewer_id_params
    for i in range(min(N_VISIBLE, n_id, len(sp))):
        id_full[i] = sp[i]
    if n_id > N_VISIBLE:
        id_full[N_VISIBLE:] = _read_overflow(
            scene, ID_OVERFLOW_KEY, n_id - N_VISIBLE)

    ep = scene.ict_viewer_ex_params
    for i in range(min(N_VISIBLE, n_ex, len(ep))):
        ex_full[i] = ep[i]
    if n_ex > N_VISIBLE:
        ex_full[N_VISIBLE:] = _read_overflow(
            scene, EX_OVERFLOW_KEY, n_ex - N_VISIBLE)

    verts = ict_numpy.ict_forward(id_full, ex_full, model)
    verts_blender = _ict_to_blender_axes(verts)

    mesh = obj.data
    flat = verts_blender.astype(np.float32).ravel()
    mesh.vertices.foreach_set("co", flat)
    mesh.update()


class ICTVIEWER_OT_UpdateMesh(bpy.types.Operator):
    bl_idname = "ictviewer.update_mesh"
    bl_label = "Update ICT Mesh"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        update_mesh(context)
        return {"FINISHED"}


def _on_slider_change(self, context):
    """Callback for slider property updates."""
    update_mesh(context)


def register():
    bpy.utils.register_class(ICTVIEWER_OT_UpdateMesh)


def unregister():
    bpy.utils.unregister_class(ICTVIEWER_OT_UpdateMesh)
