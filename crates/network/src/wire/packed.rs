//! Bounded Renet movement. Each packet carries the complete visible ID set.
//! A missing row means "retain pose", never "despawn". Only absolute frames
//! can become baselines, so losing a delta never invalidates its successors.
use super::*;
use crate::Result;
use std::collections::BTreeMap;
const MAGIC: &[u8; 4] = b"TMS2";
pub(crate) const ACK: &[u8; 4] = b"TMA2";
fn compact() -> bool {
    #[cfg(feature = "r17l-stress")]
    {
        static ENABLED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        *ENABLED.get_or_init(|| std::env::var("R17L_OLD_MOVEMENT").as_deref() != Ok("1"))
    }
    #[cfg(not(feature = "r17l-stress"))]
    true
}
const ENTER: f32 = 256.;
pub(crate) const EXIT: f32 = 288.;
const HEADER: usize = 62;
// Renet counts a two-byte message-length varint before grouping messages.
// Fill the slice including that prefix to avoid emitting an empty packet.
const BUDGET: usize = MAX_BYTES - 2;
pub(super) const LOCAL_LIMIT: usize = if MAX_PLAYERS < 128 { MAX_PLAYERS } else { 128 };
const _: () = assert!(HEADER + 8 * LOCAL_LIMIT + LOCAL_LIMIT.div_ceil(8) + 2 * 26 <= BUDGET);

#[derive(Default)]
struct Priority {
    waited: u32,
    score: u32,
}
#[derive(Default)]
pub(crate) struct Sender {
    age: BTreeMap<u64, Priority>,
    key: Option<Snapshot>,
    confirmed: bool,
}
impl Sender {
    pub fn visible(&self, id: u64) -> bool {
        self.age.contains_key(&id)
    }
    pub fn acknowledge(&mut self, bytes: &[u8]) -> bool {
        if bytes.len() != 20 || !bytes.starts_with(ACK) {
            return false;
        }
        if let Some(k) = &self.key
            && bytes[4..12] == k.epoch.to_le_bytes()
            && bytes[12..] == k.tick.to_le_bytes()
        {
            self.confirmed = true;
        }
        true
    }
    pub fn encode(
        &mut self,
        mut s: Snapshot,
        owner: u64,
        target: Option<u64>,
        incoming: &[u64],
    ) -> Result<Vec<u8>> {
        if s.players.len() > MAX_PLAYERS {
            return Err("too many actors".into());
        }
        let focus = find(&s, owner).ok_or("missing observer")?.xz;
        let dist = |p: &Player| (p.xz[0] - focus[0]).powi(2) + (p.xz[1] - focus[1]).powi(2);
        s.players.retain(|p| {
            p.id == owner
                || Some(p.id) == target
                || incoming.binary_search(&p.id).is_ok()
                || dist(p)
                    <= if self.visible(p.id) {
                        EXIT * EXIT
                    } else {
                        ENTER * ENTER
                    }
        });
        if s.players.len() > LOCAL_LIMIT {
            let rank = |p: &Player| {
                let tier = if p.id == owner {
                    0
                } else if Some(p.id) == target {
                    1
                } else if incoming.binary_search(&p.id).is_ok() {
                    2
                } else {
                    3
                };
                let d = dist(p).sqrt() - if self.visible(p.id) { 3.0 } else { 0.0 };
                (tier, d, p.id)
            };
            // Rank once per candidate. Partition compact keys, leaving the
            // ordered player array intact for the gap encoder.
            let mut keys = [(0, 0.0_f32, 0_u64); MAX_PLAYERS];
            let keys = &mut keys[..s.players.len()];
            for (key, player) in keys.iter_mut().zip(&s.players) {
                *key = rank(player);
            }
            keys.select_nth_unstable_by(LOCAL_LIMIT, |&(i, d, k), &(j, e, l)| {
                i.cmp(&j).then_with(|| d.total_cmp(&e)).then(k.cmp(&l))
            });
            let chosen = &mut keys[..LOCAL_LIMIT];
            chosen.sort_unstable_by_key(|key| key.2);
            let mut ids = chosen.iter().map(|key| key.2).peekable();
            s.players.retain(|p| ids.next_if_eq(&p.id).is_some());
        }
        self.age.retain(|id, _| find(&s, *id).is_some());
        for p in &s.players {
            let moving = self
                .key
                .as_ref()
                .and_then(|k| find(k, p.id))
                .is_some_and(|old| old.xz != p.xz || old.y != p.y);
            let priority = self.age.entry(p.id).or_default();
            priority.waited = priority.waited.saturating_add(1);
            priority.score = priority.score.saturating_add(
                if incoming.binary_search(&p.id).is_ok() {
                    8
                } else if dist(p) < 32. * 32. {
                    4
                } else {
                    1
                } + u32::from(moving),
            );
        }
        let refresh = self.key.as_ref().is_none_or(|k| {
            k.epoch != s.epoch
                || k.origin != s.origin
                || s.tick.saturating_sub(k.tick)
                    >= if self.confirmed {
                        u64::from(s.tick_hz)
                    } else {
                        8
                    }
        });
        if refresh {
            self.confirmed = false;
        }
        let base = self.key.as_ref().filter(|_| self.confirmed);
        let mut out = Vec::with_capacity(MAX_BYTES);
        out.extend(MAGIC);
        out.extend(VERSION.to_le_bytes());
        out.extend(s.epoch.to_le_bytes());
        out.extend(s.tick.to_le_bytes());
        out.extend(s.tick_hz.to_le_bytes());
        for v in s.origin {
            out.extend(v.to_le_bytes());
        }
        out.extend(base.map_or(0, |b| b.tick).to_le_bytes());
        out.push(s.players.len() as u8);
        // Use small positive ID gaps when beneficial; fall back to fixed u64
        // for sparse, very large IDs to guarantee a bounded roster.
        let mut gaps = Vec::new();
        let mut last = 0;
        for p in &s.players {
            let mut n =
                p.id.checked_sub(last)
                    .filter(|v| *v > 0)
                    .ok_or("unordered movement")?;
            last = p.id;
            while n >= 128 {
                gaps.push(n as u8 | 128);
                n >>= 7;
            }
            gaps.push(n as u8);
        }
        if compact()
            && base.is_some_and(|b| {
                b.players
                    .iter()
                    .map(|p| p.id)
                    .eq(s.players.iter().map(|p| p.id))
            })
        {
            out.push(4); // roster exactly matches acknowledged key
        } else if gaps.len() < 8 * s.players.len() {
            out.push(1);
            out.extend(gaps);
        } else {
            out.push(0);
            for p in &s.players {
                out.extend(p.id.to_le_bytes());
            }
        }
        if refresh {
            out[HEADER - 1] |= 2;
        }
        let mask = out.len();
        out.resize(mask + s.players.len().div_ceil(8), 0);
        let mut order: Vec<_> = (0..s.players.len()).collect();
        order.sort_unstable_by_key(|&i| {
            let id = s.players[i].id;
            let priority = &self.age[&id];
            // Once overdue, oldest first regardless of motion or distance.
            // Even a roster of 128 sparse u64s leaves room for at least
            // two rotating poses in addition to self and the target.
            let overdue = if priority.waited >= 8 {
                priority.waited
            } else {
                0
            };
            (
                id != owner,
                Some(id) != target,
                std::cmp::Reverse((overdue, priority.score)),
                id,
            )
        });
        // 1 flag + 3 floats + sequence + facing at most.
        let mut rows = vec![([0u8; 23], 0); order.len()];
        let mut row = Vec::with_capacity(23);
        let mut used = out.len();
        for i in order {
            let p = &s.players[i];
            let prior = base.and_then(|b| find(b, p.id));
            // Keep membership and absolute keys intact. Decimate only remote
            // poses with a confirmed baseline, never a combat dependency.
            if compact()
                && prior.is_some()
                && p.id != owner
                && Some(p.id) != target
                && incoming.binary_search(&p.id).is_err()
                && self.age[&p.id].waited
                    < if dist(p) > 128. * 128. {
                        4
                    } else if dist(p) > 48. * 48. {
                        2
                    } else {
                        1
                    }
            {
                continue;
            }
            row.clear();
            write_row(&mut row, p, prior, p.id == owner)?;
            if used + row.len() <= BUDGET {
                used += row.len();
                out[mask + i / 8] |= 1 << (i % 8);
                self.age.insert(p.id, Priority::default());
                rows[i].0[..row.len()].copy_from_slice(&row);
                rows[i].1 = row.len();
            }
        }
        for (row, len) in rows {
            out.extend_from_slice(&row[..len]);
        }
        if refresh {
            let mut i = 0;
            s.players.retain(|_| {
                let include = out[mask + i / 8] & (1 << (i % 8)) != 0;
                i += 1;
                include
            });
            self.key = Some(s);
        }
        Ok(out)
    }
}

fn find(s: &Snapshot, id: u64) -> Option<&Player> {
    s.players
        .binary_search_by_key(&id, |p| p.id)
        .ok()
        .map(|i| &s.players[i])
}
fn quant(p: &Player) -> [i32; 3] {
    [p.xz[0], p.xz[1], p.y].map(|v| (v * 1000.).round() as i32)
}
fn write_row(out: &mut Vec<u8>, p: &Player, b: Option<&Player>, owner: bool) -> Result<()> {
    let same = b.is_some_and(|old| !owner && quant(old) == quant(p));
    let seq = b
        .and_then(|old| p.applied_sequence.checked_sub(old.applied_sequence))
        .and_then(|n| u16::try_from(n).ok());
    // Bits 3..5 select axes encoded as signed millimetre offsets.
    // Bits 6 and 7 select short delta / absolute sequence respectively.
    let mut mask = 0;
    let mut diff = [0i16; 3];
    if compact()
        && !same
        && !owner
        && let Some(old) = b
    {
        for (i, (a, z)) in quant(p).into_iter().zip(quant(old)).enumerate() {
            if !(-8388608..8388608).contains(&a) {
                return Err("position exceeds quantizer".into());
            }
            let Ok(d) = i16::try_from(a - z) else {
                mask = 0;
                break;
            };
            if d != 0 {
                mask |= 8 << i;
                diff[i] = d;
            }
        }
    }
    let short = compact() && seq.is_some_and(|n| n <= 255);
    let absolute = compact() && seq.is_none() && p.applied_sequence <= 65535;
    out.push(
        mask | (u8::from(short) << 6)
            | (u8::from(absolute) << 7)
            | u8::from(same)
            | u8::from(seq.is_some()) << 1
            | u8::from(p.facing.is_some()) << 2,
    );
    if mask != 0 {
        for d in diff.into_iter().filter(|d| *d != 0) {
            out.extend(d.to_le_bytes());
        }
    } else if !same {
        if owner {
            for v in [p.xz[0], p.xz[1], p.y] {
                out.extend(v.to_le_bytes());
            }
        } else {
            for n in quant(p) {
                if !(-8388608..8388608).contains(&n) {
                    return Err("position exceeds quantizer".into());
                }
                out.extend(&n.to_le_bytes()[..3]);
            }
        }
    }
    if absolute {
        out.extend((p.applied_sequence as u16).to_le_bytes());
    } else if short {
        out.push(seq.unwrap() as u8);
    } else if let Some(v) = seq {
        out.extend(v.to_le_bytes());
    } else {
        out.extend(p.applied_sequence.to_le_bytes());
    }
    if let Some(f) = p.facing {
        out.extend(f.units().to_le_bytes());
    }
    Ok(())
}

fn take<const N: usize>(input: &mut &[u8]) -> Result<[u8; N]> {
    let (bytes, rest) = input
        .split_first_chunk::<N>()
        .ok_or("short movement packet")?;
    *input = rest;
    Ok(*bytes)
}
fn read_row(bytes: &mut &[u8], id: u64, prior: Option<&Player>, owner: bool) -> Result<Player> {
    let [flags] = take(bytes)?;
    let axes = (flags >> 3) & 7;
    if (owner && (flags & 1 != 0 || axes != 0))
        || (axes != 0 && flags & 1 != 0)
        || (flags & 64 != 0 && flags & 2 == 0)
        || (flags & 128 != 0 && flags & 2 != 0)
    {
        return Err("movement flags".into());
    }
    let [x, z, y] = if axes != 0 {
        let mut pos = quant(prior.ok_or("missing offset base")?);
        for (i, v) in pos.iter_mut().enumerate() {
            if axes & (1 << i) != 0 {
                *v += i32::from(i16::from_le_bytes(take(bytes)?));
                if !(-8388608..8388608).contains(v) {
                    return Err("offset exceeds quantizer".into());
                }
            }
        }
        pos.map(|v| v as f32 / 1000.)
    } else if flags & 1 != 0 {
        let b = prior.ok_or("missing position base")?;
        [b.xz[0], b.xz[1], b.y]
    } else if owner {
        [
            f32::from_le_bytes(take(bytes)?),
            f32::from_le_bytes(take(bytes)?),
            f32::from_le_bytes(take(bytes)?),
        ]
    } else {
        let mut pos = [0.; 3];
        for v in &mut pos {
            let [a, b, c] = take(bytes)?;
            *v = (i32::from_le_bytes([0, a, b, c]) >> 8) as f32 / 1000.;
        }
        pos
    };
    let applied_sequence = if flags & 128 != 0 {
        u64::from(u16::from_le_bytes(take(bytes)?))
    } else if flags & 2 != 0 {
        prior
            .ok_or("missing sequence base")?
            .applied_sequence
            .checked_add(if flags & 64 != 0 {
                u64::from(take::<1>(bytes)?[0])
            } else {
                u64::from(u16::from_le_bytes(take(bytes)?))
            })
            .ok_or("sequence overflow")?
    } else {
        u64::from_le_bytes(take(bytes)?)
    };
    let facing = if flags & 4 != 0 {
        Some(theia_core::facing::Facing::from_units(u16::from_le_bytes(
            take(bytes)?,
        )))
    } else {
        None
    };
    Ok(Player {
        id,
        xz: [x, z],
        y,
        applied_sequence,
        facing,
    })
}
#[derive(Default)]
pub struct Receiver {
    key: Option<Snapshot>,
    previous: Option<Snapshot>,
}
impl Receiver {
    pub fn decode(
        &mut self,
        mut bytes: &[u8],
        owner: u64,
    ) -> Result<Option<(Snapshot, Option<Vec<u8>>)>> {
        if !(HEADER..=MAX_BYTES).contains(&bytes.len()) || &take::<4>(&mut bytes)? != MAGIC {
            return Err("movement framing".into());
        }
        let version = u32::from_le_bytes(take(&mut bytes)?);
        let epoch = u64::from_le_bytes(take(&mut bytes)?);
        let tick = u64::from_le_bytes(take(&mut bytes)?);
        let tick_hz = u32::from_le_bytes(take(&mut bytes)?);
        let mut origin = [0.; 3];
        for v in &mut origin {
            *v = f64::from_le_bytes(take(&mut bytes)?);
        }
        let baseline = u64::from_le_bytes(take(&mut bytes)?);
        let [count, kind] = take(&mut bytes)?;
        let mode = kind & 1;
        let is_key = kind & 2 != 0;
        let n = count as usize;
        if n == 0
            || n > LOCAL_LIMIT
            || (kind > 3 && !(kind == 4 && baseline != 0))
            || (is_key && baseline != 0)
            || tick == 0
            || baseline >= tick
            || version != VERSION
        {
            return Err("bad movement header".into());
        }
        if self
            .previous
            .as_ref()
            .is_some_and(|s| epoch == s.epoch && tick <= s.tick)
        {
            return Ok(None);
        }
        let base = self
            .key
            .as_ref()
            .filter(|b| b.tick == baseline && b.epoch == epoch && b.origin == origin);
        if baseline != 0 && base.is_none() {
            #[cfg(feature = "r17l-stress")]
            println!("missing_base peer={owner} tick={tick} base={baseline}");
            return Ok(None);
        }
        let mut ids = Vec::with_capacity(n);
        let mut last = 0u64;
        if kind == 4 && base.is_none_or(|b| b.players.len() != n) {
            return Err("invalid key roster".into());
        }
        for i in 0..n {
            let id = if kind == 4 {
                base.unwrap().players[i].id
            } else if mode == 0 {
                u64::from_le_bytes(take(&mut bytes)?)
            } else {
                let mut delta = 0u64;
                for shift in (0..=63).step_by(7) {
                    let [v] = take(&mut bytes)?;
                    if shift == 63 && v > 1 {
                        return Err("id overflow".into());
                    }
                    delta |= u64::from(v & 127) << shift;
                    if v < 128 {
                        break;
                    }
                }
                last.checked_add(delta).ok_or("id overflow")?
            };
            if id <= last {
                return Err("unordered actors".into());
            }
            last = id;
            ids.push(id);
        }
        let (mask, rest) = bytes
            .split_at_checked(n.div_ceil(8))
            .ok_or("missing mask")?;
        bytes = rest;
        let mut s = Snapshot {
            version,
            epoch,
            tick,
            tick_hz,
            origin,
            players: Vec::with_capacity(n),
        };
        for (i, id) in ids.iter().copied().enumerate() {
            if mask[i / 8] & (1 << (i % 8)) != 0 {
                s.players.push(read_row(
                    &mut bytes,
                    id,
                    base.and_then(|b| find(b, id)),
                    id == owner,
                )?);
            }
        }
        if !bytes.is_empty() || find(&s, owner).is_none() {
            return Err("invalid movement payload".into());
        }
        let mut s = Snapshot::validate_snapshot(s)?;
        let ack = if is_key {
            self.key = Some(s.clone());
            Some([ACK.as_slice(), &epoch.to_le_bytes(), &tick.to_le_bytes()].concat())
        } else {
            None
        };
        if s.players.len() != n
            && let Some(old) = &self.previous
            && old.epoch == epoch
            && let Some(rebased) = old.projected(s.frame().ok_or("bad frame")?)
        {
            // Only carry omitted rows whose IDs are still in this packet's roster.
            for (i, id) in ids.iter().enumerate() {
                if mask[i / 8] & (1 << (i % 8)) == 0
                    && let Some(p) = find(&rebased, *id)
                {
                    s.players.push(p.clone());
                }
            }
            s.players.sort_unstable_by_key(|p| p.id);
        }
        self.previous = Some(s.clone());
        Ok(Some((s, ack)))
    }
}
