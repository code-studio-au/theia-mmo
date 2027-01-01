//! Private checkpoint experiment. Only the worker touches Renet and the socket.
//! No world locks, unbounded channels or blocking sends across the boundary.
use super::{
    CHANNEL_MEMORY_BYTES, EVENT_CHANNEL, MAX_PLAYERS, MOVEMENT_CHANNEL, NetcodeServerTransport,
    Result, ServerEvent, TickMetrics, TimingStats,
};
use renet::{Bytes, ConnectionConfig, RenetServer as Raw};
use std::{
    collections::{BTreeMap, VecDeque},
    sync::{
        Arc, Mutex,
        atomic::{AtomicBool, Ordering},
        mpsc,
    },
    thread,
    time::{Duration, Instant},
};
const PERIOD: Duration = Duration::from_millis(5);
const MAX_MESSAGES: usize = 64;
#[derive(Default)]
struct Queue {
    list: VecDeque<(Instant, Bytes)>,
    bytes: usize,
    peak: usize,
}
impl Queue {
    fn free(&self) -> usize {
        if self.list.len() >= MAX_MESSAGES {
            0
        } else {
            CHANNEL_MEMORY_BYTES - self.bytes
        }
    }
    fn push(&mut self, data: Bytes) -> bool {
        if self.list.len() >= MAX_MESSAGES || data.len() > self.free() {
            return false;
        }
        self.bytes += data.len();
        self.peak = self.peak.max(self.bytes);
        self.list.push_back((Instant::now(), data));
        true
    }
    fn pop(&mut self) -> Option<(Instant, Bytes)> {
        let (at, data) = self.list.pop_front()?;
        self.bytes -= data.len();
        Some((at, data))
    }
}
#[derive(Default)]
struct Mail {
    incoming: [Queue; 2],
    outgoing: [Queue; 4],
    closed: bool,
    overflow: bool,
    rtt: f64,
    in_wait: Duration,
    in_count: u64,
}
type Peer = Arc<Mutex<Mail>>;
type Notice = (ServerEvent, Option<Peer>);
struct Bridge {
    peers: BTreeMap<u64, Peer>,
    events: mpsc::Receiver<Notice>,
}
enum Backend {
    Inline(Raw),
    Thread(Bridge),
}
pub(super) struct Server(Backend);
impl Server {
    pub(super) fn new(config: ConnectionConfig) -> Self {
        Self(Backend::Inline(Raw::new(config)))
    }
    fn raw(&mut self) -> &mut Raw {
        let Backend::Inline(raw) = &mut self.0 else {
            unreachable!()
        };
        raw
    }
    pub(super) fn update(&mut self, delta: Duration) {
        if let Backend::Inline(s) = &mut self.0 {
            s.update(delta)
        }
    }
    pub(super) fn get_event(&mut self) -> Option<ServerEvent> {
        match &mut self.0 {
            Backend::Inline(s) => s.get_event(),
            Backend::Thread(b) => {
                let (event, peer) = b.events.try_recv().ok()?;
                match event {
                    ServerEvent::ClientConnected { client_id } => {
                        b.peers.insert(client_id, peer.unwrap());
                    }
                    ServerEvent::ClientDisconnected { client_id, .. } => {
                        b.peers.remove(&client_id);
                    }
                }
                Some(event)
            }
        }
    }
    pub(super) fn disconnect(&mut self, id: u64) {
        match &mut self.0 {
            Backend::Inline(s) => s.disconnect(id),
            Backend::Thread(b) => {
                if let Some(p) = b.peers.get(&id) {
                    p.lock().unwrap().closed = true
                }
            }
        }
    }
    pub(super) fn clients_id(&self) -> Vec<u64> {
        match &self.0 {
            Backend::Inline(s) => s.clients_id(),
            Backend::Thread(b) => b.peers.keys().copied().collect(),
        }
    }
    pub(super) fn is_connected(&self, id: u64) -> bool {
        match &self.0 {
            Backend::Inline(s) => s.is_connected(id),
            Backend::Thread(b) => b.peers.get(&id).is_some_and(|p| !p.lock().unwrap().closed),
        }
    }
    pub(super) fn rtt(&self, id: u64) -> f64 {
        match &self.0 {
            Backend::Inline(s) => s.rtt(id),
            Backend::Thread(b) => b.peers.get(&id).map_or(0., |p| p.lock().unwrap().rtt),
        }
    }
    pub(super) fn channel_available_memory(&self, id: u64, ch: u8) -> usize {
        match &self.0 {
            Backend::Inline(s) => s.channel_available_memory(id, ch),
            Backend::Thread(b) => b
                .peers
                .get(&id)
                .map_or(0, |p| p.lock().unwrap().outgoing[ch as usize].free()),
        }
    }
    pub(super) fn can_send_message(&self, id: u64, ch: u8, n: usize) -> bool {
        match &self.0 {
            Backend::Inline(s) => s.can_send_message(id, ch, n),
            Backend::Thread(_) => {
                self.is_connected(id) && self.channel_available_memory(id, ch) >= n
            }
        }
    }
    pub(super) fn send_message(&mut self, id: u64, ch: u8, data: impl Into<Bytes>) {
        match &mut self.0 {
            Backend::Inline(s) => s.send_message(id, ch, data),
            Backend::Thread(b) => {
                if let Some(p) = b.peers.get(&id) {
                    let mut m = p.lock().unwrap();
                    if !m.outgoing[ch as usize].push(data.into()) {
                        m.closed = true;
                        m.overflow = true;
                    }
                }
            }
        }
    }
    pub(super) fn receive_message(&mut self, id: u64, ch: u8) -> Option<Bytes> {
        match &mut self.0 {
            Backend::Inline(s) => s.receive_message(id, ch),
            Backend::Thread(b) => {
                let mut m = b.peers.get(&id)?.lock().unwrap();
                let (at, data) = m.incoming[ch as usize].pop()?;
                m.in_count += 1;
                m.in_wait = m.in_wait.max(at.elapsed());
                Some(data)
            }
        }
    }
}
#[derive(Default)]
struct Report {
    timing: TickMetrics,
    deferred: u64,
    adaptive: bool,
    forced: u64,
    pressure: u64,
    skipped: u64,
    busy: u64,
    full: u64,
    peak_in: usize,
    peak_out: usize,
    in_wait: Duration,
    out_wait: Duration,
    received: u64,
    sent: u64,
}
// Only defer an idle flush once. Renet retains pending ACKs and retries.
// Always flush new gameplay data on the same poll that drained it.
fn flush_now(batch: bool, deferred: bool, fresh: bool) -> bool {
    !batch || deferred || fresh
}
// Drain pending acknowledgements and retries every poll while under
// pressure. Use elapsed time from the scheduled start, including wake lag.
#[derive(Default)]
struct Recovery(u8);
impl Recovery {
    fn force_flush(&self, blocked: bool, elapsed: Duration) -> bool {
        blocked || self.0 != 0 || elapsed >= PERIOD / 2
    }

    fn observe(&mut self, elapsed: Duration) {
        self.0 = self.0.saturating_sub(1);
        if elapsed >= PERIOD {
            self.0 = 20;
        } else if elapsed >= PERIOD * 4 / 5 {
            self.0 = self.0.max(5);
        }
    }
}

fn pump(
    mut raw: Raw,
    mut net: NetcodeServerTransport,
    stop: Arc<AtomicBool>,
    events: mpsc::SyncSender<Notice>,
) -> Result<Report> {
    let mut peers = BTreeMap::<u64, Peer>::new();
    let mut report = Report::default();
    let mut last = Instant::now();
    let profile = std::env::var("R17L_PROFILE").as_deref() == Ok("1");
    let mut totals = [0u128; 4];
    let mut due = last;
    let batch = std::env::var("R17L_BATCH_IDLE").as_deref() == Ok("1");
    report.adaptive = batch && std::env::var("R17L_ADAPTIVE_FLUSH").as_deref() == Ok("1");
    let mut recovery = Recovery::default();
    let mut deferred = false;
    let result = (|| -> Result<()> {
        while !stop.load(Ordering::Acquire) {
            let start = Instant::now();
            if start < due {
                thread::park_timeout(due - start);
                continue;
            }
            raw.update(start - last);
            let updated = profile.then(Instant::now);
            net.update(start - last, &mut raw)?;
            let received = profile.then(Instant::now);
            last = start;
            while let Some(event) = raw.get_event() {
                let peer = match event {
                    ServerEvent::ClientConnected { client_id } => {
                        if peers.len() >= MAX_PLAYERS {
                            return Err("worker peer bound".into());
                        }
                        let peer = Peer::default();
                        peers.insert(client_id, peer.clone());
                        Some(peer)
                    }
                    ServerEvent::ClientDisconnected { client_id, .. } => {
                        peers.remove(&client_id);
                        None
                    }
                };
                events
                    .try_send((event, peer))
                    .map_err(|_| "worker lifecycle queue unavailable")?;
            }
            let before = report.sent;
            let mut blocked = false;
            'connections: for (&id, p) in &peers {
                let Ok(mut mail) = p.try_lock() else {
                    report.busy += 1;
                    continue;
                };
                if mail.closed {
                    report.full += u64::from(std::mem::take(&mut mail.overflow));
                    raw.disconnect(id);
                    continue;
                }
                mail.rtt = raw.rtt(id);
                for ch in [EVENT_CHANNEL, MOVEMENT_CHANNEL] {
                    let queue = &mut mail.incoming[ch as usize];
                    while let Some(data) = raw.receive_message(id, ch) {
                        if !queue.push(data) {
                            report.full += 1;
                            mail.closed = true;
                            raw.disconnect(id);
                            continue 'connections;
                        }
                    }
                }
                for ch in [EVENT_CHANNEL, MOVEMENT_CHANNEL, 2, 3] {
                    let queue = &mut mail.outgoing[ch as usize];
                    while let Some((_, data)) = queue.list.front() {
                        if !raw.can_send_message(id, ch, data.len()) {
                            blocked = true;
                            break;
                        }
                        let (at, data) = queue.pop().unwrap();
                        report.out_wait = report.out_wait.max(at.elapsed());
                        report.sent += 1;
                        raw.send_message(id, ch, data);
                    }
                }
            }
            deferred = !flush_now(batch, deferred, report.sent != before);
            let drained = profile.then(Instant::now);
            if deferred && report.adaptive && recovery.force_flush(blocked, due.elapsed()) {
                deferred = false;
                report.forced += 1;
            }
            if deferred {
                report.deferred += 1;
            } else {
                net.send_packets(&mut raw);
            }
            let end = Instant::now();
            if let (Some(a), Some(b), Some(c)) = (updated, received, drained) {
                for (sum, d) in totals.iter_mut().zip([a - start, b - a, c - b, end - c]) {
                    *sum += d.as_nanos();
                }
            }
            report
                .timing
                .record_budget(PERIOD, end - start, start - due);
            if report.adaptive {
                recovery.observe(end - due);
                report.pressure += u64::from(end - due >= PERIOD * 4 / 5);
            }
            due += PERIOD;
            while due <= end {
                due += PERIOD;
                report.skipped += 1;
            }
        }
        Ok(())
    })();
    if profile {
        println!(
            "worker_ns update={} receive={} queues={} transmit={}",
            totals[0], totals[1], totals[2], totals[3]
        );
    }
    net.disconnect_all(&mut raw);
    result?;
    for p in peers.values() {
        let m = p.lock().unwrap();
        report.received += m.in_count;
        report.in_wait = report.in_wait.max(m.in_wait);
        for q in &m.incoming {
            report.peak_in = report.peak_in.max(q.peak)
        }
        for q in &m.outgoing {
            report.peak_out = report.peak_out.max(q.peak)
        }
    }
    Ok(report)
}
struct Worker {
    stop: Arc<AtomicBool>,
    handle: Option<thread::JoinHandle<Result<Report>>>,
}
impl Worker {
    fn join(&mut self) -> Result<Report> {
        self.stop.store(true, Ordering::Release);
        let handle = self.handle.take().ok_or("already joined")?;
        handle.thread().unpark();
        handle.join().map_err(|_| "network worker panicked")?
    }
}
impl Drop for Worker {
    fn drop(&mut self) {
        if self.handle.is_some() {
            let _ = self.join();
        }
    }
}
pub(super) struct Transport {
    inline: Option<NetcodeServerTransport>,
    worker: Option<Worker>,
}
impl Transport {
    pub(super) fn setup(
        config: ConnectionConfig,
        net: NetcodeServerTransport,
        enable: bool,
    ) -> Result<(Server, Self)> {
        if !enable {
            return Ok((
                Server::new(config),
                Self {
                    inline: Some(net),
                    worker: None,
                },
            ));
        }
        let (tx, events) = mpsc::sync_channel(MAX_PLAYERS * 2);
        let stop = Arc::new(AtomicBool::new(false));
        let flag = stop.clone();
        let handle = thread::Builder::new()
            .name("r17l-network".into())
            .spawn(move || pump(Raw::new(config), net, flag, tx))?;
        Ok((
            Server(Backend::Thread(Bridge {
                peers: BTreeMap::new(),
                events,
            })),
            Self {
                inline: None,
                worker: Some(Worker {
                    stop,
                    handle: Some(handle),
                }),
            },
        ))
    }
    pub(super) fn update(&mut self, delta: Duration, server: &mut Server) -> Result<()> {
        if let Some(net) = &mut self.inline {
            net.update(delta, server.raw())?;
        }
        if self
            .worker
            .as_ref()
            .is_some_and(|w| w.handle.as_ref().unwrap().is_finished())
        {
            return Err("network worker stopped".into());
        }
        Ok(())
    }
    pub(super) fn user_data(
        &self,
        id: u64,
    ) -> Option<[u8; renet_netcode::NETCODE_USER_DATA_BYTES]> {
        self.inline.as_ref()?.user_data(id)
    }
    pub(super) fn send_packets(&mut self, server: &mut Server) {
        if let Some(net) = &mut self.inline {
            net.send_packets(server.raw());
        }
    }
    pub(super) fn finish(&mut self, server: &mut Server) -> Result<()> {
        if let Some(net) = &mut self.inline {
            net.disconnect_all(server.raw());
        }
        if let Some(w) = &mut self.worker {
            let r = w.join()?;
            println!(
                "network_worker timing={} skipped={} busy={} overflow={} in_peak={} out_peak={} received={} sent={} max_in_us={} max_out_us={} deferred={} adaptive={} forced={} pressure={}",
                serde_json::to_string(&TimingStats::from(&r.timing))?,
                r.skipped,
                r.busy,
                r.full,
                r.peak_in,
                r.peak_out,
                r.received,
                r.sent,
                r.in_wait.as_micros(),
                r.out_wait.as_micros(),
                r.deferred,
                r.adaptive,
                r.forced,
                r.pressure
            );
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn byte_and_message_limits_preserve_order() {
        let mut q = Queue::default();
        let payload = Bytes::from(vec![7; CHANNEL_MEMORY_BYTES]);
        assert!(q.push(payload.clone()));
        assert!(!q.push(Bytes::from_static(b"x")));
        assert_eq!(q.pop().unwrap().1, payload);
        for n in 0..MAX_MESSAGES {
            assert!(q.push(Bytes::from(vec![n as u8])));
        }
        assert!(!q.push(Bytes::new()));
        for n in 0..MAX_MESSAGES {
            assert_eq!(q.pop().unwrap().1[0], n as u8);
        }
        assert_eq!(q.free(), CHANNEL_MEMORY_BYTES);
    }
    #[test]
    fn overload_is_peer_local() {
        let (_, events) = mpsc::sync_channel(1);
        let peers = [(1, Peer::default()), (2, Peer::default())]
            .into_iter()
            .collect();
        let mut server = Server(Backend::Thread(Bridge { peers, events }));
        server.send_message(1, EVENT_CHANNEL, vec![0; CHANNEL_MEMORY_BYTES + 1]);
        assert!(!server.is_connected(1));
        assert!(server.is_connected(2));
        assert!(server.can_send_message(2, EVENT_CHANNEL, CHANNEL_MEMORY_BYTES));
    }
    #[test]
    fn adaptive_flush_reacts_and_returns_to_batching() {
        let mut r = Recovery::default();
        assert!(!r.force_flush(false, Duration::ZERO));
        assert!(r.force_flush(true, Duration::ZERO));
        assert!(r.force_flush(false, PERIOD / 2));
        r.observe(PERIOD * 4 / 5);
        assert_eq!(r.0, 5);
        r.observe(PERIOD);
        r.observe(PERIOD * 4 / 5);
        assert_eq!(r.0, 19);
        for _ in 0..19 {
            assert!(r.force_flush(false, Duration::ZERO));
            r.observe(Duration::ZERO);
        }
        assert!(!r.force_flush(false, Duration::ZERO));
    }
    #[test]
    fn batching_only_defers_one_idle_poll() {
        for previous in [true, false] {
            for fresh in [true, false] {
                assert!(flush_now(false, previous, fresh));
                assert_eq!(flush_now(true, previous, fresh), previous || fresh);
            }
        }
    }
    #[test]
    fn join_wakes_idle_thread() {
        let stop = Arc::new(AtomicBool::new(false));
        let flag = stop.clone();
        let handle = thread::spawn(move || {
            while !flag.load(Ordering::Acquire) {
                thread::park();
            }
            Ok(Report::default())
        });
        let mut w = Worker {
            stop,
            handle: Some(handle),
        };
        assert!(w.join().is_ok());
        assert!(w.handle.is_none());
    }
}
