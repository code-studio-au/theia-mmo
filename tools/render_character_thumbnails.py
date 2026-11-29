#!/usr/bin/env python3
"""Bake full-colour model options using linear skin recolouring and the game's tonemapper.

Run with build/blender-tools/bin/python. Licensed model images stay in build.
All twelve skin tones use the actual palette RGBs; colour is applied before
Reinhard luminance tonemapping, never multiplied into a display-tonemapped image.
"""
import argparse
import hashlib
import json
from pathlib import Path
from character_appearance import CATALOGUE, CATALOGUE_FIELDS, FULL_COUNTS, default_values, selected_parts


CLOSE_UP_FIELDS = (1, 2, 3, 7, 18, 20)
TILE_SIZE = 224
COLUMNS = 32


def render_stem(body, field, value):
    framing = '-head-detail-v1' if field in CLOSE_UP_FIELDS else ''
    if field in (24, 25):
        framing = '-elbow-outer-v1'
    if field == 26:
        framing = '-hip-outer-v1'
    return f'{body}-{field}-{value}{framing}-{TILE_SIZE}px'


def render(directory, reuse_linear=False):
    import bpy
    import numpy as np
    from mathutils import Vector
    from PIL import Image
    directory=directory.resolve(strict=True);source=directory/'character-variants.glb'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU'
    scene.cycles.samples=16;scene.cycles.use_denoising=True
    scene.render.resolution_x=scene.render.resolution_y=TILE_SIZE;scene.render.resolution_percentage=100
    scene.render.film_transparent=True;scene.render.image_settings.color_mode='RGBA'
    scene.render.threads_mode='FIXED';scene.render.threads=4
    rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
    for track in list(rig.animation_data.nla_tracks):rig.animation_data.nla_tracks.remove(track)
    rig.animation_data.action=bpy.data.actions['Idle'];rig.animation_data.action_slot=bpy.data.actions['Idle'].slots[0];scene.frame_set(1)
    meshes=[o for o in bpy.data.objects if o.type=='MESH']
    head_parts = {name for field in CLOSE_UP_FIELDS
                  for parts in CATALOGUE_FIELDS[field]['parts'] for name in parts if name}
    depsgraph = bpy.context.evaluated_depsgraph_get()
    head_bounds = {}
    for mesh in meshes:
        if mesh.name in head_parts:
            posed = mesh.evaluated_get(depsgraph)
            head_bounds[mesh.name] = [posed.matrix_world @ Vector(p) for p in posed.bound_box]
    original_materials={m.name:list(m.data.materials) for m in meshes}
    skin=np.array(Image.open(directory/'source/mask-3.png').convert('RGB'))
    regions=np.zeros_like(skin);regions[skin[:,:,0]<=127]=[255,0,0];regions[skin[:,:,2]<=127]=[0,255,0];regions[skin[:,:,1]<=127]=[0,0,255]
    mask_path=directory/'source/thumbnail-skin-mask.png';Image.fromarray(regions).save(mask_path)
    region_image=bpy.data.images.load(str(mask_path));region_image.colorspace_settings.name='Non-Color'
    material=bpy.data.materials.new('ThumbnailSkinRegions');material.use_nodes=True
    nodes=material.node_tree.nodes;nodes.clear();texture=nodes.new('ShaderNodeTexImage');texture.image=region_image;texture.interpolation='Closest'
    emission=nodes.new('ShaderNodeEmission');output=nodes.new('ShaderNodeOutputMaterial')
    material.node_tree.links.new(texture.outputs['Color'],emission.inputs['Color']);material.node_tree.links.new(emission.outputs['Emission'],output.inputs['Surface'])
    camera_data=bpy.data.cameras.new('CatalogueCamera');camera=bpy.data.objects.new('CatalogueCamera',camera_data)
    scene.collection.objects.link(camera);scene.camera=camera;camera_data.type='ORTHO'
    for name,position,energy,size in [('Key',(-3,-4,5),700,4),('Fill',(3,-2,2),300,3),('Rim',(1,3,4),850,3)]:
        light=bpy.data.lights.new(name,'AREA');light.energy=energy;light.shape='DISK';light.size=size
        obj=bpy.data.objects.new(name,light);scene.collection.objects.link(obj);obj.location=position
        obj.rotation_euler=(Vector((0,0,1.2))-obj.location).to_track_quat('-Z','Y').to_euler()
    for folder in ('thumbnails','thumbnail-linear','thumbnail-skin-masks'):(directory/folder).mkdir(exist_ok=True)
    rows=(sum(FULL_COUNTS)+COLUMNS-1)//COLUMNS
    size=(COLUMNS*TILE_SIZE,rows*TILE_SIZE)
    def linear(v):return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
    def srgb(v):return np.where(v<=.0031308,v*12.92,1.055*np.maximum(v,0)**(1/2.4)-.055)
    def tones(skin):return linear(np.array([skin,[round(c*.8) for c in skin],[round(c*.9) for c in skin]])/255.)
    old=tones(CATALOGUE['skin_colours'][0]);records=[];hashes={}
    for body in range(2):
        atlases=[Image.new('RGBA',size) for _ in CATALOGUE['skin_colours']]
        for field,definition in enumerate(CATALOGUE_FIELDS):
            if field in (4,5):continue
            for value in range(len(definition['parts'][body])):
                if value == 0 and (field in (2,3,7) or field >= 8):
                    continue  # The UI uses a remove or reset symbol for these choices.
                values=default_values(body);values[field]=value
                if values[0]==1:values[3]=0
                if field in (1, 3, 7, 20):
                    values[2] = 0
                names=set(selected_parts(values))
                for mesh in meshes:mesh.hide_render=mesh.name not in names
                head=field in (1,2,3,7,18,19,20)
                target=Vector((0,0,1.55 if head else .87));camera.location=target+Vector((.35,3 if field==21 else -3,.06))
                camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera_data.ortho_scale=.85 if head else 2.3
                focus=CATALOGUE_FIELDS[field]['parts'][values[0]][value]
                if field in CLOSE_UP_FIELDS:
                    # Fit the posed head and every visible attachment in camera
                    # space, including long hair, tall helmets and wide brims.
                    offset = Vector((1.15 if field in (2, 20) else .40, -3., .10))
                    orientation = (-offset).to_track_quat('-Z', 'Y')
                    inverse = orientation.inverted()
                    points = [inverse @ p for name in sorted(names & head_parts)
                              for p in head_bounds[name]]
                    low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
                    high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
                    centre = orientation @ ((low + high) * .5)
                    camera.location = centre + offset
                    camera.rotation_euler = orientation.to_euler()
                    camera_data.ortho_scale = max(high.x-low.x, high.y-low.y) * 1.18
                elif field>=8 and focus:
                    mesh=next(m for m in meshes if m.name==focus);points=[mesh.matrix_world@Vector(p) for p in mesh.bound_box]
                    low=Vector(tuple(min(p[i] for p in points) for i in range(3)));high=Vector(tuple(max(p[i] for p in points) for i in range(3)))
                    target=(low+high)*.5
                    # Back attachments and elbow plates face the rear of the rig.
                    view_x = -.40 if field == 24 else .40 if field == 25 else .25
                    offset = Vector((view_x, 3 if field in (21, 24, 25) else -3, .06))
                    if field == 26:
                        # Show the outside of the belt, accounting for the side
                        # and angle at which this pouch, book or bottle is worn.
                        offset = Vector((target.x, target.y, .018)).normalized() * 3
                    camera.location = target + offset
                    camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
                    if field == 26:
                        inverse = camera.rotation_euler.to_quaternion().inverted()
                        extents = [inverse @ (p - target) for p in points]
                        camera_data.ortho_scale = max(.15, 2 * max(max(abs(p.x), abs(p.y)) for p in extents)) * 1.2
                    else:
                        camera_data.ortho_scale=max(high.x-low.x,high.z-low.z,.15)*1.2
                    for mesh in meshes:mesh.hide_render=mesh.name!=focus
                stem=render_stem(body,field,value);exr=directory/'thumbnail-linear'/f'{stem}.exr';mask_file=directory/'thumbnail-skin-masks'/f'{stem}.png'
                if not reuse_linear or not exr.exists():
                    scene.render.image_settings.file_format='OPEN_EXR';scene.render.image_settings.color_depth='32';scene.render.filepath=str(exr)
                    bpy.ops.render.render(write_still=True)
                if not reuse_linear or not mask_file.exists():
                    for mesh in meshes:
                        mesh.data.materials.clear();mesh.data.materials.append(material)
                    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_depth='8';scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.cycles.use_denoising=False
                    scene.render.filepath=str(mask_file);bpy.ops.render.render(write_still=True)
                    for mesh in meshes:
                        mesh.data.materials.clear()
                        for slot in original_materials[mesh.name]:mesh.data.materials.append(slot)
                    scene.cycles.use_denoising=True
                frame=bpy.data.images.load(str(exr),check_existing=False)
                pixels=np.empty(TILE_SIZE*TILE_SIZE*4,dtype=np.float32);frame.pixels.foreach_get(pixels);pixels=pixels.reshape(TILE_SIZE,TILE_SIZE,4)[::-1].copy()
                if frame.alpha_mode=='PREMUL':pixels[:,:,:3]/=np.maximum(pixels[:,:,3:],1e-8)
                bpy.data.images.remove(frame)
                mask=linear(np.array(Image.open(mask_file).convert('RGB'))/255.);mask/=np.maximum(mask.sum(axis=2,keepdims=True),1.)
                tile=sum(FULL_COUNTS[:field])+value
                for index,skin_colour in enumerate(CATALOGUE['skin_colours']):
                    lit=pixels[:,:,:3]*(1+np.einsum('hwc,cd->hwd',mask,tones(skin_colour)/old-1))
                    # Same operator as the character preview and player portrait.
                    luminance=np.einsum('hwc,c->hw',lit,[.2126,.7152,.0722])[:,:,None]
                    display=srgb(np.maximum(lit,0)/(1+np.maximum(luminance,0)))
                    rgba=np.empty((TILE_SIZE,TILE_SIZE,4),dtype=np.uint8);rgba[:,:,:3]=np.rint(np.clip(display,0,1)*255);rgba[:,:,3]=np.rint(np.clip(pixels[:,:,3],0,1)*255)
                    picture=Image.fromarray(rgba)
                    if index==0:picture.save(directory/'thumbnails'/f'{body}-{field}-{value}.png')
                    atlases[index].paste(picture,(tile%COLUMNS*TILE_SIZE,tile//COLUMNS*TILE_SIZE))
                records.append(dict(body=body,field=field,value=value,tile=tile))
        for index,atlas in enumerate(atlases):
            path=directory/f'appearance-options-body-{body}-skin-{index}.png'
            pending=path.with_suffix('.pending.png');atlas.save(pending);pending.replace(path)
            hashes[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
    report=dict(schema=1,full_colour=True,colour_pipeline='linear-reinhard-v1',
                skin_colours=len(CATALOGUE['skin_colours']),skin_atlases=hashes,
                source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                blender=bpy.app.version_string,columns=COLUMNS,tile_size=TILE_SIZE,records=records)
    (directory/'appearance-options.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--players',type=Path,required=True);p.add_argument('--reuse-linear',action='store_true',help='Recompose verified linear render tiles without rerendering geometry');args=p.parse_args();render(args.players,args.reuse_linear)
