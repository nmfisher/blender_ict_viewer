bl_info = {
    "name": "ICT Viewer",
    "author": "metahuman_automation",
    "version": (0, 1, 0),
    "blender": (4, 3, 0),
    "location": "View3D > Sidebar > ICT Viewer",
    "description": "Load ICT FaceKit model and interactively explore identity/expression coefficients",
    "category": "3D View",
}


def register():
    from . import panels, operators
    panels.register()
    operators.register()


def unregister():
    from . import operators, panels
    operators.unregister()
    panels.unregister()
