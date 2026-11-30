"""Blender's baked file-axis/units path for canonical, undeformed static meshes.

Scene placements already include imported model node transforms. Do not apply
those transforms a second time when producing a mesh-local prototype. Nonidentity
FBX geometric transforms need separate qualification and currently reject.
"""
def require_identity_geometry(model,model_id, *, unit_node_scale=False):
    from io_scene_fbx import parse_fbx
    root,_=parse_fbx.parse(str(model))
    objects,=[e for e in root.elems if e.id==b'Objects']
    node,=[e for e in objects.elems if e.id==b'Model' and e.props[0]==model_id]
    for container in node.elems:
        if container.id!=b'Properties70':continue
        for entry in container.elems:
            if entry.id!=b'P':continue
            key=entry.props[0]
            if key in (b'GeometricTranslation',b'GeometricRotation',b'GeometricScaling'):
                expected=(1,1,1) if key==b'GeometricScaling' else (0,0,0)
                if tuple(entry.props[4:])!=expected:raise ValueError('Nonidentity FBX geometric transform requires qualification')
            if unit_node_scale and key == b'Lcl Scaling' and tuple(entry.props[4:]) != (1, 1, 1):
                raise ValueError('Nested FBX root scale must be explicit')


def diffuse_texture_name(model, material_id):
    from io_scene_fbx import parse_fbx
    from unity_model_ids import signed_hash

    root, _ = parse_fbx.parse(str(model))
    objects, = [entry.elems for entry in root.elems if entry.id == b'Objects']
    connections, = [entry.elems for entry in root.elems if entry.id == b'Connections']
    materials = []
    for entry in objects:
        if entry.id == b'Material':
            name = entry.props[1].split(b'\0', 1)[0].decode()
            if signed_hash(f'Type:Material->{name}0') == material_id:
                materials.append(entry.props[0])
    if len(materials) != 1:
        raise ValueError('FBX material ID does not identify one source material')
    textures = {props[1] for entry in connections if entry.id == b'C'
                and len(props := entry.props) == 4 and props[0] == b'OP'
                and props[2] == materials[0] and props[3] == b'DiffuseColor'}
    files = {child.props[0].decode().replace('\\', '/').rsplit('/', 1)[-1]
             for entry in objects if entry.id == b'Texture' and entry.props[0] in textures
             for child in entry.elems if child.id in (b'FileName', b'RelativeFilename') and child.props[0]}
    if len(textures) != 1 or len(files) != 1:
        raise ValueError('FBX material needs one source diffuse texture')
    return files.pop()
