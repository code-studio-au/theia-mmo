-- Preserve original textures for every existing character; enable each dye explicitly.
ALTER TABLE theia.characters DROP CONSTRAINT character_appearance_v2;
UPDATE theia.characters SET appearance = appearance || decode('00000000000000000000000000000000000000000000000000000000', 'hex');
ALTER TABLE theia.characters
    ALTER COLUMN appearance SET DEFAULT decode('000001000000000100000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', 'hex'),
    ADD CONSTRAINT character_appearance_v3 CHECK (
        CASE WHEN octet_length(appearance) = 57 THEN
        get_byte(appearance,0) < 2
        AND get_byte(appearance,1) < 36
        AND get_byte(appearance,2) < 39
        AND get_byte(appearance,3) < 19
        AND get_byte(appearance,4) < 12
        AND get_byte(appearance,5) < 4
        AND get_byte(appearance,6) < 2
        AND get_byte(appearance,7) < 11
        AND get_byte(appearance,8) < 30
        AND get_byte(appearance,9) < 30
        AND get_byte(appearance,10) < 22
        AND get_byte(appearance,11) < 22
        AND get_byte(appearance,12) < 20
        AND get_byte(appearance,13) < 20
        AND get_byte(appearance,14) < 19
        AND get_byte(appearance,15) < 19
        AND get_byte(appearance,16) < 21
        AND get_byte(appearance,17) < 21
        AND get_byte(appearance,18) < 29
        AND get_byte(appearance,19) < 14
        AND get_byte(appearance,20) < 4
        AND get_byte(appearance,21) < 16
        AND get_byte(appearance,22) < 22
        AND get_byte(appearance,23) < 22
        AND get_byte(appearance,24) < 7
        AND get_byte(appearance,25) < 7
        AND get_byte(appearance,26) < 13
        AND get_byte(appearance,27) < 12
        AND get_byte(appearance,28) < 12
        AND (get_byte(appearance,0) = 0 OR (get_byte(appearance,3) = 0 AND get_byte(appearance,7) < 8))
        AND (get_byte(appearance,29) = 1 OR (get_byte(appearance,29) = 0 AND get_byte(appearance,30) = 0 AND get_byte(appearance,31) = 0 AND get_byte(appearance,32) = 0))
        AND (get_byte(appearance,33) = 1 OR (get_byte(appearance,33) = 0 AND get_byte(appearance,34) = 0 AND get_byte(appearance,35) = 0 AND get_byte(appearance,36) = 0))
        AND (get_byte(appearance,37) = 1 OR (get_byte(appearance,37) = 0 AND get_byte(appearance,38) = 0 AND get_byte(appearance,39) = 0 AND get_byte(appearance,40) = 0))
        AND (get_byte(appearance,41) = 1 OR (get_byte(appearance,41) = 0 AND get_byte(appearance,42) = 0 AND get_byte(appearance,43) = 0 AND get_byte(appearance,44) = 0))
        AND (get_byte(appearance,45) = 1 OR (get_byte(appearance,45) = 0 AND get_byte(appearance,46) = 0 AND get_byte(appearance,47) = 0 AND get_byte(appearance,48) = 0))
        AND (get_byte(appearance,49) = 1 OR (get_byte(appearance,49) = 0 AND get_byte(appearance,50) = 0 AND get_byte(appearance,51) = 0 AND get_byte(appearance,52) = 0))
        AND (get_byte(appearance,53) = 1 OR (get_byte(appearance,53) = 0 AND get_byte(appearance,54) = 0 AND get_byte(appearance,55) = 0 AND get_byte(appearance,56) = 0))
        ELSE FALSE END
    );
