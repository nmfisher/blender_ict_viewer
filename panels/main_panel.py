"""Main sidebar panel for ICT Viewer."""

import os

import bpy
from ..operators.update_mesh import _on_slider_change, N_VISIBLE
from ..operators.load_model import ensure_cache


class ICTVIEWER_PT_MainPanel(bpy.types.Panel):
    bl_label = "ICT Viewer"
    bl_idname = "ICTVIEWER_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "ICT Viewer"

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        # ── Model ──
        box = layout.box()
        box.label(text="ICT FaceKit Model", icon="FILE")
        box.operator("ictviewer.load_model",
                     text="Load NPZ", icon="FILE_FOLDER")

        if scene.ict_viewer_loaded:
            box.label(text=f"  {os.path.basename(scene.ict_viewer_model_path)}")
            box.label(text=f"  {scene.ict_viewer_vert_count} verts, "
                           f"{scene.ict_viewer_face_count} faces")
            box.label(text=f"  {scene.ict_viewer_id_count} identity + "
                           f"{scene.ict_viewer_ex_count} expression modes")

        # ── Randomize ──
        box = layout.box()
        box.label(text="Randomize", icon="MOD_NOISE")
        row = box.row(align=True)
        row.operator("ictviewer.randomize", text="Randomize",
                     icon="MOD_NOISE")
        row.operator("ictviewer.reset", text="Reset", icon="LOOP_BACK")
        row = box.row(align=True)
        row.prop(scene, "ict_viewer_randomize_id_1", toggle=True)
        row.prop(scene, "ict_viewer_randomize_id_2", toggle=True)
        row.prop(scene, "ict_viewer_randomize_expression", toggle=True)

        if not scene.ict_viewer_loaded:
            layout.label(text="Load an NPZ file first.", icon="ERROR")
            layout.label(
                text="Build with build_ict_model.py first if needed.")
            return

        # Fetch model so we can label expression sliders with ARKit names.
        model, _ = ensure_cache(context)
        expr_names = (model["expression_names"]
                       if model is not None else None)

        # ── Identity Parameters ──
        box = layout.box()
        box.label(text="Identity Parameters", icon="MESH_ICOSPHERE")
        for i in range(N_VISIBLE):
            box.prop(scene, f"ict_viewer_id_params[{i}]",
                     text=f"Identity {i + 1:03d}", slider=True)

        # ── Expression Parameters (ARKit blendshapes) ──
        box = layout.box()
        box.label(text="Expression Parameters", icon="FACE_MAPS")
        for i in range(N_VISIBLE):
            label = (expr_names[i] if expr_names is not None and i < len(expr_names)
                     else f"Expr {i + 1:03d}")
            box.prop(scene, f"ict_viewer_ex_params[{i}]",
                     text=label, slider=True)


def register():
    bpy.utils.register_class(ICTVIEWER_PT_MainPanel)

    bpy.types.Scene.ict_viewer_loaded = bpy.props.BoolProperty(
        name="Loaded", default=False)
    bpy.types.Scene.ict_viewer_model_path = bpy.props.StringProperty(
        name="Model Path", default="")
    bpy.types.Scene.ict_viewer_vert_count = bpy.props.IntProperty(
        name="Vertices", default=0)
    bpy.types.Scene.ict_viewer_face_count = bpy.props.IntProperty(
        name="Faces", default=0)
    bpy.types.Scene.ict_viewer_id_count = bpy.props.IntProperty(
        name="Identity Modes", default=100)
    bpy.types.Scene.ict_viewer_ex_count = bpy.props.IntProperty(
        name="Expression Modes", default=53)

    bpy.types.Scene.ict_viewer_randomize_id_1 = bpy.props.BoolProperty(
        name="Identity 1-50",
        description=("Randomize ICT identity coefficients 0-49 "
                     "(primary identity)"),
        default=True,
    )
    bpy.types.Scene.ict_viewer_randomize_id_2 = bpy.props.BoolProperty(
        name="Identity 50-100",
        description=("Randomize ICT identity coefficients 50-99 "
                     "(secondary identity)"),
        default=True,
    )
    bpy.types.Scene.ict_viewer_randomize_expression = bpy.props.BoolProperty(
        name="Expression",
        description=("Randomize 53 ARKit blendshape coefficients "
                     "(clipped to [-1, 1])"),
        default=False,
    )

    bpy.types.Scene.ict_viewer_id_params = bpy.props.FloatVectorProperty(
        name="Identity", size=N_VISIBLE, default=[0.0] * N_VISIBLE,
        min=-3.0, max=3.0, subtype="NONE",
        update=_on_slider_change)

    bpy.types.Scene.ict_viewer_ex_params = bpy.props.FloatVectorProperty(
        name="Expression", size=N_VISIBLE, default=[0.0] * N_VISIBLE,
        min=-1.0, max=1.0, subtype="NONE",
        update=_on_slider_change)


def unregister():
    bpy.utils.unregister_class(ICTVIEWER_PT_MainPanel)

    del bpy.types.Scene.ict_viewer_ex_params
    del bpy.types.Scene.ict_viewer_id_params
    del bpy.types.Scene.ict_viewer_randomize_expression
    del bpy.types.Scene.ict_viewer_randomize_id_2
    del bpy.types.Scene.ict_viewer_randomize_id_1
    del bpy.types.Scene.ict_viewer_ex_count
    del bpy.types.Scene.ict_viewer_id_count
    del bpy.types.Scene.ict_viewer_face_count
    del bpy.types.Scene.ict_viewer_vert_count
    del bpy.types.Scene.ict_viewer_model_path
    del bpy.types.Scene.ict_viewer_loaded
