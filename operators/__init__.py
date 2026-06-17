from . import load_model, update_mesh, randomize


def register():
    load_model.register()
    update_mesh.register()
    randomize.register()


def unregister():
    randomize.unregister()
    update_mesh.unregister()
    load_model.unregister()
