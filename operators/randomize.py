"""Randomize and reset ICT parameters.

Mirrors the FLAME viewer's randomization UI: a sigma operator property,
scene-level toggles for identity bands and expression, gaussian sampling
across the full 100 identity + 53 expression coefficient space.

ICT differences vs FLAME:
- Identity space is 100-dim (vs FLAME 300); split into bands 1-50 / 50-100
  to mirror FLAME's 1-100 / 100-300 control over coarse vs fine identity.
- Expression space is 53 ARKit blendshapes (vs FLAME's 100 PCA components).
  ARKit weights are nominally [0, 1]; we sample gaussian and clip — sigma=1
  gives roughly "fully expressed" averages, negative values produce inverse
  expressions (often weird but expressive).
- No pose/joints — ICT has no LBS rig, all motion is blendshape-driven.
"""

import numpy as np
import bpy

from .load_model import ensure_cache
from .update_mesh import (update_mesh, ID_OVERFLOW_KEY, EX_OVERFLOW_KEY,
                           N_VISIBLE)


class ICTVIEWER_OT_Randomize(bpy.types.Operator):
    bl_idname = "ictviewer.randomize"
    bl_label = "Randomize"
    bl_description = "Randomize ICT identity and expression parameters"
    bl_options = {"REGISTER", "UNDO"}

    sigma: bpy.props.FloatProperty(
        name="Sigma",
        description=("Standard deviation for random coefficients "
                     "(higher = more variation)"),
        default=1.5,
        min=0.1,
        max=5.0,
    )

    def execute(self, context):
        scene = context.scene

        model, _ = ensure_cache(context)
        if model is None:
            self.report(
                {"ERROR"},
                "ICT model not loaded. Re-load the NPZ "
                f"(saved path: {scene.ict_viewer_model_path or 'none'}).")
            return {"CANCELLED"}

        n_id = model["shapedirs"].shape[0]
        n_ex = model["expressiondirs"].shape[0]

        rng = np.random.default_rng()
        id_coeffs = rng.normal(0.0, self.sigma, size=n_id)
        # Match FLAME viewer's banded toggles: 1-50 ≈ "primary" identity
        # (coarse, high-variance modes), 50-100 ≈ "secondary" (fine detail).
        if not scene.ict_viewer_randomize_id_1:
            id_coeffs[: n_id // 2] = 0.0
        if not scene.ict_viewer_randomize_id_2:
            id_coeffs[n_id // 2 :] = 0.0

        if scene.ict_viewer_randomize_expression:
            # ARKit blendshapes are nominally [0, 1]. Sample gaussian to
            # match FLAME's UX, but clip to [-1, 1] to avoid wildly broken
            # geometry.
            ex_coeffs = np.clip(
                rng.normal(0.0, self.sigma, size=n_ex), -1.0, 1.0)
        else:
            ex_coeffs = np.zeros(n_ex)

        # Overflow first (no callback) so the visible-slider update fires
        # once with the full state already in place.
        if n_id > N_VISIBLE:
            scene[ID_OVERFLOW_KEY] = id_coeffs[N_VISIBLE:].tolist()
        if n_ex > N_VISIBLE:
            scene[EX_OVERFLOW_KEY] = ex_coeffs[N_VISIBLE:].tolist()

        # Visible sliders (clamped to slider UI range so the UI stays valid).
        scene.ict_viewer_id_params = np.clip(
            id_coeffs[:N_VISIBLE], -3.0, 3.0).tolist()
        scene.ict_viewer_ex_params = np.clip(
            ex_coeffs[:N_VISIBLE], -3.0, 3.0).tolist()

        return {"FINISHED"}


class ICTVIEWER_OT_Reset(bpy.types.Operator):
    bl_idname = "ictviewer.reset"
    bl_label = "Reset"
    bl_description = "Reset all parameters to neutral"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        scene = context.scene
        model, _ = ensure_cache(context)
        if model is not None:
            n_id = model["shapedirs"].shape[0]
            n_ex = model["expressiondirs"].shape[0]
            scene[ID_OVERFLOW_KEY] = [0.0] * max(0, n_id - N_VISIBLE)
            scene[EX_OVERFLOW_KEY] = [0.0] * max(0, n_ex - N_VISIBLE)
        scene.ict_viewer_id_params = [0.0] * N_VISIBLE
        scene.ict_viewer_ex_params = [0.0] * N_VISIBLE

        update_mesh(context)
        return {"FINISHED"}


def register():
    bpy.utils.register_class(ICTVIEWER_OT_Randomize)
    bpy.utils.register_class(ICTVIEWER_OT_Reset)


def unregister():
    bpy.utils.unregister_class(ICTVIEWER_OT_Reset)
    bpy.utils.unregister_class(ICTVIEWER_OT_Randomize)
