"""Validate private baked dye masks and coloured, skin-matched catalogue atlases."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image
from character_appearance import CATALOGUE, CATALOGUE_FIELDS, FULL_COUNTS
from render_character_thumbnails import COLUMNS, TILE_SIZE, render_stem


def verify(directory):
    mask=np.array(Image.open(directory/'dye-mask.png').convert('RGBA'))
    assert set(np.unique(mask[:,:,0]))==set(range(8))
    skin=np.array(Image.open(directory/'source/mask-3.png').convert('RGB'))
    hair=np.array(Image.open(directory/'source/mask-4.png').convert('RGB'))
    assert np.all(mask[:,:,0][(skin<=127).any(axis=2) | (hair[:,:,2]<=127)]==0),'Dyes touch skin or hair'
    assert np.all(mask[:,:,3]==255)
    report=json.loads((directory/'appearance-options.json').read_text())
    assert report['schema']==1 and report['tile_size']==TILE_SIZE and report['columns']==COLUMNS
    assert report['colour_pipeline']=='linear-reinhard-v1'
    assert report['full_colour'] and report['skin_colours']==len(CATALOGUE['skin_colours'])==12
    changes=0
    records={(r['body'],r['field'],r['value']):r['tile'] for r in report['records']}
    atlas_size=(COLUMNS*TILE_SIZE,((sum(FULL_COUNTS)+COLUMNS-1)//COLUMNS)*TILE_SIZE)
    hashes=report['skin_atlases']
    assert len(hashes)==24
    for body in range(2):
        for skin in range(12):
            path=directory/f'appearance-options-body-{body}-skin-{skin}.png'
            assert hashlib.sha256(path.read_bytes()).hexdigest()==hashes[path.name]
            with Image.open(path) as image:
                assert image.size==atlas_size and image.mode=='RGBA'
        base=np.array(Image.open(directory/f'appearance-options-body-{body}-skin-0.png'))
        darkest=np.array(Image.open(directory/f'appearance-options-body-{body}-skin-11.png'))
        assert np.array_equal(base[:,:,3],darkest[:,:,3]),'Skin choice changes thumbnail silhouettes'
        assert (np.max(base[:,:,:3],axis=2)-np.min(base[:,:,:3],axis=2)>20).sum()>10000,'Atlas still grayscale'
        for field,definition in enumerate(CATALOGUE_FIELDS):
            if field in (4,5):continue
            for value in range(len(definition['parts'][body])):
                tile=sum(FULL_COUNTS[:field])+value
                x=tile%COLUMNS*TILE_SIZE;y=tile//COLUMNS*TILE_SIZE
                if value == 0 and (field in (2,3,7) or field >= 8):
                    assert not np.any(base[y:y+TILE_SIZE,x:x+TILE_SIZE,3])
                    continue
                assert records.pop((body,field,value))==tile
                skin_mask=np.array(Image.open(directory/'thumbnail-skin-masks'/f'{render_stem(body,field,value)}.png').convert('RGB'))
                a=base[y:y+TILE_SIZE,x:x+TILE_SIZE];b=darkest[y:y+TILE_SIZE,x:x+TILE_SIZE]
                assert np.any(a[:,:,3]),(body,field,value,'Missing tile')
                changed=np.any(a[:,:,:3]!=b[:,:,:3],axis=2)
                assert not np.any(changed & ~np.any(skin_mask,axis=2)),(body,field,value,'Skin changed a non-skin pixel')
                changes+=int(changed.sum())
    assert changes>10000 and not records
    result=dict(dye_channels=7,skin_palettes=12,option_atlases=len(hashes),tile_size=TILE_SIZE,
                skin_and_hair_protected=True,full_colour=True,skin_only_thumbnail_pixels_changed=changes)
    (directory.parent/'colour-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);verify(p.parse_args().directory)
