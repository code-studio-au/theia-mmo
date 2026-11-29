-- Upgrade the bounded cosmetic catalogue without altering any existing look.
ALTER TABLE theia.characters DROP CONSTRAINT character_appearance_v1;
UPDATE theia.characters SET appearance = appearance || decode('01000000000000000000000000000000000000000000', 'hex');
ALTER TABLE theia.characters
    ALTER COLUMN appearance SET DEFAULT decode('0000010000000001000000000000000000000000000000000000000000', 'hex'),
    ADD CONSTRAINT character_appearance_v2 CHECK (
        CASE WHEN octet_length(appearance) = 29 THEN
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
        ELSE FALSE END
    );
