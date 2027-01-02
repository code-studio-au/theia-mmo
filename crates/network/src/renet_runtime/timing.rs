//! Opt-in, bounded local qualification. Never log from the simulation loop.
//! Columns after work are non-overlapping wall durations in microseconds.
use tokio::time::Instant;
const LIMIT: usize = 4096;

#[derive(Default)]
pub(super) struct Trace {
    rows: Vec<[u64; 15]>,
    io: [u64; 3],
    previous: Option<Instant>,
    row: [u64; 15],
}

impl Trace {
    pub fn enabled() -> Option<Self> {
        (std::env::var("THEIA_TICK_TRACE").as_deref() == Ok("1")).then(|| Self {
            rows: Vec::with_capacity(LIMIT),
            ..Self::default()
        })
    }

    pub fn begin(&mut self, now: Instant, scheduled: Instant, peers: usize) {
        self.previous = Some(now);
        self.row = [0; 15];
        self.row[0] = peers as u64;
        self.row[1] = now.saturating_duration_since(scheduled).as_micros() as u64;
        self.row[12..].copy_from_slice(&self.io);
        self.io = [0; 3];
    }

    pub fn mark(&mut self, index: usize) {
        let now = Instant::now();
        if let Some(last) = self.previous.replace(now) {
            self.row[index] = now.saturating_duration_since(last).as_micros() as u64;
        }
    }

    pub fn finish(&mut self, work: std::time::Duration) {
        self.row[2] = work.as_micros() as u64;
        if self.rows.len() < LIMIT {
            self.rows.push(self.row);
        }
    }

    pub fn io(&mut self, index: usize, started: Instant) {
        self.io[index] = self.io[index].max(started.elapsed().as_micros() as u64);
    }

    pub fn report(&self) {
        println!(
            "tick_columns peers late work inputs movement population combat publication capture snapshots state other terrain_max admission_max io_tail_max"
        );
        for row in &self.rows {
            println!("tick_trace {row:?}");
        }
    }
}

#[test]
fn bounded_and_resets_io_peaks() {
    use std::time::Duration;
    let mut trace = Trace::default();
    let now = Instant::now();
    trace.io(0, now - Duration::from_millis(5));
    trace.io(0, now);
    for _ in 0..LIMIT + 1 {
        trace.begin(now, now - Duration::from_millis(1), 8);
        trace.finish(Duration::from_millis(3));
    }
    assert_eq!(trace.rows.len(), LIMIT);
    assert_eq!(trace.rows[0][..3], [8, 1000, 3000]);
    assert!(trace.rows[0][12] >= 5000);
    assert_eq!(trace.rows[1][12], 0);
}
