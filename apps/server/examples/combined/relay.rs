//! One loopback endpoint per peer. Delay encrypted datagrams in both directions.
use std::{cmp::Reverse, collections::BinaryHeap, net::SocketAddr, time::Duration};
use tokio::{net::UdpSocket, sync::watch, time::Instant};
#[derive(Default)]
pub struct Counts {
    pub bytes: [u64; 2],
    pub small: [u64; 2],
    pub seen: [u64; 2],
    pub lost: [u64; 2],
    pub forwarded: [u64; 2],
    pub delay_us: u64,
}
pub async fn relay(
    socket: UdpSocket,
    server: SocketAddr,
    mut seed: u64,
    mut stop: watch::Receiver<bool>,
) -> std::io::Result<Counts> {
    let mut client = None;
    let mut buf = [0; 2048];
    type Delivery = Reverse<(Instant, Instant, SocketAddr, Vec<u8>, usize)>;
    let mut q = BinaryHeap::<Delivery>::new();
    let jitter = std::env::var("R17L_BURSTS").as_deref() == Ok("1");
    let mut remaining = [0u8; 2];
    let mut counts = Counts::default();

    loop {
        while q
            .peek()
            .is_some_and(|Reverse((due, ..))| *due <= Instant::now())
        {
            let Reverse((_, at, to, packet, d)) = q.pop().unwrap();
            socket.send_to(&packet, to).await?;
            counts.forwarded[d] += 1;
            counts.delay_us += at.elapsed().as_micros() as u64;
        }
        let wake = q.peek().map_or_else(
            || Instant::now() + Duration::from_secs(1),
            |Reverse((due, ..))| *due,
        );
        tokio::select! {
        _ = stop.changed()=>return Ok(counts),
        _ = tokio::time::sleep_until(wake)=>{},
        received=socket.recv_from(&mut buf)=>{
        let (len,src)=received?;
        let d=usize::from(src==server);
        let to=if d==1 {client.unwrap()}else{assert_eq!(*client.get_or_insert(src),src);server};
        counts.seen[d]+=1;
        counts.bytes[d]+=len as u64;
        counts.small[d]+=u64::from(len<=96);
        seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
        if drop_datagram(seed, jitter, &mut remaining[d]) {
            counts.lost[d]+=1;
            continue;
        }
        assert!(q.len()<1024 && len<buf.len());
        let at=Instant::now();
        let ms=if jitter{30+(seed>>32)%21}else{40};
        q.push(Reverse((at+Duration::from_millis(ms),at,to,buf[..len].to_vec(),d)));
        }
        }
    }
}

// A burst has one trigger and two subsequent losses in the same direction.
// 298 eligible packets on average plus two forced losses gives 3/300.
fn drop_datagram(random: u64, bursts: bool, remaining: &mut u8) -> bool {
    if !bursts {
        return random.is_multiple_of(100);
    }
    if *remaining != 0 {
        *remaining -= 1;
        return true;
    }
    if random.is_multiple_of(298) {
        *remaining = 2;
        return true;
    }
    false
}

#[test]
fn burst_is_directional_and_bounded() {
    let mut rest = [0; 2];
    assert!(drop_datagram(298, true, &mut rest[0]));
    assert!(!drop_datagram(1, true, &mut rest[1]));
    assert!(drop_datagram(298, true, &mut rest[0]));
    assert!(drop_datagram(1, true, &mut rest[0]));
    assert!(!drop_datagram(1, true, &mut rest[0]));
    assert!(drop_datagram(100, false, &mut rest[0]));
}
