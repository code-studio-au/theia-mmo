"""Cosmetic input bounds and the real private creation handoff."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from character_appearance import validate, FIELDS, COUNTS
from account_selection import select_character

APPEARANCE = dict(schema=1, body=1, face=2, hair=4, facial_hair=0, skin=2, hair_colour=3, outfit=1)


class Appearance(unittest.TestCase):
    def test_rejects_each_invalid_boundary_boolean_and_combination(self):
        self.assertEqual(validate(APPEARANCE), APPEARANCE)
        for key, count in zip(FIELDS, COUNTS):
            for invalid in (-1, count, True, 0.5):
                with self.subTest(key=key, invalid=invalid), self.assertRaises(ValueError):
                    validate(dict(APPEARANCE, **{key: invalid}))
        for changes in ({'schema': 2}, {'unknown': 0}, {'facial_hair': 1}):
            with self.assertRaises(ValueError):
                validate(dict(APPEARANCE, **changes))

    def test_handoff_passes_exact_validated_appearance_and_never_accepts_path(self):
        for appearance in (APPEARANCE, dict(APPEARANCE, mesh='/tmp/arbitrary.glb')):
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root/'selection.json').write_text(json.dumps(dict(schema=1, create_name='Arden', appearance=appearance)))
                calls = []
                def create(name, value):
                    calls.append((name, value))
                    return {'id': 'synthetic'}
                account = SimpleNamespace(characters=lambda: [], create_character=create)
                if appearance == APPEARANCE:
                    self.assertEqual(select_character(account, root, lambda: False), 'synthetic')
                    self.assertEqual(calls, [('Arden', APPEARANCE)])
                else:
                    with self.assertRaises(ValueError):
                        select_character(account, root, lambda: False)
                    self.assertEqual(calls, [])


class FullCatalogue(unittest.TestCase):
    def test_all_parts_are_reachable_and_all_fields_validate(self):
        from character_appearance import CATALOGUE_FIELDS, FULL_COUNTS, default_values, selected_parts
        seen = set()
        for body in range(2):
            for field, definition in enumerate(CATALOGUE_FIELDS):
                for value in range(len(definition['parts'][body])):
                    values = default_values(body)
                    values[field] = value
                    appearance = dict(schema=2, **dict(zip(FIELDS, values[:7])), parts=values[7:])
                    self.assertEqual(validate(appearance), appearance)
                    seen.update(selected_parts(values))
            for i,count in enumerate(FULL_COUNTS):
                values=default_values(body); values[i]=count
                with self.assertRaises(ValueError):
                    validate(dict(schema=2, **dict(zip(FIELDS,values[:7])),parts=values[7:]))
        self.assertEqual(len(seen),720)

    def test_hat_does_not_add_fallback_hair(self):
        from character_appearance import default_values, selected_parts
        values = default_values()
        values[2] = 38
        values[18] = 4
        self.assertFalse(any(part.startswith('Chr_Hair_') for part in selected_parts(values)))
        values[18] = 12
        self.assertIn('Chr_Hair_38', selected_parts(values))
        values[18] = 0
        self.assertIn('Chr_Hair_38', selected_parts(values))

    def test_custom_dyes_are_bounded_and_preserve_legacy_schemas(self):
        from character_appearance import default_values
        values=default_values()
        appearance=dict(schema=3, **dict(zip(FIELDS,values[:7])),parts=values[7:],dyes=[[0,255,123],None,[255,0,255],None,None,None,[0,0,0]])
        self.assertEqual(validate(appearance),appearance)
        for bad in (None, [], [None]*8, [[True,0,0]]+[None]*6, [[-1,0,0]]+[None]*6, [[256,0,0]]+[None]*6, [[1,2]]+[None]*6, [[1.5,0,0]]+[None]*6):
            with self.assertRaises(ValueError):validate(dict(appearance,dyes=bad))
        with self.assertRaises(ValueError):validate({k:v for k,v in appearance.items() if k!='dyes'})
        with self.assertRaises(ValueError):validate(dict(appearance,schema=2))

    def test_v2_requires_complete_bounded_parts_and_rejects_paths(self):
        from character_appearance import default_values
        values=default_values()
        appearance=dict(schema=2, **dict(zip(FIELDS,values[:7])),parts=values[7:])
        for parts in (None, [], values[7:]+[0], [255]*22, [True]*22):
            with self.assertRaises(ValueError): validate(dict(appearance,parts=parts))
        with self.assertRaises(ValueError): validate(dict(appearance,mesh='../mesh.glb'))

if __name__ == '__main__':
    unittest.main()
