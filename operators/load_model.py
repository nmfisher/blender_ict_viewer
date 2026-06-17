"""Load an ICT FaceKit npz and create a mesh in the viewport."""

import os
import bpy

from .. import ict_numpy

MESH_NAME = "ICT_Viewer"


# Module-level cache: survives between operator calls within a session.
_ict_cache = None
_cache_path = None


def get_cache():
    """Return (model_data, cache_path) or (None, None) if not loaded."""
    return _ict_cache, _cache_path


def ensure_cache(context):
    """Return (model_data, cache_path), reloading from the scene's stored
    npz path if the in-memory cache was lost (e.g. after a Blender restart).
    Returns (None, None) if no path is stored or the file is missing.
    """
    global _ict_cache, _cache_path
    if _ict_cache is not None:
        return _ict_cache, _cache_path
    path = context.scene.ict_viewer_model_path
    if not path or not os.path.isfile(path):
        return None, None
    try:
        _ict_cache = ict_numpy.load_ict_model(path)
        _cache_path = path
    except Exception:
        return None, None
    return _ict_cache, _cache_path


def _ict_to_blender_axes(verts):
    """ICT Y-up → Blender Z-up: (x, y, z) → (x, -z, y).

    Same transform as FLAME — both ICT and FLAME author meshes Y-up,
    Z-forward; Blender is Z-up.
    """
    out = verts.copy()
    out[:, 1] = -verts[:, 2]
    out[:, 2] = verts[:, 1]
    return out


def _blender_to_ict_axes(verts):
    """Blender Z-up → ICT Y-up: (x, y, z) → (x, z, -y)."""
    out = verts.copy()
    out[:, 1] = verts[:, 2]
    out[:, 2] = -verts[:, 1]
    return out


class ICTVIEWER_OT_LoadModel(bpy.types.Operator):
    bl_idname = "ictviewer.load_model"
    bl_label = "Load ICT NPZ"
    bl_description = ("Load the ICT FaceKit npz cache (build it with "
                       "build_ict_model.py if you don't have one yet)")

    filepath: bpy.props.StringProperty(subtype="FILE_PATH")
    filter_glob: bpy.props.StringProperty(
        default="*.npz", options={"HIDDEN"})

    def invoke(self, context, event):
        if not self.filepath:
            self.filepath = os.path.expanduser("~")
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        global _ict_cache, _cache_path

        path = bpy.path.abspath(self.filepath)
        if not os.path.isfile(path):
            self.report({"ERROR"}, f"File not found: {path}")
            return {"CANCELLED"}

        try:
            model = ict_numpy.load_ict_model(path)
        except Exception as e:
            self.report({"ERROR"}, f"Failed to load NPZ: {e}")
            return {"CANCELLED"}

        _ict_cache = model
        _cache_path = path

        n_verts = model["template"].shape[0]
        n_faces = model["faces"].shape[0]
        n_id = model["shapedirs"].shape[0]
        n_ex = model["expressiondirs"].shape[0]

        v_blender = _ict_to_blender_axes(model["template"])

        old = bpy.data.objects.get(MESH_NAME)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        old_mesh = bpy.data.meshes.get(MESH_NAME)
        if old_mesh:
            bpy.data.meshes.remove(old_mesh)

        mesh = bpy.data.meshes.new(MESH_NAME)
        mesh.from_pydata(v_blender.tolist(), [], model["faces"].tolist())
        mesh.update()

        obj = bpy.data.objects.new(MESH_NAME, mesh)
        context.scene.collection.objects.link(obj)

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        context.view_layer.objects.active = obj

        # Zoom to fit
        for area in context.screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    try:
                        with context.temp_override(
                            area=area,
                            region=area.regions[-1],
                            space_data=space,
                        ):
                            bpy.ops.view3d.view_all(center=True)
                    except RuntimeError:
                        pass
                    break
            break

        scene = context.scene
        scene.ict_viewer_loaded = True
        scene.ict_viewer_model_path = path
        scene.ict_viewer_vert_count = n_verts
        scene.ict_viewer_face_count = n_faces
        scene.ict_viewer_id_count = n_id
        scene.ict_viewer_ex_count = n_ex

        # Reset sliders + overflow
        scene["ict_viewer_id_overflow"] = [0.0] * max(0, n_id - 10)
        scene["ict_viewer_ex_overflow"] = [0.0] * max(0, n_ex - 10)
        scene.ict_viewer_id_params = [0.0] * 10
        scene.ict_viewer_ex_params = [0.0] * 10

        self.report({"INFO"},
                     f"Loaded {os.path.basename(path)}: "
                     f"{n_verts} verts, {n_faces} faces, "
                     f"{n_id} identity + {n_ex} expression modes")
        return {"FINISHED"}


def register():
    bpy.utils.register_class(ICTVIEWER_OT_LoadModel)


def unregister():
    bpy.utils.unregister_class(ICTVIEWER_OT_LoadModel)
