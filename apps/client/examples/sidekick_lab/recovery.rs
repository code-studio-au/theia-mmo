//! Choose compatible authored follow-up clips for the offline animation browser.

pub(super) struct FollowUp {
    pub name: String,
    pub looping: bool,
    pub keep_position: bool,
}

pub(super) fn following(name: &str, has_clip: impl Fn(&str) -> bool) -> Vec<FollowUp> {
    let mut result = Vec::new();
    let mut add = |name: String, looping: bool, keep_position: bool| {
        if has_clip(&name) {
            result.push(FollowUp {
                name,
                looping,
                keep_position,
            });
        }
    };
    let (stem, motion) = split_motion(name.strip_suffix("_Neut").unwrap_or(name));
    const SWORD_READY: &str = "A_MOD_SWD_Idle_Base_Neut";
    if stem.starts_with("A_MOD_SWD_Attack_") {
        if !stem.ends_with("_ReturnToIdle") {
            let recovery = format!("{stem}_ReturnToIdle{motion}_Neut");
            if has_clip(&recovery) {
                add(recovery, false, false);
            } else {
                add(
                    format!("{stem}_ReturnToIdle_Neut"),
                    false,
                    !motion.is_empty(),
                );
            }
        }
        add(SWORD_READY.into(), true, true);
        return result;
    }
    if let Some(block) = stem.strip_prefix("A_MOD_BOW_Blocking_") {
        if block.starts_with("Attack_") || block == "Parry" {
            add(
                "A_MOD_BOW_Blocking_ToBowDown_Neut".into(),
                false,
                !motion.is_empty(),
            );
        } else if block != "ToBowDown" {
            return result;
        }
        add("A_MOD_BOW_Stand_Idle_BowDown_Neut".into(), true, true);
        return result;
    }
    let Some((stance, action)) = stem
        .strip_prefix("A_MOD_BOW_")
        .and_then(|s| s.split_once('_'))
    else {
        return result;
    };
    let (action, camera) = action
        .strip_suffix("_FPV")
        .map_or((action, ""), |action| (action, "_FPV"));
    let bow_clip = |stance: &str, action: &str| {
        let exact = format!("A_MOD_BOW_{stance}_{action}{camera}_Neut");
        if has_clip(&exact) {
            exact
        } else {
            format!("A_MOD_BOW_{stance}_{action}_Neut")
        }
    };
    let shot = match (stance, action) {
        ("Stand", "Aiming_ToDrawn") => "Shoot_ToBowDown",
        ("Crouch", "Aiming_ToDrawn") => "Shoot_ToIdle",
        ("Kneeling" | "LeanBack" | "Sliding", "Aiming_ToDrawn") => "Shoot_ToAiming",
        (_, action) if action.starts_with("Shoot_") => action,
        (_, "Idle_BowDown_Reload") => "Shoot_ToBowDown",
        (_, "Aiming_Reload") => "Shoot_ToAiming",
        _ => return result,
    };
    if action == "Aiming_ToDrawn" {
        add(bow_clip(stance, shot), false, !motion.is_empty());
    }
    let (idle_stance, idle) = if stance == "Sliding" {
        add(
            bow_clip("Sliding", "ToIdle_Crouch"),
            false,
            !motion.is_empty(),
        );
        ("Crouch", "Idle_BowDown")
    } else if shot.contains("_ToCrouch_") {
        ("Crouch", "Idle_BowDown")
    } else if matches!(shot, "Shoot_ToBowDown" | "Shoot_ToIdle" | "Shoot_Leaping") {
        (stance, "Idle_BowDown")
    } else {
        (stance, "Aiming_Undrawn")
    };
    add(bow_clip(idle_stance, idle), true, true);
    result
}

fn split_motion(name: &str) -> (&str, &str) {
    for motion in ["_RMH", "_RMV", "_RM"] {
        if let Some(stem) = name.strip_suffix(motion) {
            return (stem, motion);
        }
    }
    (name, "")
}

#[cfg(test)]
mod tests {
    use super::*;

    fn names(steps: &[FollowUp]) -> Vec<&str> {
        steps.iter().map(|step| step.name.as_str()).collect()
    }

    #[test]
    fn sword_attack_uses_its_exact_recovery_variant_and_then_ready() {
        let steps = following("A_MOD_SWD_Attack_LightCombo01B_RM_Neut", |_| true);
        assert_eq!(
            names(&steps),
            [
                "A_MOD_SWD_Attack_LightCombo01B_ReturnToIdle_RM_Neut",
                "A_MOD_SWD_Idle_Base_Neut",
            ]
        );
        assert!(!steps[0].keep_position && steps[1].keep_position && steps[1].looping);
        let steps = following("A_MOD_SWD_Attack_LightLeaping01_RMH_Neut", |name| {
            !name.contains("RMH")
        });
        assert_eq!(
            steps[0].name,
            "A_MOD_SWD_Attack_LightLeaping01_ReturnToIdle_Neut"
        );
        assert!(steps[0].keep_position);
    }

    #[test]
    fn bow_draw_and_release_keep_the_authored_posture() {
        let steps = following("A_MOD_BOW_Crouch_Aiming_ToDrawn_FPV_Neut", |_| true);
        assert_eq!(
            names(&steps),
            [
                "A_MOD_BOW_Crouch_Shoot_ToIdle_FPV_Neut",
                "A_MOD_BOW_Crouch_Idle_BowDown_FPV_Neut",
            ]
        );
        let steps = following("A_MOD_BOW_Kneeling_Shoot_Reload_Neut", |_| true);
        assert_eq!(names(&steps), ["A_MOD_BOW_Kneeling_Aiming_Undrawn_Neut"]);
        assert!(following("A_MOD_SWD_Death_F_Neut", |_| true).is_empty());
    }
}
